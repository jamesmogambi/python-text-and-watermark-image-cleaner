"""
Configuration settings for the image cleaner
Reads from environment variables (.env file)
"""
import os
from pathlib import Path

# ============================================
# LOAD ENVIRONMENT VARIABLES
# ============================================
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, use system environment

# ============================================
# FIREBASE CONFIGURATION
# ============================================
# REQUIRED - Get from environment
STORAGE_BUCKET = os.getenv("NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET")
PROJECT_ID = os.getenv("NEXT_PUBLIC_FIREBASE_PROJECT_ID")
FIREBASE_CREDENTIALS_PATH = os.getenv("FIREBASE_CREDENTIALS_PATH", "service-account-key.json")

# Validate required values
if not STORAGE_BUCKET:
    raise ValueError("❌ NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET not set in .env")
if not PROJECT_ID:
    raise ValueError("❌ NEXT_PUBLIC_FIREBASE_PROJECT_ID not set in .env")

# ============================================
# OPTIONAL - Firebase Admin SDK (alternative to JSON file)
# ============================================
FIREBASE_ADMIN_PROJECT_ID = os.getenv("FIREBASE_ADMIN_PROJECT_ID")
FIREBASE_ADMIN_CLIENT_EMAIL = os.getenv("FIREBASE_ADMIN_CLIENT_EMAIL")
FIREBASE_ADMIN_PRIVATE_KEY = os.getenv("FIREBASE_ADMIN_PRIVATE_KEY")

# ============================================
# OPTIONAL - Image Processing Settings
# ============================================
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "10"))
DETECTION_METHOD = os.getenv("DETECTION_METHOD", "multi")
DEBUG_MODE = os.getenv("DEBUG_MODE", "False").lower() == "true"
DEBUG_OUTPUT_DIR = Path(os.getenv("DEBUG_OUTPUT_DIR", "debug_masks"))
INPAINT_RADIUS = int(os.getenv("INPAINT_RADIUS", "3"))
INPAINT_METHOD = os.getenv("INPAINT_METHOD", "telea")

# ============================================
# FIRESTORE CONFIGURATION
# ============================================
ESCORT_COLLECTION = os.getenv("ESCORT_COLLECTION", "escorts")
STORAGE_PATH_PREFIX = os.getenv("STORAGE_PATH_PREFIX", "escorts")
OUTPUT_IMAGE_FORMAT = os.getenv("OUTPUT_IMAGE_FORMAT", "PNG")

# ============================================
# LOGGING
# ============================================
print("=" * 40)
print("📦 IMAGE CLEANER CONFIGURATION")
print("=" * 40)
print(f"   Storage bucket: {STORAGE_BUCKET}")
print(f"   Project ID: {PROJECT_ID}")
print(f"   Collection: {ESCORT_COLLECTION}")
print(f"   Batch size: {BATCH_SIZE}")
print(f"   Detection method: {DETECTION_METHOD}")
print(f"   Debug mode: {DEBUG_MODE}")
print("=" * 40)