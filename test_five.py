"""
Test script - Process first 5 escorts
"""
import asyncio
import traceback
from firebase_utils import init_firebase
from main import EscortImageCleaner

async def main():
    print("=" * 50)
    print("🧪 TEST MODE - Processing 5 Escorts")
    print("=" * 50)
    
    try:
        init_firebase()
        cleaner = EscortImageCleaner()
        await cleaner.process_all_escorts(limit=5)
        
        print("\n" + "=" * 50)
        print("✅ Test Complete!")
        print("=" * 50)
        print(f"   ✅ Cleaned: {cleaner.processed_count}")
        print(f"   ❌ Failed: {cleaner.failed_count}")
        print(f"   ⚠️ No watermark: {cleaner.no_watermark_count}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())