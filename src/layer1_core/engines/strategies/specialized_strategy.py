"""
Specialized Model Strategy - Domain-specific models from HuggingFace
For medical imaging, satellite imagery, document analysis, etc.
"""
from typing import Dict, Any, Optional
from datetime import datetime
import os
from .model_strategy import ModelStrategy


class SpecializedModelStrategy(ModelStrategy):
    """
    Strategy for specialized models from HuggingFace.
    Automatically selected based on image type detection.
    """
    
    # Registry of specialized models
    SPECIALIZED_MODELS = {
        "medical_xray": {
            "model_id": "microsoft/swin-tiny-patch4-window7-224",
            "description": "Medical X-ray analysis"
        },
        "satellite": {
            "model_id": "microsoft/resnet-50",  # Placeholder - use actual satellite model
            "description": "Satellite imagery classification"
        },
        "document": {
            "model_id": "microsoft/dit-base-finetuned-rvlcdip",
            "description": "Document image classification"
        }
    }
    
    def __init__(self, model_type: str):
        """
        Initialize specialized model strategy.
        
        Args:
            model_type: Type of specialized model (e.g., "medical_xray", "satellite")
        """
        if model_type not in self.SPECIALIZED_MODELS:
            raise ValueError(f"Unknown specialized model type: {model_type}. "
                           f"Available: {list(self.SPECIALIZED_MODELS.keys())}")
        
        self.model_type = model_type
        self.model_config = self.SPECIALIZED_MODELS[model_type]
        self.model_id = self.model_config["model_id"]
        
        self._extractor = None
        self._model = None
        self._priority = 5  # Very high priority for matching images
    
    def _load_model(self):
        """Lazy load specialized model from HuggingFace"""
        if self._model is None:
            try:
                from transformers import AutoFeatureExtractor, AutoModelForImageClassification
                print(f"[Specialized-{self.model_type}] Loading {self.model_id}...")
                self._extractor = AutoFeatureExtractor.from_pretrained(self.model_id)
                self._model = AutoModelForImageClassification.from_pretrained(self.model_id)
                print(f"[Specialized-{self.model_type}] ✅ Model loaded")
            except Exception as e:
                print(f"[Specialized-{self.model_type}] ❌ Failed to load: {e}")
                raise
    
    def predict(self, image_path: str) -> Dict[str, Any]:
        """
        Run specialized model prediction.
        
        Returns:
            {
                "engine_source": str,
                "model_type": str,
                "inference_timestamp": str,
                "file_analyzed": str,
                "status": "ANALYZED",
                "class": str,
                "confidence": float,
                "top_3": [{"class": str, "confidence": float}]
            }
        """
        try:
            self._load_model()
            
            from PIL import Image
            import torch
            
            image = Image.open(image_path).convert("RGB")
            inputs = self._extractor(images=image, return_tensors="pt")
            
            with torch.no_grad():
                outputs = self._model(**inputs)
                logits = outputs.logits
                probabilities = torch.softmax(logits, dim=-1)[0]
                
                # Get top prediction
                predicted_idx = logits.argmax(-1).item()
                confidence = probabilities[predicted_idx].item()
                predicted_class = self._model.config.id2label[predicted_idx]
                
                # Get top 3 predictions
                top3_indices = probabilities.argsort(descending=True)[:3]
                top3 = [
                    {
                        "class": self._model.config.id2label[idx.item()],
                        "confidence": round(probabilities[idx].item(), 4)
                    }
                    for idx in top3_indices
                ]
            
            return {
                "engine_source": f"Specialized-{self.model_type}",
                "model_type": self.model_type,
                "model_id": self.model_id,
                "description": self.model_config["description"],
                "inference_timestamp": datetime.now().isoformat(),
                "file_analyzed": os.path.basename(image_path),
                "status": "ANALYZED",
                "class": predicted_class,
                "confidence": round(confidence, 4),
                "top_3": top3,
                "model": self.model_name
            }
            
        except Exception as e:
            return {
                "engine_source": f"Specialized-{self.model_type}",
                "status": "ERROR",
                "error": str(e),
                "confidence": 0.0,
                "model": self.model_name
            }
    
    def get_confidence(self, result: Dict[str, Any]) -> float:
        """Extract confidence from specialized model result"""
        return result.get("confidence", 0.0)
    
    def is_suitable_for(self, image_path: str, metadata: Optional[Dict] = None) -> float:
        """
        Specialized model suitability scoring.
        
        - Perfect match (1.0) if metadata type matches model type
        - Zero (0.0) otherwise
        """
        if not metadata:
            return 0.0
        
        image_type = metadata.get("type", "general")
        
        # Check if image type matches this specialized model
        # e.g., "medical" matches "medical_xray"
        if self.model_type.startswith(image_type):
            return 1.0
        
        # Exact match
        if image_type == self.model_type:
            return 1.0
        
        return 0.0
    
    @property
    def model_name(self) -> str:
        return f"Specialized-{self.model_type}"
    
    @property
    def priority(self) -> int:
        return self._priority
    
    def is_available(self) -> bool:
        """Specialized models are available if transformers is installed"""
        try:
            import transformers
            import torch
            return True
        except ImportError:
            return False
    
    @classmethod
    def create_all_specialized_strategies(cls):
        """
        Factory method to create all available specialized strategies.
        
        Returns:
            List of SpecializedModelStrategy instances
        """
        strategies = []
        for model_type in cls.SPECIALIZED_MODELS.keys():
            try:
                strategy = cls(model_type)
                strategies.append(strategy)
            except Exception as e:
                print(f"Failed to create {model_type} strategy: {e}")
        return strategies
