"""
Test the watermark detector on a single image before running the full process
"""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
from watermark_detector import WatermarkDetector
from image_cleaner import remove_watermark

def test_single_image(image_path: Path, output_path: Path = None):
    """
    Test the watermark removal on a single image
    
    Args:
        image_path: Path to the image to test
        output_path: Where to save the cleaned image (optional)
    """
    print("=" * 50)
    print(f"🔍 Testing on: {image_path}")
    print("=" * 50)
    
    if not image_path.exists():
        print(f"❌ Test image not found: {image_path}")
        print("Please place a test image in the current directory or provide the full path")
        return
    
    # Initialize detector with debug mode
    detector = WatermarkDetector(debug=True, debug_output_dir=Path("debug_test"))
    
    # Test each detection method
    methods = ["multi", "edge", "brightness", "gradient", "logo", "color"]
    
    image = Image.open(image_path).convert('RGBA')
    original_size = image.size
    print(f"📐 Image size: {original_size[0]}x{original_size[1]}")
    
    results = []
    
    for method in methods:
        print(f"\n📌 Testing method: {method}")
        print("-" * 30)
        
        # Detect watermark
        mask = detector.detect_watermark(image, method)
        
        if np.sum(mask) > 0:
            height, width = mask.shape
            coverage = (np.sum(mask) / (height * width)) * 100
            print(f"   ✅ Detected {np.sum(mask)} pixels")
            print(f"   📊 Coverage: {coverage:.2f}% of image")
            
            # Save mask for inspection
            mask_path = Path(f"debug_test/mask_{method}.png")
            mask_img = Image.fromarray(mask)
            mask_img.save(mask_path)
            print(f"   💾 Mask saved to: {mask_path}")
            
            # Attempt to remove watermark
            cleaned = remove_watermark(image_path, detector, method, radius=3)
            
            if cleaned:
                if output_path:
                    save_path = output_path.parent / f"{output_path.stem}_{method}{output_path.suffix}"
                    cleaned.save(save_path)
                    print(f"   💾 Cleaned image saved to: {save_path}")
                results.append((method, True, coverage))
            else:
                results.append((method, False, coverage))
        else:
            print(f"   ⚠️ No watermark detected")
            results.append((method, False, 0))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 SUMMARY")
    print("=" * 50)
    for method, success, coverage in results:
        status = "✅" if success else "⚠️"
        print(f"   {status} {method}: {'Detected' if coverage > 0 else 'Not detected'} (Coverage: {coverage:.2f}%)")
    
    print("\n💡 Recommendation:")
    print("   Use the method that best detected the watermark")
    print("   Try 'multi' if you want to use all methods combined")

def create_test_image_with_watermark():
    """
    Create a test image with a simulated watermark
    """
    # Create a blank image
    img = Image.new('RGB', (800, 600), color='white')
    draw = ImageDraw.Draw(img)
    
    # Draw some random shapes (simulating a photo)
    draw.rectangle([100, 100, 700, 500], fill='lightgray')
    draw.ellipse([200, 150, 600, 450], fill='gray')
    draw.rectangle([300, 250, 500, 350], fill='darkgray')
    
    # Add a watermark
    draw.text((650, 550), "SAMPLE WATERMARK", fill='black', font=None)
    draw.text((50, 50), "LOGO", fill='red', font=None)
    
    # Save
    test_path = Path("test_image_with_watermark.jpg")
    img.save(test_path)
    print(f"✅ Created test image: {test_path}")
    return test_path

if __name__ == "__main__":
    # Create a test image if none exists
    test_image = Path("test_image.jpg")
    
    if not test_image.exists():
        print("No test image found. Creating one...")
        test_image = create_test_image_with_watermark()
    
    # Run the test
    output = Path("test_output.png")
    test_single_image(test_image, output)
    
    print("\n" + "=" * 50)
    print("To test on your own image, run:")
    print(f"  python -c \"from test_script import test_single_image; test_single_image(Path('your_image.jpg'), Path('output.png'))\"")