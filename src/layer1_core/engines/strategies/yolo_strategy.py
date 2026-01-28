"""
YOLO Strategy - Fast object detection
Primary strategy for general-purpose image analysis
"""
import os
from typing import Dict, Any, Optional
from datetime import datetime
from .model_strategy import ModelStrategy


class YOLOStrategy(ModelStrategy):
    """
    YOLOv8 object detection strategy.
    Fast and accurate for general object detection tasks.
    """
    
    def __init__(self, model_path: str = "models/yolo/yolov8n.pt"):
        """
        Initialize YOLO strategy.
        
        Args:
            model_path: Path to YOLO model file
        """
        self.model_path = model_path
        self._model = None
        self._priority = 10  # High priority (low number)
    
    @property
    def model(self):
        """Lazy load YOLO model"""
        if self._model is None:
            try:
                from ultralytics import YOLO
                print(f"[YOLO] Loading model from {self.model_path}...")
                self._model = YOLO(self.model_path)
                print(f"[YOLO] ✅ Model loaded successfully")
            except Exception as e:
                print(f"[YOLO] ❌ Failed to load: {e}")
                raise
        return self._model
    
    def predict(self, image_path: str) -> Dict[str, Any]:
        """
        Run YOLO prediction on image.
        
        Returns:
            {
                "engine_source": "YOLOv8",
                "model_path": str,
                "inference_timestamp": str,
                "file_analyzed": str,
                "status": "ANALYZED",
                "detections": [{"class": str, "confidence": float, "bbox": list}],
                "confidence": float (max confidence)
            }
        """
        try:
            results = self.model(image_path, verbose=False)
            
            detections = []
            max_confidence = 0.0
            
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    bbox = box.xyxy[0].tolist()
                    
                    detection = {
                        "class": result.names[cls_id],
                        "confidence": round(conf, 4),
                        "bbox": [round(x, 2) for x in bbox]
                    }
                    detections.append(detection)
                    max_confidence = max(max_confidence, conf)
            
            return {
                "engine_source": "YOLOv8",
                "model_path": self.model_path,
                "inference_timestamp": datetime.now().isoformat(),
                "file_analyzed": os.path.basename(image_path),
                "status": "ANALYZED",
                "detections": detections,
                "confidence": round(max_confidence, 4),
                "model": self.model_name
            }
            
        except Exception as e:
            return {
                "engine_source": "YOLOv8",
                "status": "ERROR",
                "error": str(e),
                "confidence": 0.0,
                "model": self.model_name
            }
    
    def get_confidence(self, result: Dict[str, Any]) -> float:
        """Extract max confidence from YOLO result"""
        return result.get("confidence", 0.0)
    
    def is_suitable_for(self, image_path: str, metadata: Optional[Dict] = None) -> float:
        """
        YOLO suitability scoring.
        
        - High for general images (0.9)
        - Lower for medical/specialized images (0.3)
        """
        if not metadata:
            return 0.9  # Default high suitability
        
        image_type = metadata.get("type", "general")
        
        # Lower priority for specialized image types
        if image_type in ["medical", "xray", "satellite"]:
            return 0.3
        
        return 0.9
    
    @property
    def model_name(self) -> str:
        return "YOLOv8"
    
    @property
    def priority(self) -> int:
        return self._priority
    
    def is_available(self) -> bool:
        """Check if YOLO model file exists"""
        return os.path.exists(self.model_path)
