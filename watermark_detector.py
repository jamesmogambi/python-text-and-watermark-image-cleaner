"""
Watermark detection using multiple computer vision techniques
"""
import numpy as np
from PIL import Image
import cv2
from sklearn.cluster import DBSCAN
from pathlib import Path
from typing import List, Optional

class WatermarkDetector:
    """
    Detects watermarks in images using multiple computer vision methods.
    """
    
    def __init__(self, debug: bool = False, debug_output_dir: Optional[Path] = None):
        self.debug = debug
        self.debug_output_dir = debug_output_dir
        self.detection_stats = {}
        
        if debug and debug_output_dir:
            debug_output_dir.mkdir(exist_ok=True, parents=True)
    
    def detect_by_edge_detection(self, image: Image.Image) -> np.ndarray:
        """Detect watermarks using edge detection."""
        try:
            img_cv = np.array(image.convert('RGB'))
            gray = cv2.cvtColor(img_cv, cv2.COLOR_RGB2GRAY)
            height, width = gray.shape
            
            edges = cv2.Canny(gray, 30, 100)
            kernel = np.ones((3, 3), np.uint8)
            edges = cv2.dilate(edges, kernel, iterations=1)
            edges = cv2.erode(edges, kernel, iterations=1)
            
            edge_points = np.column_stack(np.where(edges > 0))
            if len(edge_points) > 10:
                clustering = DBSCAN(eps=5, min_samples=5).fit(edge_points)
                labels = clustering.labels_
                
                mask = np.zeros((height, width), dtype=np.uint8)
                for label in set(labels):
                    if label == -1:
                        continue
                    cluster_points = edge_points[labels == label]
                    if len(cluster_points) > 50:
                        for y, x in cluster_points:
                            mask[y, x] = 255
            
            mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)
            mask = cv2.erode(mask, np.ones((3, 3), np.uint8), iterations=1)
            
            return mask
            
        except Exception as e:
            print(f"  ⚠️ Edge detection failed: {e}")
            return np.zeros((image.height, image.width), dtype=np.uint8)
    
    def detect_by_brightness(self, image: Image.Image) -> np.ndarray:
        """Detect watermarks using brightness analysis."""
        try:
            img_cv = np.array(image.convert('RGB'))
            gray = cv2.cvtColor(img_cv, cv2.COLOR_RGB2GRAY)
            height, width = gray.shape
            
            _, bright_mask = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
            _, dark_mask = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY_INV)
            
            combined = cv2.bitwise_or(bright_mask, dark_mask)
            kernel = np.ones((3, 3), np.uint8)
            combined = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel)
            combined = cv2.dilate(combined, np.ones((5, 5), np.uint8), iterations=2)
            
            return combined
            
        except Exception as e:
            print(f"  ⚠️ Brightness detection failed: {e}")
            return np.zeros((image.height, image.width), dtype=np.uint8)
    
    def detect_by_gradient(self, image: Image.Image) -> np.ndarray:
        """Detect semi-transparent overlays using gradient analysis."""
        try:
            img_cv = np.array(image.convert('RGB'))
            gray = cv2.cvtColor(img_cv, cv2.COLOR_RGB2GRAY)
            height, width = gray.shape
            
            grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
            
            if gradient_magnitude.max() > 0:
                gradient_magnitude = (gradient_magnitude / gradient_magnitude.max() * 255).astype(np.uint8)
            
            _, mask = cv2.threshold(gradient_magnitude, 50, 255, cv2.THRESH_BINARY)
            mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)
            
            return mask
            
        except Exception as e:
            print(f"  ⚠️ Gradient detection failed: {e}")
            return np.zeros((image.height, image.width), dtype=np.uint8)
    
    def detect_logo_pattern(self, image: Image.Image) -> np.ndarray:
        """Detect logo-like watermarks using feature matching."""
        try:
            img_cv = np.array(image.convert('RGB'))
            gray = cv2.cvtColor(img_cv, cv2.COLOR_RGB2GRAY)
            height, width = gray.shape
            
            sift = cv2.SIFT_create()
            keypoints = sift.detect(gray, None)
            
            if not keypoints or len(keypoints) < 10:
                return np.zeros((height, width), dtype=np.uint8)
            
            mask = np.zeros((height, width), dtype=np.uint8)
            for kp in keypoints:
                x, y = int(kp.pt[0]), int(kp.pt[1])
                size = int(kp.size)
                cv2.circle(mask, (x, y), size // 2, 255, -1)
            
            kernel = np.ones((7, 7), np.uint8)
            mask = cv2.dilate(mask, kernel, iterations=2)
            
            return mask
            
        except Exception as e:
            print(f"  ⚠️ Logo pattern detection failed: {e}")
            return np.zeros((image.height, image.width), dtype=np.uint8)
    
    def detect_by_color_variance(self, image: Image.Image) -> np.ndarray:
        """Detect watermarks using local color variance."""
        try:
            img_cv = np.array(image.convert('RGB'))
            height, width = img_cv.shape[:2]
            
            lab = cv2.cvtColor(img_cv, cv2.COLOR_RGB2LAB)
            
            window_size = 15
            variance_maps = []
            
            for channel in range(3):
                kernel = np.ones((window_size, window_size), dtype=np.float32) / (window_size * window_size)
                mean = cv2.filter2D(lab[:, :, channel].astype(np.float32), -1, kernel)
                mean_sq = cv2.filter2D(lab[:, :, channel].astype(np.float32)**2, -1, kernel)
                variance = mean_sq - mean**2
                variance_maps.append(variance)
            
            combined_var = np.sum(variance_maps, axis=0)
            
            if combined_var.max() > 0:
                combined_var = (combined_var / combined_var.max() * 255).astype(np.uint8)
                _, mask = cv2.threshold(combined_var, 30, 255, cv2.THRESH_BINARY)
            else:
                mask = np.zeros((height, width), dtype=np.uint8)
            
            kernel = np.ones((3, 3), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)
            
            return mask
            
        except Exception as e:
            print(f"  ⚠️ Color variance detection failed: {e}")
            return np.zeros((image.height, image.width), dtype=np.uint8)
    
    def combine_masks(self, masks: List[np.ndarray]) -> np.ndarray:
        """Combine multiple detection masks with voting."""
        if not masks:
            return np.zeros((1, 1), dtype=np.uint8)
        
        combined = np.zeros_like(masks[0], dtype=np.float32)
        for mask in masks:
            combined += (mask > 0).astype(np.float32)
        
        combined = (combined / len(masks) * 255).astype(np.uint8)
        _, final_mask = cv2.threshold(combined, 80, 255, cv2.THRESH_BINARY)
        
        return final_mask
    
    def create_fallback_mask(self, image: Image.Image) -> np.ndarray:
        """Fallback: Create a mask in common watermark positions."""
        width, height = image.size
        mask = np.zeros((height, width), dtype=np.uint8)
        
        positions = [
            (0.75, 0.85), (0.75, 0.05), (0.05, 0.85), 
            (0.05, 0.05), (0.45, 0.45)
        ]
        
        for x_ratio, y_ratio in positions:
            x = int(width * x_ratio)
            y = int(height * y_ratio)
            w = int(width * 0.15)
            h = int(height * 0.08)
            
            img_cv = np.array(image.convert('RGB'))
            region = img_cv[y:y+h, x:x+w]
            if region.size > 0 and region.shape[0] > 0 and region.shape[1] > 0:
                contrast = np.std(region)
                if contrast > 20:
                    mask[y:y+h, x:x+w] = 255
                    break
        
        return mask
    
    def detect_watermark(self, image: Image.Image, method: str = "multi") -> np.ndarray:
        """Main detection method."""
        if image.width == 0 or image.height == 0:
            return np.zeros((100, 100), dtype=np.uint8)
        
        masks = []
        
        if method == "multi":
            detectors = [
                ("edge", self.detect_by_edge_detection),
                ("brightness", self.detect_by_brightness),
                ("gradient", self.detect_by_gradient),
                ("logo", self.detect_logo_pattern),
                ("color", self.detect_by_color_variance),
            ]
            
            for name, detector_func in detectors:
                mask = detector_func(image)
                if np.sum(mask) > 0:
                    masks.append(mask)
                    self.detection_stats[name] = True
            
            if not masks:
                fallback_mask = self.create_fallback_mask(image)
                if np.sum(fallback_mask) > 0:
                    masks.append(fallback_mask)
                    self.detection_stats["fallback"] = True
                else:
                    self.detection_stats["none"] = True
                    return np.zeros((image.height, image.width), dtype=np.uint8)
            
            final_mask = self.combine_masks(masks)
            
        elif method == "edge":
            final_mask = self.detect_by_edge_detection(image)
        elif method == "brightness":
            final_mask = self.detect_by_brightness(image)
        elif method == "gradient":
            final_mask = self.detect_by_gradient(image)
        elif method == "logo":
            final_mask = self.detect_logo_pattern(image)
        elif method == "color":
            final_mask = self.detect_by_color_variance(image)
        else:
            final_mask = self.create_fallback_mask(image)
        
        if np.sum(final_mask) > 0:
            kernel = np.ones((3, 3), np.uint8)
            final_mask = cv2.morphologyEx(final_mask, cv2.MORPH_OPEN, kernel)
            final_mask = cv2.morphologyEx(final_mask, cv2.MORPH_CLOSE, kernel)
            final_mask = cv2.dilate(final_mask, np.ones((5, 5), np.uint8), iterations=1)
        
        if self.debug and self.debug_output_dir:
            mask_img = Image.fromarray(final_mask)
            import time
            mask_img.save(self.debug_output_dir / f"mask_{int(time.time())}.png")
        
        return final_mask