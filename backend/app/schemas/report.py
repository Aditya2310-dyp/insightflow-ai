
from pydantic import BaseModel, Field
from typing import Literal


class ReportCreateRequest(BaseModel):
    dataset_id: str
    title: str = Field(min_length=3, max_length=100)

    include_overview: bool = True
    include_data_quality: bool = True
    include_visualizations: bool = True
    include_ai_analysis: bool = True
    include_ai_summary: bool = True
    question: str = Field(default="", max_legth=300)


class ReportResponse(BaseModel):
    id: str
    title: str
    dataset_id: str
    dataset_name: str
    created_at: str


class ReportExportRequest(BaseModel):
    format: Literal["pdf", "xlsx"]
