
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import aiofiles

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status
)

from app.core.storage import UPLOAD_DIR
from app.core.security import get_current_user
from app.database.connection import get_datasets_collection
from app.schemas.dataset import DatasetUploadResponse


router = APIRouter(
    prefix="/datasets",
    tags=["Dataset Uploads"]
)


MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

ALLOWED_EXTENSIONS = {".csv", ".xlsx"}

CHUNK_SIZE = 1024 * 1024  # 1 MB


@router.post(
    "/upload",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_dataset(
    file: UploadFile = File(...),
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):
    # 1. Validate filename
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    # 2. Validate file extension
    original_filename = Path(file.filename).name
    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported"
        )

    # 3. Generate unique storage filename
    storage_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / storage_filename

    total_size = 0

    try:
        # 4. Save file in chunks
        async with aiofiles.open(file_path, "wb") as destination:

            while True:
                chunk = await file.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                # 5. Enforce maximum file size
                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size exceeds the 20 MB limit"
                    )

                await destination.write(chunk)

        # 6. Store file metadata with its owner
        uploaded_at = datetime.now(timezone.utc)

        dataset_document = {
            "name": original_filename,
            "description": None,
            "file_type": extension.lstrip("."),
            "file_size": total_size,
            "storage_filename": storage_filename,
            "storage_path": storage_filename,
            "status": "uploaded",
            "uploaded_at": uploaded_at,

            # Associate dataset with authenticated user
            "user_id": str(current_user["_id"])
        }

        result = await collection.insert_one(dataset_document)

        # 7. Return upload information
        return {
            "id": str(result.inserted_id),
            "name": original_filename,
            "file_type": extension.lstrip("."),
            "file_size": total_size,
            "status": "uploaded",
            "uploaded_at": uploaded_at
        }

    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise

    except Exception:
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="File upload failed"
        )

    finally:
        await file.close()
