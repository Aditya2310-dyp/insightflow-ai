
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.database.connection import (
    get_datasets_collection,
    get_visualizations_collection,
)
from app.schemas.saved_visualization import SavedVisualizationCreate


router = APIRouter(
    prefix="/visualizations",
    tags=["Visualizations"],
)


def get_user_filter(current_user):
    return {
        "user_id": str(current_user["_id"])
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def save_visualization(
    request: SavedVisualizationCreate,
    collection=Depends(get_visualizations_collection),
    datasets=Depends(get_datasets_collection),
    current_user=Depends(get_current_user),
):
    if not ObjectId.is_valid(request.dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID",
        )

    dataset = await datasets.find_one({
        "_id": ObjectId(request.dataset_id),
        "user_id": str(current_user["_id"]),
    })

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found",
        )

    document = {
        **request.model_dump(),
        "dataset_name": dataset["name"],
        "user_id": str(current_user["_id"]),
        "created_at": datetime.now(timezone.utc),
    }

    result = await collection.insert_one(document)

    return {
        "message": "Visualization saved successfully",
        "id": str(result.inserted_id),
    }


@router.get("")
async def get_saved_visualizations(
    collection=Depends(get_visualizations_collection),
    current_user=Depends(get_current_user),
):
    cursor = (
        collection
        .find(get_user_filter(current_user))
        .sort("created_at", -1)
    )

    visualizations = await cursor.to_list(length=500)

    return {
        "total": len(visualizations),
        "visualizations": [
            {
                **{
                    key: value
                    for key, value in item.items()
                    if key not in {"_id", "user_id"}
                },
                "id": str(item["_id"]),
                "created_at": item["created_at"].isoformat(),
            }
            for item in visualizations
        ],
    }


@router.delete("/{visualization_id}")
async def delete_saved_visualization(
    visualization_id: str,
    collection=Depends(get_visualizations_collection),
    current_user=Depends(get_current_user),
):
    if not ObjectId.is_valid(visualization_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid visualization ID",
        )

    result = await collection.delete_one({
        "_id": ObjectId(visualization_id),
        "user_id": str(current_user["_id"]),
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Visualization not found",
        )

    return {
        "message": "Visualization deleted successfully",
        "id": visualization_id,
    }
