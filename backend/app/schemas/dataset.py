
from pydantic import BaseModel, Field


# Data received when creating a dataset
class DatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


# Data returned to the client
class DatasetResponse(BaseModel):
    id: int
    name: str
    description: str | None = None


# Response when retrieving multiple datasets
class DatasetListResponse(BaseModel):
    total: int
    datasets: list[DatasetResponse]
