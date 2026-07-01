"""
Main entry point for the image cleaner script
"""
import asyncio
import tempfile
import traceback
from pathlib import Path
from typing import Dict, Any
import aiohttp
import aiofiles
from PIL import Image
import numpy as np
from tqdm.asyncio import tqdm

from config import (
    BATCH_SIZE,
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

class EscortImageCleaner:
    def __init__(self, 
                 batch_size: int = BATCH_SIZE,
                 detection_method: str = DETECTION_METHOD,
                 debug: bool = DEBUG_MODE):
        self.batch_size = batch_size
        self.detection_method = detection_method
        self.debug = debug
        
        self.db = get_db()
        debug_dir = DEBUG_OUTPUT_DIR if debug else None
        self.detector = WatermarkDetector(debug=debug, debug_output_dir=debug_dir)
        
        self.processed_count = 0
        self.failed_count = 0
        self.no_watermark_count = 0
        
        print(f"\n🔍 Detection method: {detection_method}")
        print(f"🧹 Inpaint radius: {INPAINT_RADIUS}")
        print(f"🐛 Debug mode: {debug}")
    
    async def download_image(self, session: aiohttp.ClientSession, 
                            url: str, path: Path) -> bool:
        try:
            async with session.get(url, timeout=30) as response:
                if response.status == 200:
                    async with aiofiles.open(path, 'wb') as f:
                        await f.write(await response.read())
                    return True
                return False
        except Exception as e:
            print(f"  ❌ Error downloading: {e}")
            return False
    
    async def process_escort(self, escort: Dict[str, Any], 
                            session: aiohttp.ClientSession):
        escort_id = escort.get('id')
        if not escort_id:
            return
        
        images = escort.get('images', [])
        if not images:
            return
        
        name = escort.get('name', escort_id)
        print(f"\n📸 Processing: {name} ({len(images)} images)")
        
        new_images = []
        temp_files = []
        
        for idx, image_url in enumerate(images, 1):
            try:
                temp_input = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
                temp_input_path = Path(temp_input.name)
                temp_files.append(temp_input_path)
                
                downloaded = await self.download_image(session, image_url, temp_input_path)
                if not downloaded:
                    new_images.append(image_url)
                    self.failed_count += 1
                    continue
                
                cleaned_image = remove_watermark(
                    temp_input_path,
                    self.detector,
                    self.detection_method,
                    INPAINT_RADIUS
                )
                
                if cleaned_image is None:
                    new_images.append(image_url)
                    self.failed_count += 1
                    continue
                
                original_size = temp_input_path.stat().st_size
                from io import BytesIO
                img_bytes_io = BytesIO()
                cleaned_image.save(img_bytes_io, format=OUTPUT_IMAGE_FORMAT)
                img_bytes = img_bytes_io.getvalue()
                new_size = len(img_bytes)
                
                if new_size < original_size * 0.9 or new_size > original_size * 1.1:
                    dest_path = f"{STORAGE_PATH_PREFIX}/{escort_id}/cleaned_{idx}_{int(asyncio.get_event_loop().time())}.{OUTPUT_IMAGE_FORMAT.lower()}"
                    
                    img_bytes_io.seek(0)
                    new_url = upload_image_to_storage(cleaned_image, dest_path)
                    
                    if new_url:
                        new_images.append(new_url)
                        self.processed_count += 1
                        print(f"  ✅ Cleaned image {idx}/{len(images)}")
                    else:
                        new_images.append(image_url)
                        self.failed_count += 1
                else:
                    new_images.append(image_url)
                    self.no_watermark_count += 1
                    print(f"  ⚠️ No watermark detected in image {idx}/{len(images)}")
                
            except Exception as e:
                print(f"  ❌ Failed to process image {idx}: {e}")
                new_images.append(image_url)
                self.failed_count += 1
        
        if new_images:
            try:
                changed = False
                for i, (old, new) in enumerate(zip(images, new_images)):
                    if old != new:
                        changed = True
                        break
                
                if changed:
                    update_escort_images(escort_id, new_images)
                    print(f"  ✅ Updated Firestore for {name}")
                else:
                    print(f"  ℹ️ No changes needed for {name}")
            except Exception as e:
                print(f"  ❌ Error updating Firestore: {e}")
        
        for temp_file in temp_files:
            try:
                temp_file.unlink()
            except:
                pass
    
    async def process_all_escorts(self, limit: int = None):
        escorts_ref = self.db.collection(ESCORT_COLLECTION)
        docs = escorts_ref.stream()
        
        escorts = []
        for doc in docs:
            data = doc.to_dict()
            data['id'] = doc.id
            escorts.append(data)
        
        if limit:
            escorts = escorts[:limit]
        
        print(f"\n📊 Found {len(escorts)} escorts with images")
        
        if len(escorts) == 0:
            print("No escorts found. Exiting.")
            return
        
        async with aiohttp.ClientSession() as session:
            total_batches = (len(escorts) + self.batch_size - 1) // self.batch_size
            
            for i in range(0, len(escorts), self.batch_size):
                batch = escorts[i:i + self.batch_size]
                print(f"\n📦 Processing batch {i//self.batch_size + 1}/{total_batches}")
                
                tasks = [
                    self.process_escort(escort, session)
                    for escort in batch
                ]
                
                for task in tqdm(
                    asyncio.as_completed(tasks),
                    total=len(batch),
                    desc="Processing escorts"
                ):
                    await task
                
                print(f"\n📊 Progress: {self.processed_count} cleaned, "
                      f"{self.failed_count} failed, "
                      f"{self.no_watermark_count} no watermark detected")

async def main():
    print("=" * 50)
    print("🚀 IMAGE CLEANER - Escort Photo Processor")
    print("=" * 50)
    
    try:
        init_firebase()
        cleaner = EscortImageCleaner()
        await cleaner.process_all_escorts(limit=None)
        
        print("\n" + "=" * 50)
        print("🎉 Processing Complete!")
        print("=" * 50)
        print(f"   ✅ Cleaned: {cleaner.processed_count}")
        print(f"   ❌ Failed: {cleaner.failed_count}")
        print(f"   ⚠️ No watermark: {cleaner.no_watermark_count}")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Process interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())