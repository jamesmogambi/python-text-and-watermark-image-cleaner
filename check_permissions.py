"""
Check Firebase Storage permissions
"""
from pathlib import Path
from PIL import Image, ImageDraw
from firebase_utils import init_firebase, upload_image_to_storage

def test_upload():
    print("=" * 50)
    print("🔍 Testing Storage Permissions")
    print("=" * 50)
    
    try:
        init_firebase()
        print("✅ Firebase initialized")
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
        return
    
    img = Image.new('RGB', (100, 100), color='white')
    draw = ImageDraw.Draw(img)
    draw.text((20, 40), "TEST", fill='black')
    
    path = "test_permissions/test.png"
    print(f"\n📤 Attempting to upload test image to: {path}")
    
    url = upload_image_to_storage(img, path)
    
    if url:
        print(f"\n✅ SUCCESS! Upload worked!")
        print(f"   URL: {url[:80]}...")
        print(f"\n✅ Your permissions are set correctly!")
    else:
        print(f"\n❌ Upload failed! Still having permission issues.")
        print("\nPlease make sure you added:")
        print("   - roles/storage.objectAdmin")
        print("   - roles/storage.objectViewer")
        print("   - Wait 1-2 minutes for permissions to propagate")

if __name__ == "__main__":
    test_upload()