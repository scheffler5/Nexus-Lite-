import os
import sys
import json
import shutil
from datetime import datetime

# Setup path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.layer1_core.pipelines.training_structurer import TrainingStructurer, IngestionVerdict

def test_verdict_logic():
    print("🧪 Testing IngestionVerdict Logic...")
    
    # CASE 1: GOLD (Perfect Sample)
    case_gold = IngestionVerdict(
        confidence=0.98,
        suitability_score=0.9,
        top_5=[{"class": "hammer", "confidence": 0.98}, {"class": "pliers", "confidence": 0.05}],
        detection_count=1
    )
    print(f"   - Golden Case: {case_gold.promotion_status} (Expected: GOLD)")
    assert case_gold.promotion_status == "GOLD"

    # CASE 2: SILVER (Low Suitability)
    case_silver_suit = IngestionVerdict(
        confidence=0.98,
        suitability_score=0.7, # Image quality issue
        top_5=[{"class": "hammer", "confidence": 0.98}, {"class": "pliers", "confidence": 0.05}],
        detection_count=1
    )
    print(f"   - Silver Case (Low Suitability): {case_silver_suit.promotion_status} (Expected: SILVER)")
    assert case_silver_suit.promotion_status == "SILVER"

    # CASE 3: SILVER (Low Confidence but still okay)
    case_silver_conf = IngestionVerdict(
        confidence=0.85,
        suitability_score=0.9,
        top_5=[{"class": "hammer", "confidence": 0.85}, {"class": "pliers", "confidence": 0.05}],
        detection_count=1
    )
    print(f"   - Silver Case (Medium Confidence): {case_silver_conf.promotion_status} (Expected: SILVER)")
    assert case_silver_conf.promotion_status == "SILVER"

    # CASE 4: REJECT (Low Confidence)
    case_reject = IngestionVerdict(
        confidence=0.4,
        suitability_score=0.5,
        top_5=[{"class": "hammer", "confidence": 0.4}, {"class": "pliers", "confidence": 0.3}],
        detection_count=0
    )
    print(f"   - Reject Case: {case_reject.promotion_status} (Expected: REJECT)")
    assert case_reject.promotion_status == "REJECT"

    # CASE 5: SILVER (Low Entropy Gap - Ambiguity)
    case_ambiguous = IngestionVerdict(
        confidence=0.95,
        suitability_score=0.9,
        top_5=[{"class": "hammer", "confidence": 0.45}, {"class": "hatchet", "confidence": 0.40}],
        detection_count=1
    )
    # Gap is 0.45 - 0.40 = 0.05 ( < 0.8 )
    print(f"   - Ambiguous Case: {case_ambiguous.promotion_status} (Expected: SILVER)")
    assert case_ambiguous.promotion_status == "SILVER"

    print("🔥 Verdict Logic Tests PASSED!")

def test_promotion_routing():
    print("\n📁 Testing Promotion Routing (Folder Structure)...")
    structurer = TrainingStructurer()
    
    # Mock data
    image_uri = "data/bronze/test_v.jpg"
    silver_meta = "data/silver/test_v_meta.json"
    os.makedirs("data/bronze", exist_ok=True)
    os.makedirs("data/silver", exist_ok=True)
    with open(image_uri, "w") as f: f.write("img")
    with open(silver_meta, "w") as f: json.dump({"conf": 0.9}, f)
    
    # 1. Promote to Automatic (GOLD)
    gold_dir = structurer.promote_to_gold(image_uri, silver_meta, target_zone="automatic")
    print(f"   - GOLD folder created: {gold_dir}")
    assert "data/gold/automatic" in gold_dir.replace("\\", "/")
    
    # 2. Promote to Feedback (SILVER)
    silver_dir = structurer.promote_to_gold(image_uri, silver_meta, target_zone="feedback")
    print(f"   - SILVER folder created: {silver_dir}")
    assert "data/gold/feedback" in silver_dir.replace("\\", "/")

    print("🔥 Routing Tests PASSED!")

if __name__ == "__main__":
    try:
        test_verdict_logic()
        test_promotion_routing()
    except Exception as e:
        print(f"❌ Verification Failed: {e}")
        sys.exit(1)
