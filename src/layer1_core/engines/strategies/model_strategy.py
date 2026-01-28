"""
Model Strategy Pattern for Vision Engine
Provides abstract interface for different vision models (YOLO, ResNet, Specialized)
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class ModelStrategy(ABC):
    """
    Abstract base class for vision model strategies.
    
    Each strategy encapsulates a specific model (YOLO, ResNet, etc.)
    and provides a uniform interface for prediction and suitability scoring.
    """
    
    @abstractmethod
    def predict(self, image_path: str) -> Dict[str, Any]:
        """
        Run prediction on the given image.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing:
                - detections/class: Model-specific results
                - confidence: Float between 0-1
                - model: Name of the model used
                - status: "ANALYZED" or "ERROR"
        """
        pass
    
    @abstractmethod
    def get_confidence(self, result: Dict[str, Any]) -> float:
        """
        Extract confidence score from prediction result.
        
        Args:
            result: Prediction result dictionary
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        pass
    
    @abstractmethod
    def is_suitable_for(self, image_path: str, metadata: Optional[Dict] = None) -> float:
        """
        Calculate suitability score for this image.
        
        Args:
            image_path: Path to the image file
            metadata: Optional metadata about the image (type, size, etc.)
            
        Returns:
            Suitability score between 0.0 (not suitable) and 1.0 (perfect match)
        """
        pass
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the name of this model strategy"""
        pass
    
    @property
    def priority(self) -> int:
        """
        Return priority level (lower = higher priority).
        Override in subclasses if needed.
        """
        return 50  # Default medium priority
    
    def is_available(self) -> bool:
        """
        Check if this strategy's model is available/loaded.
        Override in subclasses for lazy loading.
        """
        return True
