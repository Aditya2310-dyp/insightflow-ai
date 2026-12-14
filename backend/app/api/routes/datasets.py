
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from bson import ObjectId

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)

from app.core.security import get_current_user
from app.core.storage import (
    PROCESSED_DIR,
    UPLOAD_DIR,
    get_dataset_file_path
)

from app.database.connection import get_datasets_collection

from app.schemas.analytics import (
    AnalyticsRequest,
    AnalyticsResponse,
    NaturalLanguageAnalyticsRequest,
    NaturalLanguageAnalyticsResponse
)

from app.schemas.cleaning import (
    DatasetCleaningResponse,
    DatasetCleaningRequest
)

from app.schemas.dataset import (
    DatasetCreate,
    DatasetPatch,
    DatasetResponse,
    DatasetListResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse
)

from app.schemas.eda import DatasetEDAResponse

from app.schemas.visualization import (
    VisualizationRequest,
    VisualizationResponse
)

from app.services.analytics_engine import execute_analytics
from app.services.analytics_planner import plan_analytics
from app.services.data_reader import read_dataset
from app.services.data_profiler import profile_dataset
from app.services.data_cleaner import clean_dataset
from app.services.eda_engine import run_eda
from app.services.visualization_engine import generate_visualization


router = APIRouter(
    prefix="/datasets",
    tags=["Datasets"]
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def serialize_dataset(dataset):
    return {
        "id": str(dataset["_id"]),
        "name": dataset["name"],
        "description": dataset.get("description")
    }


def get_user_filter(current_user):
    """
    Return the ownership filter for the authenticated user.
    """

    return {
        "user_id": str(current_user["_id"])
    }


def get_dataset_filter(dataset_id, current_user):
    """
    Return a filter matching both dataset ID and owner.
    """

    return {
        "_id": ObjectId(dataset_id),
        "user_id": str(current_user["_id"])
    }


def validate_dataset_id(dataset_id):
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )


# --------------------------------------------------
# GET: RETRIEVE ALL DATASETS
# --------------------------------------------------

