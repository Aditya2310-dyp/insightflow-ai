
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any 
from .cleaning import CleaningReport

# Data received when creating a dataset
class DatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


# Data returned to the client
class DatasetResponse(BaseModel):
    id: str
    name: str
    description: str | None = None


# Response when retrieving multiple datasets
class DatasetListResponse(BaseModel):
    total: int
    datasets: list[DatasetResponse]

class DatasetPatch(BaseModel):
    name : str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )
    description: str | None = None

class DatasetUploadResponse(BaseModel):
    id: str
    name: str
    file_type: str
    file_size: int
    status: str
    uploaded_at: datetime

class DatasetPreviewResponse(BaseModel):
    id: str
    name: str
    columns: list[str]
    total_rows: int
    preview_rows: int
    data: list[dict[str, Any]]


from typing import Any


class NumericStatistics(BaseModel):
    mean: float | None = None
    median: float | None = None
    std: float | None = None
    min: float | None = None
    max: float | None = None
    q1: float | None = None
    q3: float | None = None


class TopValue(BaseModel):
    value: Any
    count: int


class ColumnProfile(BaseModel):
    name: str
    data_type: str
    missing_count: int
    missing_percentage: float
    unique_count: int
    numeric_statistics: NumericStatistics | None = None
    top_values: list[TopValue] = []


class DatasetProfileResponse(BaseModel):
    id: str
    name: str
    total_rows: int
    total_columns: int
    total_cells: int
    memory_usage_bytes: int
    missing_cells: int
    missing_percentage: float
    duplicate_rows: int
    quality_score: float
    column_profiles: list[ColumnProfile]

class DatasetCleaningResponse(BaseModel):
    id: str
    original_dataset_id: str
    name: str
    file_type: str
    status: str
    report: CleaningReport

