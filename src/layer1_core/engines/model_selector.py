"""
Model Selector - Intelligent model selection and fallback logic
Analyzes images and selects the best model strategy
"""
from typing import Dict, Any, List, Optional
from .strategies.model_strategy import ModelStrategy


class ModelSelector:
    """
    Intelligent model selector with automatic fallback.
    
    Responsibilities:
    1. Detect image type (medical, satellite, general)
    2. Score strategies based on suitability
    3. Execute strategies with fallback on low confidence
    4. Return best result
    """
    
    def __init__(self, confidence_threshold: float = 0.7):
        """
        Initialize model selector.
        
        Args:
            confidence_threshold: Minimum confidence to accept result (0-1)
        """
        self.strategies: List[ModelStrategy] = []
        self.confidence_threshold = confidence_threshold
    
    def register_strategy(self, strategy: ModelStrategy):
        """
        Register a model strategy.
        
        Args:
            strategy: ModelStrategy instance to register
        """
        if not isinstance(strategy, ModelStrategy):
            raise TypeError(f"Expected ModelStrategy, got {type(strategy)}")
        
        self.strategies.append(strategy)
        print(f"[ModelSelector] Registered: {strategy.model_name}")
    
    def detect_image_type(self, image_path: str) -> Dict[str, Any]:
        """
        Analyze image to determine type and characteristics.
        
        Uses heuristics based on:
        - Color mode (grayscale → medical)
        - Resolution (high-res → satellite)
        - Aspect ratio
        - File metadata
        
        Args:
            image_path: Path to image file
            
        Returns:
            Metadata dictionary with detected type and characteristics
        """
        try:
            from PIL import Image
            import os
            
            img = Image.open(image_path)
            
            metadata = {
                "size": img.size,
                "width": img.size[0],
                "height": img.size[1],
                "mode": img.mode,
                "format": img.format,
                "filename": os.path.basename(image_path),
                "type": "general"  # Default
            }
            
            # Heuristic 1: Grayscale images are likely medical (X-rays, CT scans)
            if img.mode == "L":
                metadata["type"] = "medical"
                metadata["subtype"] = "xray"
                return metadata
            
            # Heuristic 2: Very high resolution → satellite imagery
            if img.size[0] > 2000 and img.size[1] > 2000:
                metadata["type"] = "satellite"
                return metadata
            
            # Heuristic 3: Check filename for keywords
            filename_lower = metadata["filename"].lower()
            if any(keyword in filename_lower for keyword in ["xray", "radiograph", "ct", "mri"]):
                metadata["type"] = "medical"
            elif any(keyword in filename_lower for keyword in ["satellite", "aerial", "landsat"]):
                metadata["type"] = "satellite"
            elif any(keyword in filename_lower for keyword in ["document", "receipt", "invoice"]):
                metadata["type"] = "document"
            
            return metadata
            
        except Exception as e:
            print(f"[ModelSelector] Image type detection failed: {e}")
            return {"type": "general", "error": str(e)}
    
    def select_best_strategy(self, image_path: str) -> Optional[ModelStrategy]:
        """
        Select the best strategy for this image.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Best ModelStrategy or None if no strategies available
        """
        if not self.strategies:
            return None
        
        metadata = self.detect_image_type(image_path)
        
        # Score each available strategy
        scored_strategies = []
        for strategy in self.strategies:
            if not strategy.is_available():
                continue
            
            suitability = strategy.is_suitable_for(image_path, metadata)
            scored_strategies.append((strategy, suitability))
        
        if not scored_strategies:
            return None
        
        # Sort by suitability (descending), then by priority (ascending)
        scored_strategies.sort(key=lambda x: (x[1], -x[0].priority), reverse=True)
        
        best_strategy = scored_strategies[0][0]
        print(f"[ModelSelector] Selected: {best_strategy.model_name} "
              f"(suitability: {scored_strategies[0][1]:.2f})")
        
        return best_strategy
    
    def predict_with_fallback(self, image_path: str) -> Dict[str, Any]:
        """
        Execute prediction with intelligent fallback.
        
        Strategy:
        1. Detect image type
        2. Sort strategies by suitability
        3. Try each strategy in order
        4. Return first result with confidence >= threshold
        5. If none meet threshold, return best result
        
        Args:
            image_path: Path to image file
            
        Returns:
            Prediction result dictionary with best available result
        """
        if not self.strategies:
            return {
                "error": "No strategies available",
                "status": "ERROR",
                "confidence": 0.0
            }
        
        metadata = self.detect_image_type(image_path)
        print(f"[ModelSelector] Image type detected: {metadata.get('type', 'unknown')}")
        
        # Sort strategies by suitability and priority
        available_strategies = [s for s in self.strategies if s.is_available()]
        if not available_strategies:
            return {
                "error": "No available strategies",
                "status": "ERROR",
                "confidence": 0.0
            }
        
        scored_strategies = [
            (s, s.is_suitable_for(image_path, metadata))
            for s in available_strategies
        ]
        scored_strategies.sort(key=lambda x: (x[1], -x[0].priority), reverse=True)
        
        # Try strategies in order
        results = []
        for strategy, suitability in scored_strategies:
            try:
                print(f"[ModelSelector] Trying {strategy.model_name} "
                      f"(suitability: {suitability:.2f})...")
                
                result = strategy.predict(image_path)
                confidence = strategy.get_confidence(result)
                
                result["strategy_used"] = strategy.model_name
                result["suitability_score"] = round(suitability, 2)
                results.append(result)
                
                print(f"[ModelSelector] {strategy.model_name} → "
                      f"confidence: {confidence:.2f}")
                
                # If confidence meets threshold, return immediately
                if confidence >= self.confidence_threshold:
                    print(f"[ModelSelector] ✅ Confidence threshold met!")
                    return result
                
            except Exception as e:
                print(f"[ModelSelector] ❌ {strategy.model_name} failed: {e}")
                continue
        
        # No strategy met threshold - return best result
        if results:
            best_result = max(results, key=lambda r: r.get("confidence", 0))
            print(f"[ModelSelector] ⚠️ No strategy met threshold. "
                  f"Returning best: {best_result.get('strategy_used')} "
                  f"({best_result.get('confidence', 0):.2f})")
            return best_result
        
        return {
            "error": "All strategies failed",
            "status": "ERROR",
            "confidence": 0.0
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get selector statistics.
        
        Returns:
            Dictionary with registered strategies and their availability
        """
        return {
            "total_strategies": len(self.strategies),
            "available_strategies": sum(1 for s in self.strategies if s.is_available()),
            "strategies": [
                {
                    "name": s.model_name,
                    "priority": s.priority,
                    "available": s.is_available()
                }
                for s in self.strategies
            ],
            "confidence_threshold": self.confidence_threshold
        }