@router.get("", response_model=DatasetListResponse)
async def get_datasets(
    limit: int = Query(default=10, ge=1, le=100),
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    user_filter = get_user_filter(current_user)

    total = await collection.count_documents(user_filter)

    cursor = (
        collection
        .find(user_filter)
        .sort("uploaded_at", -1)
        .limit(limit)
    )

    datasets = await cursor.to_list(length=limit)

    return {
        "total": total,
        "datasets": [
            serialize_dataset(dataset)
            for dataset in datasets
        ]
    }


# --------------------------------------------------
# GET: DATASET PREVIEW
# --------------------------------------------------

@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreviewResponse
)
async def preview_dataset(
    dataset_id: str,
    limit: int = Query(default=10, ge=1, le=100),
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    dataset = await collection.find_one(
        get_dataset_filter(dataset_id, current_user)
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    file_path = get_dataset_file_path(storage_filename)

    try:
        dataframe = read_dataset(file_path)

        preview_dataframe = dataframe.head(limit)

        preview_data = json.loads(
            preview_dataframe.to_json(
                orient="records",
                date_format="iso"
            )
        )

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


# --------------------------------------------------
# GET: DATASET PROFILE
# --------------------------------------------------

@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse
)
async def get_dataset_profile(
    dataset_id: str,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    dataset = await collection.find_one(
        get_dataset_filter(dataset_id, current_user)
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    original_file_path = get_dataset_file_path(storage_filename)

    try:
        dataframe = read_dataset(original_file_path)

        profile = profile_dataset(dataframe)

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


# --------------------------------------------------
# POST: CLEAN DATASET
# --------------------------------------------------

@router.post(
    "/{dataset_id}/clean",
    response_model=DatasetCleaningResponse,
    status_code=status.HTTP_201_CREATED
)
async def clean_uploaded_dataset(
    dataset_id: str,
    request: DatasetCleaningRequest,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    original_dataset = await collection.find_one(
        get_dataset_filter(dataset_id, current_user)
    )

    if original_dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    storage_filename = original_dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    filename = Path(storage_filename).name
    original_file_path = UPLOAD_DIR / filename

    processed_file_path = None

    try:
        dataframe = read_dataset(original_file_path)

        cleaned_dataframe, report = clean_dataset(
            dataframe,
            request
        )

        original_name = Path(
            original_dataset["name"]
        ).stem

        file_type = original_dataset.get(
            "file_type",
            Path(original_dataset["name"]).suffix.lstrip(".")
        ).lower()

        if file_type not in {"csv", "xlsx"}:
            raise ValueError("Unsupported original file type")

        processed_filename = f"{uuid4().hex}.{file_type}"

        processed_file_path = (
            PROCESSED_DIR / processed_filename
        )

        if file_type == "csv":
            cleaned_dataframe.to_csv(
                processed_file_path,
                index=False
            )
        else:
            cleaned_dataframe.to_excel(
                processed_file_path,
                index=False,
                engine="openpyxl"
            )

        cleaned_document = {
            "name": f"{original_name}_cleaned.{file_type}",
            "description": "Cleaned version of an uploaded dataset",
            "file_type": file_type,
            "file_size": processed_file_path.stat().st_size,
            "storage_filename": processed_filename,
            "storage_path": processed_filename,
            "status": "cleaned",
            "uploaded_at": datetime.now(timezone.utc),
            "original_dataset_id": dataset_id,
            "cleaning_report": report,

            # Inherit the original dataset owner
            "user_id": str(current_user["_id"])
        }

        result = await collection.insert_one(
            cleaned_document
        )

        return {
            "id": str(result.inserted_id),
            "original_dataset_id": dataset_id,
            "name": cleaned_document["name"],
            "file_type": file_type,
            "status": "cleaned",
            "report": report
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Original uploaded file not found"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        if processed_file_path is not None:
            processed_file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Dataset cleaning failed"
        )


# --------------------------------------------------
# GET: EXPLORATORY DATA ANALYSIS
# --------------------------------------------------

@router.get(
    "/{dataset_id}/eda",
    response_model=DatasetEDAResponse
)
async def get_dataset_eda(
    dataset_id: str,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    dataset = await collection.find_one(
        get_dataset_filter(dataset_id, current_user)
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    file_path = get_dataset_file_path(storage_filename)

    try:
        dataframe = read_dataset(file_path)

        eda_results = run_eda(dataframe)

        return {
            "id": dataset_id,
            "name": dataset["name"],
            **eda_results
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found in storage"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="EDA analysis failed"
        )


# --------------------------------------------------
# POST: GENERATE VISUALIZATION
# --------------------------------------------------

@router.post(
    "/{dataset_id}/visualizations",
    response_model=VisualizationResponse
)
async def create_dataset_visualization(
    dataset_id: str,
    request: VisualizationRequest,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    dataset = await collection.find_one(
        get_dataset_filter(dataset_id, current_user)
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    file_path = get_dataset_file_path(storage_filename)

    try:
        dataframe = read_dataset(file_path)

        chart_result = generate_visualization(
            dataframe,
            request
        )

        return {
            "dataset_id": dataset_id,
            "dataset_name": dataset["name"],
            "chart_type": request.chart_type,
            **chart_result
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found in storage"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Visualization generation failed"
        )


# --------------------------------------------------
# POST: EXECUTE DATASET ANALYTICS
# --------------------------------------------------

@router.post(
    "/{dataset_id}/analytics",
    response_model=AnalyticsResponse
)
async def analyze_dataset(
    dataset_id: str,
    request: AnalyticsRequest,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    dataset = await collection.find_one(
        get_dataset_filter(dataset_id, current_user)
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    file_path = get_dataset_file_path(storage_filename)

    try:
        dataframe = read_dataset(file_path)

        analytics_result = execute_analytics(
            dataframe,
            request
        )

        return {
            "dataset_id": dataset_id,
            "dataset_name": dataset["name"],
            "operation": request.operation,
            **analytics_result
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found in storage"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Analytics execution failed"
        )


# --------------------------------------------------
# POST: NATURAL LANGUAGE ANALYTICS
# --------------------------------------------------

@router.post(
    "/{dataset_id}/ask",
    response_model=NaturalLanguageAnalyticsResponse
)
async def ask_dataset_question(
    dataset_id: str,
    request: NaturalLanguageAnalyticsRequest,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    dataset = await collection.find_one(
        get_dataset_filter(dataset_id, current_user)
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    file_path = get_dataset_file_path(storage_filename)

    try:
        dataframe = read_dataset(file_path)

        planning_result = await plan_analytics(
            question=request.question,
            dataframe=dataframe
        )

        if planning_result["status"] == "clarification":
            return {
                "dataset_id": dataset_id,
                "dataset_name": dataset["name"],
                "status": "clarification",
                "clarification_question": (
                    planning_result["clarification_question"]
                )
            }

        analytics_request = planning_result["request"]

        analytics_result = execute_analytics(
            dataframe,
            analytics_request
        )

        return {
            "dataset_id": dataset_id,
            "dataset_name": dataset["name"],
            "status": "ready",
            "operation": analytics_request.operation,
            "result": analytics_result["result"],
            "explanation": analytics_result["explanation"]
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found in storage"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="The AI analytics service failed. Please try again."
        )


# --------------------------------------------------
# GET: RETRIEVE ONE DATASET
# --------------------------------------------------

@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse
)
async def get_dataset(
    dataset_id: str,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    dataset = await collection.find_one(
        get_dataset_filter(dataset_id, current_user)
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    return serialize_dataset(dataset)


# --------------------------------------------------
# POST: CREATE DATASET
# --------------------------------------------------

@router.post(
    "",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_dataset(
    dataset: DatasetCreate,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    new_dataset = {
        "name": dataset.name,
        "description": dataset.description,
        "user_id": str(current_user["_id"]),
        "uploaded_at": datetime.now(timezone.utc)
    }

    result = await collection.insert_one(new_dataset)

    created_dataset = await collection.find_one(
        {
            "_id": result.inserted_id,
            "user_id": str(current_user["_id"])
        }
    )

    return serialize_dataset(created_dataset)


# --------------------------------------------------
# PUT: UPDATE COMPLETE DATASET
# --------------------------------------------------

@router.put(
    "/{dataset_id}",
    response_model=DatasetResponse
)
async def update_dataset(
    dataset_id: str,
    dataset: DatasetCreate,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    dataset_filter = get_dataset_filter(
        dataset_id,
        current_user
    )

    result = await collection.update_one(
        dataset_filter,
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

    updated_dataset = await collection.find_one(dataset_filter)

    return serialize_dataset(updated_dataset)


# --------------------------------------------------
# PATCH: UPDATE SELECTED DATASET FIELDS
# --------------------------------------------------

@router.patch(
    "/{dataset_id}",
    response_model=DatasetResponse
)
async def patch_dataset(
    dataset_id: str,
    dataset: DatasetPatch,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    update_data = dataset.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    dataset_filter = get_dataset_filter(
        dataset_id,
        current_user
    )

    result = await collection.update_one(
        dataset_filter,
        {"$set": update_data}
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    updated_dataset = await collection.find_one(dataset_filter)

    return serialize_dataset(updated_dataset)


# --------------------------------------------------
# DELETE: DELETE DATASET
# --------------------------------------------------

@router.delete("/{dataset_id}")
async def delete_dataset(
    dataset_id: str,
    collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    validate_dataset_id(dataset_id)

    result = await collection.delete_one(
        get_dataset_filter(dataset_id, current_user)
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
