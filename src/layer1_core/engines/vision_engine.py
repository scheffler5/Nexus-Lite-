"""
Vision Engine - Multi-Model Image Analysis
Intelligently selects and uses the best model for each image
"""
import os
import sys
from typing import Dict, Any

from .model_selector import ModelSelector
from .strategies.yolo_strategy import YOLOStrategy
from .strategies.resnet_strategy import ResNetStrategy
from .strategies.specialized_strategy import SpecializedModelStrategy


def log_engine(msg):
    """Safe logging to stderr"""
    sys.stderr.write(f"[VISION ENGINE] {msg}\n")
    sys.stderr.flush()


class VisionEngine:
    """
    Multi-model vision engine with intelligent fallback.
    
    Automatically selects the best model based on:
    - Image type (medical, satellite, general)
    - Model availability
    - Confidence scores
    
    Fallback chain: YOLO → ResNet → Specialized Models
    """
    
    def __init__(self, confidence_threshold: float = 0.7):
        """
        Initialize vision engine with model selector.
        
        Args:
            confidence_threshold: Minimum confidence to accept result (0-1)
        """
        self.selector = ModelSelector(confidence_threshold=confidence_threshold)
        self.model_ready = False
        
        log_engine("Initializing Multi-Model Vision Engine...")
        self._load_strategies()
    
    def _load_strategies(self):
        """Load and register all available model strategies"""
        strategies_loaded = 0
        
        # 1. Try to load YOLO (primary strategy)
        from src.layer2_mcp.context import ctx
        yolo_path = os.path.join(ctx.project_root, "models/yolo/yolov8n.pt")
        
        try:
            yolo = YOLOStrategy(model_path=yolo_path)
            if yolo.is_available():
                self.selector.register_strategy(yolo)
                strategies_loaded += 1
            else:
                log_engine(f"⚠️ YOLO model not found at {yolo_path}")
        except Exception as e:
            log_engine(f"⚠️ YOLO unavailable: {e}")
        
        # 2. Try to load ResNet (fallback strategy)
        try:
            resnet = ResNetStrategy(model_name="microsoft/resnet-50")
            if resnet.is_available():
                self.selector.register_strategy(resnet)
                strategies_loaded += 1
        except Exception as e:
            log_engine(f"⚠️ ResNet unavailable: {e}")
        
        # 3. Specialized models (only load if they exist in models/ directory)
        # User can add specialized models to models/ directory and they will be auto-detected
        # Example: models/medical_xray/, models/satellite/, etc.
        # try:
        #     specialized_strategies = SpecializedModelStrategy.create_all_specialized_strategies()
        #     for strategy in specialized_strategies:
        #         if strategy.is_available():
        #             self.selector.register_strategy(strategy)
        #             strategies_loaded += 1
        # except Exception as e:
        #     log_engine(f"⚠️ Specialized models unavailable: {e}")
        
        # Check if at least one strategy is available
        if strategies_loaded == 0:
            log_engine("❌ CRITICAL: No vision models available!")
            self.model_ready = False
        else:
            log_engine(f"✅ Vision Engine ONLINE with {strategies_loaded} model(s)")
            self.model_ready = True
            
            # Print stats
            stats = self.selector.get_stats()
            for strategy_info in stats["strategies"]:
                status = "✓" if strategy_info["available"] else "✗"
                log_engine(f"   {status} {strategy_info['name']} (priority: {strategy_info['priority']})")
    
    def predict(self, image_path: str) -> Dict[str, Any]:
        """
        Predict with intelligent model selection and fallback.
        
        Process:
        1. Detect image type (medical, satellite, general)
        2. Score all available strategies
        3. Try strategies in order of suitability
        4. Return first result with confidence >= threshold
        5. If none meet threshold, return best result
        
        Args:
            image_path: Path to image file
            
        Returns:
            Dictionary containing:
                - engine_source: Model used (e.g., "YOLOv8", "ResNet-50")
                - status: "ANALYZED" or "ERROR"
                - confidence: Float between 0-1
                - detections/class: Model-specific results
                - strategy_used: Name of strategy that produced result
                - suitability_score: How suitable the model was for this image
        """
        if not self.model_ready:
            return {
                "error": "Vision engine not ready - no models available",
                "status": "ERROR",
                "confidence": 0.0
            }
        
        if not os.path.exists(image_path):
            return {
                "error": f"Image not found: {image_path}",
                "status": "ERROR",
                "confidence": 0.0
            }
        
        log_engine(f"Analyzing: {os.path.basename(image_path)}")
        
        # Use model selector with intelligent fallback
        result = self.selector.predict_with_fallback(image_path)
        
        return result
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get engine statistics.
        
        Returns:
            Dictionary with registered models and their status
        """
        return self.selector.get_stats()


# Global instance for backward compatibility
cv_model = VisionEngine()
