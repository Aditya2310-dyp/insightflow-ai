
from typing import Any, Literal

from pydantic import BaseModel,ConfigDict, Field, model_validator


class AnalyticsRequest(BaseModel):

    operation: Literal[
        "summary",
        "count_rows",
        "count_missing",
        "aggregate",
        "group_by",
        "top_n",
        "correlation"
    ]

    column: str | None = None
    group_by: str | None = None

    aggregation: Literal[
        "sum",
        "mean",
        "median",
        "min",
        "max",
        "count",
        "nunique"
    ] = "mean"

    limit: int = Field(default=5, ge=1, le=100)

    @model_validator(mode="after")
    def validate_operation(self):

        if self.operation in {
            "aggregate",
            "top_n",
            "count_missing"
        } and not self.column:
            raise ValueError(
                f"{self.operation} requires a column"
            )

        if self.operation == "group_by":
            if not self.column or not self.group_by:
                raise ValueError(
                    "group_by requires both column and group_by"
                )

        if self.operation == "correlation":
            if not self.column or not self.group_by:
                raise ValueError(
                    "correlation requires two column names"
                )

        return self


class AnalyticsResponse(BaseModel):

    dataset_id: str
    dataset_name: str

    operation: str
    result: Any

    explanation: str


class AnalyticsPlanResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: Literal["ready", "clarification"]

    operation: Literal[
        "summary",
        "count_rows",
        "count_missing",
        "aggregate",
        "group_by",
        "top_n",
        "correlation"
    ] | None = None

    column: str | None = None
    group_by: str | None = None

    aggregation: Literal[
        "sum",
        "mean",
        "median",
        "min",
        "max",
        "count",
        "nunique"
    ] | None = None

    limit: int = Field(default=5, ge=1, le=100)

    clarification_question: str | None = None

    @model_validator(mode="after")
    def validate_plan(self):

        if self.status == "ready":

            if self.operation is None:
                raise ValueError(
                    "A ready plan must contain an operation"
                )

            if self.clarification_question is not None:
                raise ValueError(
                    "A ready plan cannot contain a clarification question"
                )

        elif self.status == "clarification":

            if not self.clarification_question:
                raise ValueError(
                    "A clarification plan must contain a question"
                )

        return self


class NaturalLanguageAnalyticsRequest(BaseModel):

    question: str = Field(
        min_length=3,
        max_length=1000
    )


class NaturalLanguageAnalyticsResponse(BaseModel):

    dataset_id: str
    dataset_name: str

    status: Literal["ready", "clarification"]

    operation: str | None = None

    result: Any = None

    explanation: str | None = None

    clarification_question: str | None = None