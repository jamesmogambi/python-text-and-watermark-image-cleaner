"""
Firebase initialization and utility functions
"""
import io
import os
from pathlib import Path
from typing import Optional
from PIL import Image
import firebase_admin
from firebase_admin import credentials, firestore, storage
from google.cloud.firestore import Client
from google.cloud.storage import Bucket

import config

# Global variables for Firebase services
_db: Optional[Client] = None
_bucket: Optional[Bucket] = None
_initialized = False

def init_firebase() -> tuple[Client, Bucket]:
    """
    Initialize Firebase Admin SDK and return Firestore client and Storage bucket.
    """
    global _db, _bucket, _initialized
    
    if _initialized and _db is not None and _bucket is not None:
        return _db, _bucket
    
    print(f"\n📦 Initializing Firebase with bucket: {config.STORAGE_BUCKET}")
    
    try:
        # Option 1: Use service account JSON file
        if config.FIREBASE_CREDENTIALS_PATH and Path(config.FIREBASE_CREDENTIALS_PATH).exists():
            cred = credentials.Certificate(config.FIREBASE_CREDENTIALS_PATH)
            print(f"   Using credentials file: {config.FIREBASE_CREDENTIALS_PATH}")
        
        # Option 2: Use environment variables for admin credentials
        elif config.FIREBASE_ADMIN_PRIVATE_KEY and config.FIREBASE_ADMIN_CLIENT_EMAIL:
            cred_dict = {
                "type": "service_account",
                "project_id": config.PROJECT_ID,
                "private_key_id": os.getenv("FIREBASE_ADMIN_PRIVATE_KEY_ID", ""),
                "private_key": config.FIREBASE_ADMIN_PRIVATE_KEY.replace("\\n", "\n"),
                "client_email": config.FIREBASE_ADMIN_CLIENT_EMAIL,
                "client_id": os.getenv("FIREBASE_ADMIN_CLIENT_ID", ""),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_x509_cert_url": f"https://www.googleapis.com/robot/v1/metadata/x509/{config.FIREBASE_ADMIN_CLIENT_EMAIL}"
            }
            cred = credentials.Certificate(cred_dict)
            print("   Using environment variables for credentials")
        
        else:
            raise FileNotFoundError(
                f"\n❌ No Firebase credentials found!\n"
                "Please either:\n"
                "  1. Place service-account-key.json in the project folder\n"
                "  2. Or set FIREBASE_ADMIN_PRIVATE_KEY and FIREBASE_ADMIN_CLIENT_EMAIL in .env"
            )
        
        # Initialize Firebase
        firebase_admin.initialize_app(cred, {
            'storageBucket': config.STORAGE_BUCKET
        })
        
        _db = firestore.client()
        _bucket = storage.bucket()
        _initialized = True
        
        print(f"✅ Firebase initialized successfully")
        print(f"   📁 Storage bucket: {config.STORAGE_BUCKET}")
        print(f"   📊 Firestore collection: {config.ESCORT_COLLECTION}")
        
        return _db, _bucket
        
    except Exception as e:
        raise RuntimeError(f"❌ Failed to initialize Firebase: {e}")

def get_db() -> Client:
    """Get Firestore client"""
    if _db is None:
        init_firebase()
    return _db

def get_bucket() -> Bucket:
    """Get Storage bucket"""
    if _bucket is None:
        init_firebase()
    return _bucket

def upload_image_to_storage(image: Image.Image, destination_path: str) -> Optional[str]:
    """
    Upload a PIL Image to Firebase Storage.
    
    Args:
        image: PIL Image to upload
        destination_path: Path in Firebase Storage
    
    Returns:
        Public URL of the uploaded image, or None if upload failed
    """
    try:
        bucket = get_bucket()
        
        # Convert PIL image to bytes
        img_bytes = io.BytesIO()
        image.save(img_bytes, format=config.OUTPUT_IMAGE_FORMAT)
        img_bytes.seek(0)
        
        # Upload to Firebase Storage
        blob = bucket.blob(destination_path)
        blob.upload_from_file(
            img_bytes, 
            content_type=f'image/{config.OUTPUT_IMAGE_FORMAT.lower()}'
        )
        blob.make_public()
        
        return blob.public_url
        
    except Exception as e:
        print(f"  ❌ Error uploading image: {e}")
        return None

def get_escort_document(escort_id: str):
    """Get an escort document from Firestore"""
    db = get_db()
    return db.collection(config.ESCORT_COLLECTION).document(escort_id)

def update_escort_images(escort_id: str, images: list):
    """Update the images array for an escort"""
    db = get_db()
    doc_ref = db.collection(config.ESCORT_COLLECTION).document(escort_id)
    doc_ref.update({
        'images': images,
        'updatedAt': firestore.SERVER_TIMESTAMP
    })