
from typing import Any

import pandas as pd
from pandas.api.types import is_numeric_dtype, is_string_dtype

from app.schemas.cleaning import (
    DatasetCleaningRequest,
)


def validate_columns(
    dataframe: pd.DataFrame,
    requested_columns: list[str]
) -> None:
    """Ensure every requested column exists."""

    missing_columns = [
        column
        for column in requested_columns
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Columns not found in dataset: {missing_columns}"
        )


def convert_column_type(
    series: pd.Series,
    target_type: str
) -> pd.Series:
    """Convert a Pandas Series into the requested data type."""

    if target_type == "string":
        return series.astype("string")

    if target_type == "integer":
        numeric = pd.to_numeric(series, errors="raise")

        non_missing = numeric.dropna()

        if not non_missing.empty:
            if not (non_missing % 1 == 0).all():
                raise ValueError(
                    "Cannot convert column to integer: "
                    "some values contain decimal fractions"
                )

        return numeric.astype("Int64")

    if target_type == "float":
        return pd.to_numeric(
            series,
            errors="raise"
        ).astype("Float64")

    if target_type == "datetime":
        return pd.to_datetime(
            series,
            errors="raise"
        )

    if target_type == "boolean":
        mapping = {
            "true": True,
            "false": False,
            "1": True,
            "0": False,
            "yes": True,
            "no": False,
            "y": True,
            "n": False
        }

        def convert_boolean(value: Any):
            if pd.isna(value):
                return pd.NA

            if isinstance(value, bool):
                return value

            normalized = str(value).strip().lower()

            if normalized not in mapping:
                raise ValueError(
                    f"Cannot convert value '{value}' to boolean"
                )

            return mapping[normalized]

        return series.map(convert_boolean).astype("boolean")

    raise ValueError(
        f"Unsupported target type: {target_type}"
    )


def clean_dataset(
    dataframe: pd.DataFrame,
    request: DatasetCleaningRequest
) -> tuple[pd.DataFrame, dict]:
    """
    Apply requested cleaning operations to a copy
    of the original DataFrame.
    """

    # Preserve original data
    cleaned = dataframe.copy(deep=True)

    original_rows = len(cleaned)
    original_columns = len(cleaned.columns)

    missing_values_before = int(
        cleaned.isna().sum().sum()
    )

    duplicates_removed = 0
    dropped_columns = []
    renamed_columns = {}
    converted_columns = []
    cleaned_text_columns = []

    # Collect all columns referenced by the request
    requested_columns = (
        request.drop_columns
        + list(request.rename_columns.keys())
        + [rule.column for rule in request.missing_values]
        + [rule.column for rule in request.type_conversions]
        + [rule.column for rule in request.text_cleaning]
    )

    # Validate column names before modifying the data
    validate_columns(cleaned, requested_columns)

    # Prevent conflicting operations on dropped columns
    dropped_set = set(request.drop_columns)

    other_columns = (
        list(request.rename_columns.keys())
        + [rule.column for rule in request.missing_values]
        + [rule.column for rule in request.type_conversions]
        + [rule.column for rule in request.text_cleaning]
    )

    conflicts = dropped_set.intersection(other_columns)

    if conflicts:
        raise ValueError(
            f"Cannot modify columns that are also being dropped: "
            f"{sorted(conflicts)}"
        )

    # 1. Remove duplicate rows
    if request.remove_duplicates:
        duplicates_removed = int(cleaned.duplicated().sum())

        cleaned = cleaned.drop_duplicates().copy()

    # 2. Handle missing values
    for rule in request.missing_values:

        column = rule.column
        strategy = rule.strategy

        if strategy == "drop":
            cleaned = cleaned.dropna(
                subset=[column]
            ).copy()

        elif strategy == "mean":
            if not is_numeric_dtype(cleaned[column]):
                raise ValueError(
                    f"Mean strategy requires a numeric column: {column}"
                )

            fill_value = cleaned[column].mean()

            if pd.isna(fill_value):
                raise ValueError(
                    f"Cannot calculate mean for empty column: {column}"
                )

            cleaned[column] = cleaned[column].fillna(fill_value)

        elif strategy == "median":
            if not is_numeric_dtype(cleaned[column]):
                raise ValueError(
                    f"Median strategy requires a numeric column: {column}"
                )

            fill_value = cleaned[column].median()

            if pd.isna(fill_value):
                raise ValueError(
                    f"Cannot calculate median for empty column: {column}"
                )

            cleaned[column] = cleaned[column].fillna(fill_value)

        elif strategy == "mode":
            modes = cleaned[column].mode(dropna=True)

            if modes.empty:
                raise ValueError(
                    f"Cannot calculate mode for empty column: {column}"
                )

            cleaned[column] = cleaned[column].fillna(
                modes.iloc[0]
            )

        elif strategy == "constant":
            cleaned[column] = cleaned[column].fillna(
                rule.value
            )

    # 3. Rename columns
    if request.rename_columns:

        new_names = [
            request.rename_columns.get(column, column)
            for column in cleaned.columns
        ]

        if len(new_names) != len(set(new_names)):
            raise ValueError(
                "Renaming would create duplicate column names"
            )

        cleaned = cleaned.rename(
            columns=request.rename_columns
        )

        renamed_columns = request.rename_columns.copy()

    # 4. Convert data types
    for rule in request.type_conversions:

        column = rule.column

        try:
            cleaned[column] = convert_column_type(
                cleaned[column],
                rule.target_type
            )

        except (ValueError, TypeError, OverflowError) as error:
            raise ValueError(
                f"Failed to convert column '{column}' "
                f"to {rule.target_type}: {error}"
            ) from error

        converted_columns.append(column)

    # 5. Standardize text values
    for rule in request.text_cleaning:

        column = rule.column

        if not (
            is_string_dtype(cleaned[column].dtype)
            or cleaned[column].dtype == object
        ):
            raise ValueError(
                f"Text cleaning requires a text column: {column}"
            )

        cleaned[column] = cleaned[column].astype("string")

        if rule.strip_whitespace:
            cleaned[column] = cleaned[column].str.strip()

        if rule.case == "lower":
            cleaned[column] = cleaned[column].str.lower()

        elif rule.case == "upper":
            cleaned[column] = cleaned[column].str.upper()

        elif rule.case == "title":
            cleaned[column] = cleaned[column].str.title()

        cleaned_text_columns.append(column)

    # 6. Drop requested columns
    if request.drop_columns:

        dropped_columns = request.drop_columns.copy()

        cleaned = cleaned.drop(
            columns=request.drop_columns
        )

    # 7. Calculate final statistics
    missing_values_after = int(
        cleaned.isna().sum().sum()
    )

    report = {
        "original_rows": original_rows,
        "cleaned_rows": len(cleaned),

        "original_columns": original_columns,
        "cleaned_columns": len(cleaned.columns),

        "duplicates_removed": duplicates_removed,

        "missing_values_before": missing_values_before,
        "missing_values_after": missing_values_after,

        "dropped_columns": dropped_columns,
        "renamed_columns": renamed_columns,

        "converted_columns": converted_columns,
        "cleaned_text_columns": cleaned_text_columns
    }

    return cleaned, report
