
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class VisualizationRequest(BaseModel):

    chart_type: Literal[
        "bar",
        "line",
        "scatter",
        "pie",
        "histogram",
        "heatmap"
    ]

    x_column: str | None = None
    y_column: str | None = None

    aggregation: Literal[
        "sum",
        "mean",
        "median",
        "count"
    ] = "sum"

    bins: int = Field(default=10, ge=2, le=100)

    limit: int = Field(default=20, ge=1, le=500)

    @model_validator(mode="after")
    def validate_chart_columns(self):

        if self.chart_type in {"bar", "line", "scatter"}:
            if not self.x_column or not self.y_column:
                raise ValueError(
                    f"{self.chart_type} charts require "
                    "both x_column and y_column"
                )

        if self.chart_type in {"pie", "histogram"}:
            if not self.x_column:
                raise ValueError(
                    f"{self.chart_type} charts require x_column"
                )

        return self


class VisualizationResponse(BaseModel):

    dataset_id: str
    dataset_name: str

    chart_type: str
    title: str

    x_axis_label: str | None = None
    y_axis_label: str | None = None

    data: list[dict[str, Any]] = Field(
        default_factory=list
    )

    labels: list[str] = Field(
        default_factory=list
    )

    matrix: list[list[float | None]] = Field(
        default_factory=list
    )
