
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



def get_dataset_file_path(filename: str) -> Path:
    """
    Locate a dataset in either uploads or processed storage.
    """

    safe_filename = Path(filename).name

    uploaded_path = UPLOAD_DIR / safe_filename
    processed_path = PROCESSED_DIR / safe_filename

    if uploaded_path.is_file():
        return uploaded_path

    if processed_path.is_file():
        return processed_path

    # Return the expected upload path so callers
    # can handle the missing-file case.
    return uploaded_path
