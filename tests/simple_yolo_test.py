"""
Simple YOLO test - Direct prediction
"""
import sys
sys.path.insert(0, '.')

print("Testing YOLO directly...")
from src.layer1_core.engines.vision_engine import cv_model

print(f"Engine: {cv_model.engine_type}")
print(f"Ready: {cv_model.model_ready}")

if cv_model.model_ready:
    result = cv_model.predict("data/bronze/gatito.jpg")
    print(f"\nStatus: {result.get('status')}")
    print(f"Detections: {len(result.get('detections', []))}")
    
    for det in result.get('detections', [])[:3]:
        print(f"  - {det['class']}: {det['confidence']:.2f}")
