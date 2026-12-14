
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


AnalyticsOperation = Literal[
    "summary",
    "count_rows",
    "count_missing",
    "aggregate",
    "group_by",
    "top_n",
    "correlation"
]

AggregationType = Literal[
    "sum",
    "mean",
    "median",
    "min",
    "max",
    "count",
    "nunique"
]


class AnalyticsRequest(BaseModel):

    operation: AnalyticsOperation

    column: str | None = None
    group_by: str | None = None

    aggregation: AggregationType = "mean"

    limit: int | None = Field(
        default=None,
        ge=1,
        le=100
    )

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

        if self.operation == "aggregate" and self.group_by:
            raise ValueError(
                "aggregate does not accept a grouping column"
            )

        if self.operation == "group_by":

            if not self.column or not self.group_by:
                raise ValueError(
                    "group_by requires both column and group_by"
                )

            if self.column == self.group_by:
                raise ValueError(
                    "Aggregation and grouping columns must be different"
                )

        if self.operation == "correlation":

            if not self.column or not self.group_by:
                raise ValueError(
                    "correlation requires two column names"
                )

            if self.column == self.group_by:
                raise ValueError(
                    "Correlation requires two different columns"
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

    operation: AnalyticsOperation | None = None

    column: str | None = None
    group_by: str | None = None

    aggregation: AggregationType | None = None

    limit: int | None = Field(
        default=None,
        ge=1,
        le=100
    )

    clarification_question: str | None = None

    @model_validator(mode="after")
    def validate_plan(self):

        if self.status == "clarification":

            if not self.clarification_question:
                raise ValueError(
                    "A clarification plan must contain a question"
                )

            return self

        if self.operation is None:
            raise ValueError(
                "A ready plan must contain an operation"
            )

        if self.clarification_question is not None:
            raise ValueError(
                "A ready plan cannot contain a clarification question"
            )

        if self.operation in {
            "aggregate",
            "top_n",
            "count_missing"
        } and not self.column:
            raise ValueError(
                f"{self.operation} requires a column"
            )

        if self.operation == "aggregate":

            if self.group_by is not None:
                raise ValueError(
                    "aggregate cannot contain a grouping column"
                )

            if self.aggregation is None:
                raise ValueError(
                    "aggregate requires an aggregation"
                )

        if self.operation == "group_by":

            if not self.column or not self.group_by:
                raise ValueError(
                    "group_by requires both column and group_by"
                )

            if self.column == self.group_by:
                raise ValueError(
                    "Aggregation and grouping columns must be different"
                )

            if self.aggregation is None:
                raise ValueError(
                    "group_by requires an aggregation"
                )

        if self.operation == "correlation":

            if not self.column or not self.group_by:
                raise ValueError(
                    "correlation requires two column names"
                )

            if self.column == self.group_by:
                raise ValueError(
                    "Correlation requires two different columns"
                )

            if self.aggregation is not None:
                raise ValueError(
                    "Correlation does not use an aggregation"
                )

        if self.operation in {
            "summary",
            "count_rows"
        }:

            if self.column or self.group_by:
                raise ValueError(
                    f"{self.operation} does not require columns"
                )

            if self.aggregation is not None:
                raise ValueError(
                    f"{self.operation} does not require an aggregation"
                )

        if self.operation == "count_missing":

            if self.group_by or self.aggregation is not None:
                raise ValueError(
                    "count_missing only requires a column"
                )

        if self.operation == "top_n":

            if self.group_by or self.aggregation is not None:
                raise ValueError(
                    "top_n only requires a column and optional limit"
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
