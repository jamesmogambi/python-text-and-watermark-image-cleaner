"""
Test script - Process just ONE image from Firestore
"""
import asyncio
import tempfile
import traceback
from pathlib import Path
import aiohttp
import aiofiles
from PIL import Image
import numpy as np

from config import (
    DETECTION_METHOD,
    DEBUG_MODE,
    DEBUG_OUTPUT_DIR,
    ESCORT_COLLECTION,
    STORAGE_PATH_PREFIX,
    INPAINT_RADIUS,
    OUTPUT_IMAGE_FORMAT
)
from firebase_utils import init_firebase, get_db, upload_image_to_storage, update_escort_images
from watermark_detector import WatermarkDetector
from image_cleaner import remove_watermark

async def download_one_image(session: aiohttp.ClientSession, url: str, path: Path) -> bool:
    try:
        async with session.get(url, timeout=30) as response:
            if response.status == 200:
                async with aiofiles.open(path, 'wb') as f:
                    await f.write(await response.read())
                return True
            print(f"  ❌ Download failed with status: {response.status}")
            return False
    except Exception as e:
        print(f"  ❌ Error downloading: {e}")
        return False

async def test_one_image():
    print("=" * 60)
    print("🧪 TEST MODE - Processing One Image")
    print("=" * 60)
    
    try:
        init_firebase()
        db = get_db()
        print("✅ Firebase initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize Firebase: {e}")
        return
    
    print("\n📊 Fetching escorts from Firestore...")
    escorts_ref = db.collection(ESCORT_COLLECTION)
    docs = escorts_ref.limit(5).stream()
    
    escort = None
    escort_id = None
    image_url = None
    image_index = 0
    
    for doc in docs:
        data = doc.to_dict()
        images = data.get('images', [])
        if images and len(images) > 0:
            escort = data
            escort_id = doc.id
            image_url = images[0]
            image_index = 0
            print(f"✅ Found escort: {escort.get('name', escort_id)}")
            print(f"   📸 Has {len(images)} images, using first one")
            break
    
    if not escort or not image_url:
        print("\n❌ No escorts with images found in the database!")
        return
    
    print(f"\n📸 Image URL: {image_url[:80]}...")
    
    debug_dir = DEBUG_OUTPUT_DIR if DEBUG_MODE else None
    detector = WatermarkDetector(debug=DEBUG_MODE, debug_output_dir=debug_dir)
    
    print(f"\n🔍 Detection method: {DETECTION_METHOD}")
    print(f"🧹 Inpaint radius: {INPAINT_RADIUS}")
    print(f"🐛 Debug mode: {DEBUG_MODE}")
    
    temp_files = []
    
    try:
        async with aiohttp.ClientSession() as session:
            print("\n📥 Downloading image...")
            temp_input = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
            temp_input_path = Path(temp_input.name)
            temp_files.append(temp_input_path)
            
            downloaded = await download_one_image(session, image_url, temp_input_path)
            if not downloaded:
                print("❌ Failed to download image")
                return
            
            print(f"✅ Downloaded to: {temp_input_path}")
            print(f"   Size: {temp_input_path.stat().st_size} bytes")
            
            print("\n🔧 Processing image with watermark removal...")
            cleaned_image = remove_watermark(
                temp_input_path,
                detector,
                DETECTION_METHOD,
                INPAINT_RADIUS
            )
            
            if cleaned_image is None:
                print("❌ Failed to process image")
                return
            
            output_path = Path("test_output.png")
            cleaned_image.save(output_path)
            print(f"✅ Cleaned image saved locally to: {output_path}")
            
            original_size = temp_input_path.stat().st_size
            from io import BytesIO
            img_bytes_io = BytesIO()
            cleaned_image.save(img_bytes_io, format=OUTPUT_IMAGE_FORMAT)
            new_size = len(img_bytes_io.getvalue())
            
            print(f"\n📊 Size comparison:")
            print(f"   Original: {original_size} bytes")
            print(f"   Cleaned:  {new_size} bytes")
            print(f"   Change:   {(new_size - original_size) / original_size * 100:.1f}%")
            
            if new_size < original_size * 0.9 or new_size > original_size * 1.1:
                print("   ✅ Significant change detected - watermark likely removed!")
            else:
                print("   ⚠️ Minimal change - no watermark detected or removal didn't change much")
            
            print("\n📤 Upload to Firebase Storage?")
            upload = input("   Upload cleaned image to Firebase? (y/n): ").strip().lower()
            
            if upload == 'y':
                dest_path = f"{STORAGE_PATH_PREFIX}/{escort_id}/test_cleaned_{int(asyncio.get_event_loop().time())}.{OUTPUT_IMAGE_FORMAT.lower()}"
                
                print(f"   Uploading to: {dest_path}")
                img_bytes_io.seek(0)
                new_url = upload_image_to_storage(cleaned_image, dest_path)
                
                if new_url:
                    print(f"   ✅ Upload successful!")
                    print(f"   🔗 URL: {new_url}")
                    
                    update = input("\n   Update Firestore with new URL? (y/n): ").strip().lower()
                    if update == 'y':
                        try:
                            images = escort.get('images', [])
                            images[image_index] = new_url
                            update_escort_images(escort_id, images)
                            print(f"   ✅ Firestore updated for {escort.get('name', escort_id)}")
                        except Exception as e:
                            print(f"   ❌ Error updating Firestore: {e}")
                else:
                    print("   ❌ Upload failed!")
            
            if DEBUG_MODE and DEBUG_OUTPUT_DIR:
                print(f"\n🐛 Debug masks saved to: {DEBUG_OUTPUT_DIR}/")
            
            print("\n" + "=" * 60)
            print("✅ Test Complete!")
            print("=" * 60)
            print(f"\n📁 Local output: {output_path}")
            
    except Exception as e:
        print(f"\n❌ Error during test: {e}")
        traceback.print_exc()
    
    finally:
        for temp_file in temp_files:
            try:
                temp_file.unlink()
            except:
                pass

async def main():
    await test_one_image()

if __name__ == "__main__":
    asyncio.run(main())