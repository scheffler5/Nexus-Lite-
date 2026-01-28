import os
import sys
import json
from datetime import datetime

# Setup path
# project_root is two levels up from this file if placed in tests/
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.layer1_core.pipelines.training_structurer import TrainingStructurer

def test_gold_promotion():
    structurer = TrainingStructurer()
    
    # Dummy data
    image_path = "data/bronze/gatito.jpg"
    meta_path = "data/silver/gatito_meta.json"
    feedback = "O gatito está muito fofo e a detecção foi precisa. 5 estrelas."
    
    # Create folders
    os.makedirs("data/bronze", exist_ok=True)
    os.makedirs("data/silver", exist_ok=True)
    
    # Ensure source files exist for test
    if not os.path.exists(image_path):
        with open(image_path, "w") as f: f.write("dummy image content")
    
    if not os.path.exists(meta_path):
        with open(meta_path, "w") as f: json.dump({"test": "data", "source": "silver"}, f)
        
    print(f"🚀 Promoting {image_path} to Gold...")
    try:
        gold_dir = structurer.promote_to_gold(image_path, meta_path, feedback)
        
        print(f"✅ Promotion successful. Folder: {gold_dir}")
        
        # Verify
        if not os.path.exists(gold_dir): raise Exception("Gold directory not created")
        if not os.path.exists(os.path.join(gold_dir, "gatito.jpg")): raise Exception("Image not copied")
        if not os.path.exists(os.path.join(gold_dir, "metadata.json")): raise Exception("Metadata not copied")
        if not os.path.exists(os.path.join(gold_dir, "feedback.txt")): raise Exception("Feedback not saved")
        
        with open(os.path.join(gold_dir, "feedback.txt"), "r", encoding="utf-8") as f:
            content = f.read()
            if content != feedback: raise Exception("Feedback content mismatch")
            
        print("🔥 All Verifications PASSED!")
    except Exception as e:
        print(f"❌ Test Failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_gold_promotion()
