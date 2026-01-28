import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

print("="*60)
print("VISION ENGINE DIAGNOSTIC TEST")
print("="*60)

# Test 1: Check if vision engine loads
print("\n[1] Testing Vision Engine Initialization...")
try:
    from src.layer1_core.engines.vision_engine import cv_model
    print(f"    ✓ Vision engine imported")
    print(f"    Model ready: {cv_model.model_ready}")
    
    stats = cv_model.get_stats()
    print(f"\n    Registered strategies: {len(stats.get('strategies', []))}")
    for strategy in stats.get('strategies', []):
        status = "✓" if strategy['available'] else "✗"
        print(f"      {status} {strategy['name']} (priority: {strategy['priority']})")
except Exception as e:
    print(f"    ✗ Failed to load vision engine: {e}")
    import traceback
    traceback.print_exc()

# Test 2: Check if image file exists
print("\n[2] Testing Image File Access...")
test_images = [
    "data/bronze/gatito.jpg",
    "data/bronze/cat.jpg.jpg",
    "data/bronze/dog.jpg.jpg"
]

for img_path in test_images:
    from pathlib import Path
    exists = Path(img_path).exists()
    status = "✓" if exists else "✗"
    print(f"    {status} {img_path}")

# Test 3: Try to analyze an image
print("\n[3] Testing Image Analysis...")
try:
    from src.layer2_mcp.tools.ai import analyze_image_defects
    result_json = analyze_image_defects("data/bronze/gatito.jpg")
    print(f"    Result: {result_json[:300]}...")
except Exception as e:
    print(f"    ✗ Failed to analyze image: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
