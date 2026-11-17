
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class MissingValueRule(BaseModel):
    column: str

    strategy: Literal[
        "drop",
        "mean",
        "median",
        "mode",
        "constant"
    ]

    value: Any = None

    @model_validator(mode="after")
    def validate_constant_value(self):
        if self.strategy == "constant" and self.value is None:
            raise ValueError(
                "A value is required for the constant strategy"
            )

        return self


class TypeConversionRule(BaseModel):
    column: str

    target_type: Literal[
        "string",
        "integer",
        "float",
        "datetime",
        "boolean"
    ]


class TextCleaningRule(BaseModel):
    column: str
    strip_whitespace: bool = True

    case: Literal[
        "none",
        "lower",
        "upper",
        "title"
    ] = "none"


class DatasetCleaningRequest(BaseModel):

    remove_duplicates: bool = False

    missing_values: list[MissingValueRule] = Field(
        default_factory=list
    )

    drop_columns: list[str] = Field(
        default_factory=list
    )

    rename_columns: dict[str, str] = Field(
        default_factory=dict
    )

    type_conversions: list[TypeConversionRule] = Field(
        default_factory=list
    )

    text_cleaning: list[TextCleaningRule] = Field(
        default_factory=list
    )


class CleaningReport(BaseModel):

    original_rows: int
    cleaned_rows: int

    original_columns: int
    cleaned_columns: int

    duplicates_removed: int

    missing_values_before: int
    missing_values_after: int

    dropped_columns: list[str]
    renamed_columns: dict[str, str]

    converted_columns: list[str]
    cleaned_text_columns: list[str]


class DatasetCleaningResponse(BaseModel):

    id: str
    original_dataset_id: str

    name: str
    file_type: str

    status: str

    report: CleaningReport
