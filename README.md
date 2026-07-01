# Image Cleaner

Automated watermark detection and removal for escort photos using computer vision techniques. Processes images stored in Firebase Storage, removes detected watermarks via OpenCV inpainting, and uploads cleaned images back to storage.

## Features

- **Multiple detection methods** — edge detection, brightness analysis, gradient analysis, logo pattern matching, and local color variance
- **Mask voting system** — combines detections from multiple methods for higher accuracy
- **Batch processing** — processes escorts asynchronously in configurable batches
- **Debug mode** — exports detection masks for tuning and inspection
- **Firebase integration** — reads from Firestore, uploads cleaned images to Firebase Storage
- **Size-aware skip** — detects images without watermarks by checking for significant size change

## Requirements

- Python 3.9+
- Firebase project with Firestore and Storage enabled
- Service account credentials

## Installation

```bash
git clone <repository-url>
cd image_cleaner

bash setup.sh
```

Or manually:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Copy the environment template and fill in your values:

```bash
cp .env.example .env
```

Required `.env` variables:

| Variable | Description |
|---|---|
| `NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET` | Firebase Storage bucket name |
| `NEXT_PUBLIC_FIREBASE_PROJECT_ID` | Firebase project ID |
| `FIREBASE_CREDENTIALS_PATH` | Path to service account JSON (default: `service-account-key.json`) |

Optional `.env` variables:

| Variable | Default | Description |
|---|---|---|
| `ESCORT_COLLECTION` | `escorts` | Firestore collection name |
| `STORAGE_PATH_PREFIX` | `escorts` | Storage folder prefix |
| `BATCH_SIZE` | `10` | Number of escorts processed per batch |
| `DETECTION_METHOD` | `multi` | `multi`, `edge`, `brightness`, `gradient`, `logo`, `color` |
| `INPAINT_RADIUS` | `3` | Inpainting neighborhood radius |
| `INPAINT_METHOD` | `telea` | `telea` or `ns` |
| `DEBUG_MODE` | `False` | Export detection masks |
| `DEBUG_OUTPUT_DIR` | `debug_masks` | Directory for mask exports |
| `OUTPUT_IMAGE_FORMAT` | `PNG` | Output format (`PNG` or `JPEG`) |

## Usage

Test a single image:
```bash
python test_one.py
```

Test with 5 escorts:
```bash
python test_five.py
```

Process all escorts:
```bash
python main.py
```

Run setup checks:
```bash
python check_permissions.py
```

## File Structure

| File | Purpose |
|---|---|
| `main.py` | Async entry point, batch orchestration |
| `image_cleaner.py` | OpenCV inpainting logic |
| `watermark_detector.py` | Multi-method watermark detection with DBSCAN clustering and voting |
| `firebase_utils.py` | Firebase Admin SDK init, Firestore CRUD, Storage uploads |
| `config.py` | Environment variable loading and validation |
| `setup.sh` | Environment setup script |

## Detection Methods

- **Edge Detection** — Canny edges + DBSCAN clustering to identify clustered watermark artifacts
- **Brightness Analysis** — Thresholds extreme bright/dark regions common in translucent overlays
- **Gradient Detection** — Sobel gradients to catch semi-transparent watermarks that create local discontinuities
- **Logo Pattern** — SIFT keypoints to identify repeated logo-like structures
- **Color Variance** — Local LAB color variance to spot unnatural overlays

## License

Proprietary
