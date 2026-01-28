"""
Test Multi-Model Vision Engine
Tests intelligent model selection and fallback
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.layer1_core.engines.vision_engine import VisionEngine


def test_general_image():
    """Test with general image (should use YOLO)"""
    print("\n" + "="*60)
    print("TEST 1: General Image (Cat)")
    print("="*60)
    
    engine = VisionEngine(confidence_threshold=0.7)
    result = engine.predict("data/bronze/gatito.jpg")
    
    print(f"\n✅ Result:")
    print(f"   Strategy: {result.get('strategy_used', 'N/A')}")
    print(f"   Status: {result.get('status', 'N/A')}")
    print(f"   Confidence: {result.get('confidence', 0):.2f}")
    
    if result.get('detections'):
        print(f"   Detections: {len(result['detections'])}")
        for det in result['detections'][:3]:  # Show first 3
            print(f"      - {det['class']}: {det['confidence']:.2f}")
    
    assert result['status'] == 'ANALYZED', "Analysis should succeed"
    assert result.get('strategy_used') in ['YOLOv8', 'ResNet-50'], "Should use YOLO or ResNet"
    
    print("\n✅ Test 1 PASSED")
    return result


def test_engine_stats():
    """Test engine statistics"""
    print("\n" + "="*60)
    print("TEST 2: Engine Statistics")
    print("="*60)
    
    engine = VisionEngine()
    stats = engine.get_stats()
    
    print(f"\n📊 Engine Stats:")
    print(f"   Total Strategies: {stats['total_strategies']}")
    print(f"   Available: {stats['available_strategies']}")
    print(f"   Confidence Threshold: {stats['confidence_threshold']}")
    
    print(f"\n   Registered Models:")
    for strategy in stats['strategies']:
        status = "✓" if strategy['available'] else "✗"
        print(f"      {status} {strategy['name']} (priority: {strategy['priority']})")
    
    assert stats['available_strategies'] > 0, "At least one strategy should be available"
    
    print("\n✅ Test 2 PASSED")
    return stats


def test_image_type_detection():
    """Test image type detection"""
    print("\n" + "="*60)
    print("TEST 3: Image Type Detection")
    print("="*60)
    
    engine = VisionEngine()
    
    # Test with general image
    metadata = engine.selector.detect_image_type("data/bronze/gatito.jpg")
    print(f"\n📷 gatito.jpg:")
    print(f"   Type: {metadata.get('type')}")
    print(f"   Size: {metadata.get('size')}")
    print(f"   Mode: {metadata.get('mode')}")
    
    assert metadata['type'] in ['general', 'medical', 'satellite'], "Should detect valid type"
    
    print("\n✅ Test 3 PASSED")
    return metadata


if __name__ == "__main__":
    print("\n🧪 Multi-Model Vision Engine Tests")
    print("="*60)
    
    try:
        # Run tests
        result1 = test_general_image()
        stats = test_engine_stats()
        metadata = test_image_type_detection()
        
        print("\n" + "="*60)
        print("✅ ALL TESTS PASSED!")
        print("="*60)
        
        print(f"\n📝 Summary:")
        print(f"   - {stats['available_strategies']} models available")
        print(f"   - Primary strategy: {result1.get('strategy_used')}")
        print(f"   - Confidence: {result1.get('confidence', 0):.2%}")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
