from typing import Optional
from .base import BaseTrainer, BaseInferenceModel

class ModelFactory:
    """
    Factory to instantiate AI Engines based on Architecture Name.
    Decouples consumption from specific implementations.
    """
    
    @staticmethod
    def get_trainer(arch_type: str = "resnet") -> BaseTrainer:
        arch = arch_type.lower()
        
        if arch == "resnet":
            from .resnet_trainer import resnet_trainer
            return resnet_trainer
        
        if arch == "yolo":
            from .yolo_trainer import YoloTrainer
            return YoloTrainer()
            
        if arch == "whisper":
            from .whisper_trainer import WhisperTrainer
            return WhisperTrainer()
            
        raise ValueError(f"Unknown Architecture: {arch_type}")

    @staticmethod
    def get_inference_model(arch_type: str = "resnet") -> BaseInferenceModel:
        # TODO: Implement Inference Switching
        # For now, returns the singleton VisionEngine (ResNet based)
        # In V3 this becomes dynamic
        from .vision_engine import cv_model
        return cv_model 
