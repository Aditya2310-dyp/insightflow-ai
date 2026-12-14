
from typing import Any

from pydantic import BaseModel, Field


class SavedVisualizationCreate(BaseModel):
    dataset_id: str
    title: str
    chart_type: str
    x_axis_label: str | None = None
    y_axis_label: str | None = None
    data: list[dict[str, Any]] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)
    matrix: list[list[float | None]] = Field(default_factory=list)


class SavedVisualizationResponse(BaseModel):
    id: str
    dataset_id: str
    dataset_name: str
    title: str
    chart_type: str
    x_axis_label: str | None = None
    y_axis_label: str | None = None
    data: list[dict[str, Any]] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)
    matrix: list[list[float | None]] = Field(default_factory=list)
    created_at: str
