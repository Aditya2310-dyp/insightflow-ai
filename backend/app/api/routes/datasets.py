
from bson import ObjectId

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Path,
    status
)

from app.schemas.dataset import (
    DatasetCreate,
    DatasetPatch,
    DatasetResponse,
    DatasetListResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse
)

from app.database.connection import get_datasets_collection

import json
from pathlib import Path
from app.core.storage import UPLOAD_DIR
from app.services.data_reader import read_dataset
from app.services.data_profiler import profile_dataset


router = APIRouter(
    prefix="/datasets",
    tags=["Datasets"]
)


# Convert MongoDB document into API response
def serialize_dataset(dataset):
    return {
        "id": str(dataset["_id"]),
        "name": dataset["name"],
        "description": dataset.get("description")
    }


# GET: Retrieve all datasets
@router.get("", response_model=DatasetListResponse)
async def get_datasets(
    limit: int = Query(default=10, ge=1, le=100),
    collection=Depends(get_datasets_collection)
):
    total = await collection.count_documents({})

    cursor = collection.find().limit(limit)

    datasets = await cursor.to_list(length=limit)

    return {
        "total": total,
        "datasets": [
            serialize_dataset(dataset)
            for dataset in datasets
        ]
    }

@router.get(
        "/{dataset_id}/preview",
        response_model=DatasetPreviewResponse
    )
async def preview_dataset(
    dataset_id: str,
    limit: int = Query(default=10, ge=1, le=100),
    collection=Depends(get_datasets_collection)
):
   # 1. Validate MongoDB ID
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    # 2. Find dataset metadata in MongoDB
    dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    # 3. Get stored filename
    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    # 4. Construct the file path safely
    filename = Path(storage_filename).name
    file_path = UPLOAD_DIR / filename

    try:
        # 5. Read uploaded file using Pandas
        dataframe = read_dataset(file_path)

        # 6. Extract requested preview rows
        preview_dataframe = dataframe.head(limit)

        # 7. Convert Pandas data into JSON-compatible records
        preview_data = json.loads(
            preview_dataframe.to_json(
                orient="records",
                date_format="iso"
            )
        )

        # 8. Return dataset preview
        return {
            "id": dataset_id,
            "name": dataset["name"],
            "columns": dataframe.columns.astype(str).tolist(),
            "total_rows": len(dataframe),
            "preview_rows": len(preview_data),
            "data": preview_data
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Uploaded file not found in storage"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )


# GET: Generate dataset profile
@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse
)
async def get_dataset_profile(
    dataset_id: str,
    collection=Depends(get_datasets_collection)
):
    # 1. Validate MongoDB ID
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    # 2. Find dataset metadata
    dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    # 3. Get uploaded file location
    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    # 4. Construct safe file path
    filename = Path(storage_filename).name
    file_path = UPLOAD_DIR / filename

    try:
        # 5. Read dataset
        dataframe = read_dataset(file_path)

        # 6. Generate data profile
        profile = profile_dataset(dataframe)

        # 7. Return structured profile
        return {
            "id": dataset_id,
            "name": dataset["name"],
            **profile
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Uploaded file not found in storage"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

 
# GET: Retrieve one dataset
@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(
    dataset_id: str = Path(min_length=24, max_length=24),
    collection=Depends(get_datasets_collection)
):
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    return serialize_dataset(dataset)


# POST: Create a dataset
@router.post(
    "",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_dataset(
    dataset: DatasetCreate,
    collection=Depends(get_datasets_collection)
):
    new_dataset = {
        "name": dataset.name,
        "description": dataset.description
    }

    result = await collection.insert_one(new_dataset)

    created_dataset = await collection.find_one(
        {"_id": result.inserted_id}
    )

    return serialize_dataset(created_dataset)


# PUT: Update complete dataset
@router.put("/{dataset_id}", response_model=DatasetResponse)
async def update_dataset(
    dataset_id: str,
    dataset: DatasetCreate,
    collection=Depends(get_datasets_collection)
):
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    result = await collection.update_one(
        {"_id": ObjectId(dataset_id)},
        {
            "$set": {
                "name": dataset.name,
                "description": dataset.description
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    updated_dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    return serialize_dataset(updated_dataset)


# PATCH: Update selected fields
@router.patch("/{dataset_id}", response_model=DatasetResponse)
async def patch_dataset(
    dataset_id: str,
    dataset: DatasetPatch,
    collection=Depends(get_datasets_collection)
):
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    update_data = dataset.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    result = await collection.update_one(
        {"_id": ObjectId(dataset_id)},
        {"$set": update_data}
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    updated_dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    return serialize_dataset(updated_dataset)


# DELETE: Delete a dataset
@router.delete("/{dataset_id}")
async def delete_dataset(
    dataset_id: str,
    collection=Depends(get_datasets_collection)
):
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    result = await collection.delete_one(
        {"_id": ObjectId(dataset_id)}
    )

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    return {
        "message": "Dataset deleted successfully",
        "id": dataset_id
    }
