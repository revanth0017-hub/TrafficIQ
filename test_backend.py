"""
Test script to verify YOLOv8 backend is working properly
"""
from analytics_engine import run_traffiq
import json

print("="*70)
print("🧪 TESTING TRAFFIQ BACKEND - YOLOv8 Detection")
print("="*70)

# Test with the traffic.mp4 file
video_path = "traffic.mp4"

print(f"\n📹 Testing with video: {video_path}")
print("⏳ Starting analysis...\n")

try:
    result = run_traffiq(video_path)
    
    print("\n" + "="*70)
    print("✅ BACKEND TEST COMPLETED!")
    print("="*70)
    print("\n📊 RESULTS:\n")
    print(json.dumps(result, indent=2))
    print("\n" + "="*70)
    
except Exception as e:
    print("\n" + "="*70)
    print("❌ ERROR OCCURRED!")
    print("="*70)
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
