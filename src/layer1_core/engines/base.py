from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseInferenceModel(ABC):
    """
    Abstract Base Class for all AI Inference Models (ResNet, YOLO, EfficientNet, etc.)
    """
    @abstractmethod
    def load_model(self) -> None:
        """Load weights and configurations."""
        pass

    @abstractmethod
    def predict(self, image_path: str) -> Dict[str, Any]:
        """
        Run inference on an image.
        Returns standard dictionary:
        {
            "status": "ANALYZED" | "ERROR",
            "detections": [ {"class": str, "confidence": float, "bbox": []} ],
            "metrics": {}
        }
        """
        pass

class BaseTrainer(ABC):
    """
    Abstract Base Class for all AI Trainers.
    """
    @abstractmethod
    def train(self, batch_id: str, epochs: int = 5) -> Dict[str, Any]:
        """
        Run Fine-Tuning job.
        Returns:
        {
            "status": "success" | "error",
            "model_path": str,
            "metrics": {}
        }
        """
        pass
