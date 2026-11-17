
from bson import ObjectId
from datetime import datetime,timezone
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Path,
    status
)

from app.schemas.analytics import (
    NaturalLanguageAnalyticsRequest,
    NaturalLanguageAnalyticsResponse
)

from app.services.analytics_planner import plan_analytics

from app.schemas.analytics import (
    AnalyticsRequest,
    AnalyticsResponse
)

from app.services.analytics_engine import execute_analytics

from app.schemas.dataset import (
    DatasetCreate,
    DatasetPatch,
    DatasetResponse,
    DatasetListResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse,   
)

from app.schemas.visualization import (
    VisualizationRequest,
    VisualizationResponse
)

from app.services.visualization_engine import (
    generate_visualization
)

from app.core.storage import PROCESSED_DIR,get_dataset_file_path
from app.schemas.cleaning import (
    DatasetCleaningResponse,
    DatasetCleaningRequest
)

from app.database.connection import get_datasets_collection

import json
from pathlib import Path
from app.core.storage import UPLOAD_DIR
from app.services.data_reader import read_dataset
from app.services.data_profiler import profile_dataset
from app.services.data_cleaner import clean_dataset
from app.services.eda_engine import run_eda
from app.schemas.eda import DatasetEDAResponse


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
    
    file_path = get_dataset_file_path(storage_filename)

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
    original_file_path = get_dataset_file_path(storage_filename)

    try:
        # 5. Read dataset
        dataframe = read_dataset(original_file_path)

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


# POST: Clean an uploaded dataset
@router.post(
    "/{dataset_id}/clean",
    response_model=DatasetCleaningResponse,
    status_code=201
)
async def clean_uploaded_dataset(
    dataset_id: str,
    request: DatasetCleaningRequest,
    collection=Depends(get_datasets_collection)
):
    # 1. Validate MongoDB ID
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    # 2. Find original dataset
    original_dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    if original_dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    # 3. Get original file path
    storage_filename = original_dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    filename = Path(storage_filename).name
    original_file_path = UPLOAD_DIR / filename

    # 4. Read original dataset
    try:
        dataframe = read_dataset(original_file_path)

        # 5. Apply cleaning operations
        cleaned_dataframe, report = clean_dataset(
            dataframe,
            request
        )

        # 6. Generate processed file name
        original_name = Path(
            original_dataset["name"]
        ).stem

        file_type = original_dataset.get(
            "file_type",
            Path(original_dataset["name"]).suffix.lstrip(".")
        ).lower()

        if file_type not in {"csv", "xlsx"}:
            raise ValueError("Unsupported original file type")

        processed_filename = (
            f"{uuid4().hex}.{file_type}"
        )

        processed_file_path = (
            PROCESSED_DIR / processed_filename
        )

        # 7. Save cleaned dataset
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

        # 8. Store processed dataset metadata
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
            "cleaning_report": report
        }

        result = await collection.insert_one(
            cleaned_document
        )

        # 9. Return cleaning result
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

    except Exception as error:
        # Avoid leaving an orphaned processed file
        if "processed_file_path" in locals():
            processed_file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail=f"Dataset cleaning failed: {str(error)}"
        )


# GET: Perform exploratory data analysis
@router.get(
    "/{dataset_id}/eda",
    response_model=DatasetEDAResponse
)
async def get_dataset_eda(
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

    # 3. Get stored file location
    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    # 4. Locate original or processed file
    file_path = get_dataset_file_path(storage_filename)

    try:
        # 5. Read dataset
        dataframe = read_dataset(file_path)

        # 6. Run exploratory data analysis
        eda_results = run_eda(dataframe)

        # 7. Return analytical report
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

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"EDA analysis failed: {str(error)}"
        )


# POST: Generate dataset visualization
@router.post(
    "/{dataset_id}/visualizations",
    response_model=VisualizationResponse
)
async def create_dataset_visualization(
    dataset_id: str,
    request: VisualizationRequest,
    collection=Depends(get_datasets_collection)
):
    # 1. Validate MongoDB ID
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    # 2. Retrieve dataset metadata
    dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    # 3. Get stored file location
    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    # 4. Locate original or processed file
    file_path = get_dataset_file_path(storage_filename)

    try:
        # 5. Read dataset
        dataframe = read_dataset(file_path)

        # 6. Generate requested visualization
        chart_result = generate_visualization(
            dataframe,
            request
        )

        # 7. Return chart-ready response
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

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Visualization generation failed: {str(error)}"
        )


# POST: Execute dataset analytics
@router.post(
    "/{dataset_id}/analytics",
    response_model=AnalyticsResponse
)
async def analyze_dataset(
    dataset_id: str,
    request: AnalyticsRequest,
    collection=Depends(get_datasets_collection)
):
    # 1. Validate MongoDB ID
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    # 2. Retrieve dataset metadata
    dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    # 3. Get stored file location
    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    # 4. Locate original or processed file
    file_path = get_dataset_file_path(storage_filename)

    try:
        # 5. Read dataset
        dataframe = read_dataset(file_path)

        # 6. Execute analytics request
        analytics_result = execute_analytics(
            dataframe,
            request
        )

        # 7. Return verified result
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

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Analytics execution failed: {str(error)}"
        )

# POST: Ask a natural-language analytics question
@router.post(
    "/{dataset_id}/ask",
    response_model=NaturalLanguageAnalyticsResponse
)
async def ask_dataset_question(
    dataset_id: str,
    request: NaturalLanguageAnalyticsRequest,
    collection=Depends(get_datasets_collection)
):
    # 1. Validate MongoDB ID
    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    # 2. Retrieve dataset metadata
    dataset = await collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    # 3. Locate the dataset file
    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="This dataset has no uploaded file"
        )

    file_path = get_dataset_file_path(storage_filename)

    try:
        # 4. Read the dataset
        dataframe = read_dataset(file_path)

        # 5. Ask the AI planner to understand the question
        planning_result = await plan_analytics(
            question=request.question,
            dataframe=dataframe
        )

        # 6. Return clarification if the question is ambiguous
        if planning_result["status"] == "clarification":

            return {
                "dataset_id": dataset_id,
                "dataset_name": dataset["name"],
                "status": "clarification",
                "clarification_question": (
                    planning_result["clarification_question"]
                )
            }

        # 7. Get the validated analytics request
        analytics_request = planning_result["request"]

        # 8. Execute the actual calculation using Python
        analytics_result = execute_analytics(
            dataframe,
            analytics_request
        )

        # 9. Return the verified result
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
