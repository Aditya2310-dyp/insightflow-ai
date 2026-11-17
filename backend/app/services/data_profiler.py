
from typing import Any

import pandas as pd
from pandas.api.types import is_numeric_dtype


def make_json_safe(value: Any) -> Any:
    """Convert Pandas and NumPy values into JSON-compatible values."""

    if value is None or pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()

    return value


def profile_dataset(dataframe: pd.DataFrame) -> dict:
    """
    Generate a complete profile of a Pandas DataFrame.
    """

    total_rows, total_columns = dataframe.shape
    total_cells = total_rows * total_columns

    # Overall missing-value statistics
    missing_cells = int(dataframe.isna().sum().sum())

    missing_percentage = (
        (missing_cells / total_cells) * 100
        if total_cells > 0 else 0.0
    )

    # Duplicate row statistics
    duplicate_rows = int(dataframe.duplicated().sum())

    # Data quality indicator
    completeness = (
        1 - (missing_cells / total_cells)
        if total_cells > 0 else 0
    )

    duplicate_free_ratio = (
        1 - (duplicate_rows / total_rows)
        if total_rows > 0 else 0
    )

    quality_score = round(
        (completeness * 0.7 + duplicate_free_ratio * 0.3) * 100,
        2
    )

    # Profile each column
    column_profiles = []

    for index, column_name in enumerate(dataframe.columns):

        series = dataframe.iloc[:, index]

        missing_count = int(series.isna().sum())

        missing_percent = (
            (missing_count / total_rows) * 100
            if total_rows > 0 else 0.0
        )

        unique_count = int(series.nunique(dropna=True))

        column_profile = {
            "name": str(column_name),
            "data_type": str(series.dtype),
            "missing_count": missing_count,
            "missing_percentage": round(missing_percent, 2),
            "unique_count": unique_count,
            "numeric_statistics": None,
            "top_values": []
        }

        # Numerical column analysis
        if is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):

            numeric_series = series.dropna()

            if not numeric_series.empty:

                column_profile["numeric_statistics"] = {
                    "mean": make_json_safe(numeric_series.mean()),
                    "median": make_json_safe(numeric_series.median()),
                    "std": make_json_safe(numeric_series.std()),
                    "min": make_json_safe(numeric_series.min()),
                    "max": make_json_safe(numeric_series.max()),
                    "q1": make_json_safe(numeric_series.quantile(0.25)),
                    "q3": make_json_safe(numeric_series.quantile(0.75))
                }

        # Categorical / non-numerical value distribution
        else:

            value_counts = series.value_counts(
                dropna=True
            ).head(5)

            column_profile["top_values"] = [
                {
                    "value": make_json_safe(value),
                    "count": int(count)
                }
                for value, count in value_counts.items()
            ]

        column_profiles.append(column_profile)

    return {
        "total_rows": total_rows,
        "total_columns": total_columns,
        "total_cells": total_cells,
        "memory_usage_bytes": int(
            dataframe.memory_usage(deep=True).sum()
        ),
        "missing_cells": missing_cells,
        "missing_percentage": round(missing_percentage, 2),
        "duplicate_rows": duplicate_rows,
        "quality_score": quality_score,
        "column_profiles": column_profiles
    }
