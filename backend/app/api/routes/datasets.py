
from fastapi import APIRouter, HTTPException, Query, Path

from app.schemas.dataset import (
    DatasetCreate,
    DatasetResponse,
    DatasetListResponse
)


router = APIRouter(
    prefix="/datasets",
    tags=["Datasets"]
)


# Temporary in-memory storage
datasets = [
    {
        "id": 1,
        "name": "sales_data.csv",
        "description": "Annual sales dataset"
    },
    {
        "id": 2,
        "name": "customers.xlsx",
        "description": "Customer information"
    }
]


# GET: Retrieve all datasets
@router.get("", response_model=DatasetListResponse)
def get_datasets(
    limit: int = Query(default=10, ge=1, le=100)
):
    return {
        "total": len(datasets),
        "datasets": datasets[:limit]
    }


# GET: Retrieve one dataset
@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(
    dataset_id: int = Path(ge=1)
):
    for dataset in datasets:
        if dataset["id"] == dataset_id:
            return dataset

    raise HTTPException(
        status_code=404,
        detail="Dataset not found"
    )


# POST: Create a dataset
@router.post(
    "",
    response_model=DatasetResponse,
    status_code=201
)
def create_dataset(dataset: DatasetCreate):

    new_dataset = {
        "id": max(
            (item["id"] for item in datasets),
            default=0
        ) + 1,
        "name": dataset.name,
        "description": dataset.description
    }

    datasets.append(new_dataset)

    return new_dataset
