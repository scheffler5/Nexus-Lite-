"""
ResNet Strategy - Robust image classification
Fallback strategy when YOLO confidence is low
"""
from typing import Dict, Any, Optional
from datetime import datetime
import os
from .model_strategy import ModelStrategy


class ResNetStrategy(ModelStrategy):
    """
    ResNet-50 image classification strategy.
    Robust fallback for general image classification.
    """
    
    def __init__(self, model_name: str = "microsoft/resnet-50"):
        """
        Initialize ResNet strategy.
        
        Args:
            model_name: HuggingFace model identifier
        """
        self.model_id = model_name
        self._extractor = None
        self._model = None
        self._priority = 20  # Medium priority
    
    def _load_model(self):
        """Lazy load ResNet model from HuggingFace"""
        if self._model is None:
            try:
                from transformers import AutoImageProcessor, AutoModelForImageClassification
                print(f"[ResNet] Loading {self.model_id} from HuggingFace...")
                self._extractor = AutoImageProcessor.from_pretrained(self.model_id)
                self._model = AutoModelForImageClassification.from_pretrained(self.model_id)
                print(f"[ResNet] ✅ Model loaded successfully")
            except Exception as e:
                print(f"[ResNet] ❌ Failed to load: {e}")
                raise
    
    def predict(self, image_path: str) -> Dict[str, Any]:
        """
        Run ResNet classification on image.
        
        Returns:
            {
                "engine_source": "ResNet-50",
                "inference_timestamp": str,
                "file_analyzed": str,
                "status": "ANALYZED",
                "class": str,
                "confidence": float,
                "top_5": [{"class": str, "confidence": float}]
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
                
                # Get top 5 predictions
                top5_indices = probabilities.argsort(descending=True)[:5]
                top5 = [
                    {
                        "class": self._model.config.id2label[idx.item()],
                        "confidence": round(probabilities[idx].item(), 4)
                    }
                    for idx in top5_indices
                ]
            
            return {
                "engine_source": "ResNet-50",
                "model_id": self.model_id,
                "inference_timestamp": datetime.now().isoformat(),
                "file_analyzed": os.path.basename(image_path),
                "status": "ANALYZED",
                "class": predicted_class,
                "confidence": round(confidence, 4),
                "top_5": top5,
                "model": self.model_name
            }
            
        except Exception as e:
            return {
                "engine_source": "ResNet-50",
                "status": "ERROR",
                "error": str(e),
                "confidence": 0.0,
                "model": self.model_name
            }
    
    def get_confidence(self, result: Dict[str, Any]) -> float:
        """Extract confidence from ResNet result"""
        return result.get("confidence", 0.0)
    
    def is_suitable_for(self, image_path: str, metadata: Optional[Dict] = None) -> float:
        """
        ResNet suitability scoring.
        
        - Good general fallback (0.7)
        - Lower for specialized tasks (0.5)
        """
        if not metadata:
            return 0.7
        
        image_type = metadata.get("type", "general")
        
        # Slightly lower for specialized types
        if image_type in ["medical", "satellite"]:
            return 0.5
        
        return 0.7
    
    @property
    def model_name(self) -> str:
        return "ResNet-50"
    
    @property
    def priority(self) -> int:
        return self._priority
    
    def is_available(self) -> bool:
        """ResNet is always available (downloads from HuggingFace)"""
        try:
            import transformers
            import torch
            return True
        except ImportError:
            return False
