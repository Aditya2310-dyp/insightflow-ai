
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
    DatasetListResponse
)

from app.database.connection import get_datasets_collection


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
