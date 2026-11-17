
from typing import Any

from pydantic import BaseModel, Field


class NumericColumnEDA(BaseModel):
    count: int
    mean: float | None
    median: float | None
    standard_deviation: float | None
    minimum: float | None
    maximum: float | None
    q1: float | None
    q3: float | None
    skewness: float | None


class CategoricalColumnEDA(BaseModel):
    count: int
    unique_count: int
    most_frequent: Any = None
    most_frequent_count: int = 0

    top_values: list[dict[str, Any]] = Field(
        default_factory=list
    )


class HistogramData(BaseModel):
    bin_edges: list[float]
    counts: list[int]


class OutlierInfo(BaseModel):
    lower_bound: float | None
    upper_bound: float | None
    outlier_count: int
    outlier_percentage: float


class DatasetEDAResponse(BaseModel):
    id: str
    name: str

    total_rows: int
    total_columns: int

    numeric_columns: list[str]
    categorical_columns: list[str]

    numerical_summary: dict[str, NumericColumnEDA]
    categorical_summary: dict[str, CategoricalColumnEDA]

    correlation_matrix: dict[str, dict[str, float | None]]

    distributions: dict[str, HistogramData]

    outlier_summary: dict[str, OutlierInfo]
