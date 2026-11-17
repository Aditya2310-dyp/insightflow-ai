
from pathlib import Path


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[3]


# Main storage directory
STORAGE_DIR = BASE_DIR / "storage"


# Uploaded files directory
UPLOAD_DIR = STORAGE_DIR / "uploads"


# Processed files directory
PROCESSED_DIR = STORAGE_DIR / "processed"


# Exported files directory
EXPORT_DIR = STORAGE_DIR / "exports"


# Ensure storage directories exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
