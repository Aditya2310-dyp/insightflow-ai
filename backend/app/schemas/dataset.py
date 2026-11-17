
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any 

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
