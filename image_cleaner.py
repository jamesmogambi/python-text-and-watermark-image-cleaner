"""
Core image cleaning logic using inpainting
"""
from pathlib import Path
from typing import Optional
from PIL import Image
import numpy as np
import cv2

from config import INPAINT_RADIUS, INPAINT_METHOD
from watermark_detector import WatermarkDetector

def remove_watermark(
    image_path: Path,
    detector: WatermarkDetector,
    method: str = "multi",
    radius: int = INPAINT_RADIUS
) -> Optional[Image.Image]:
    """
    Remove watermarks using OpenCV's inpainting.
    """
    try:
        img = cv2.imread(str(image_path))
        if img is None:
            raise ValueError(f"Cannot read image: {image_path}")
        
        pil_image = Image.open(image_path).convert('RGBA')
        mask = detector.detect_watermark(pil_image, method)
        
        if np.sum(mask) == 0:
            return pil_image
        
        if INPAINT_METHOD == "ns":
            inpaint_method = cv2.INPAINT_NS
        else:
            inpaint_method = cv2.INPAINT_TELEA
        
        result = cv2.inpaint(img, mask, radius, inpaint_method)
        result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
        cleaned_image = Image.fromarray(result_rgb)
        
        return cleaned_image
        
    except Exception as e:
        print(f"  ❌ Error processing {image_path}: {e}")
        return None