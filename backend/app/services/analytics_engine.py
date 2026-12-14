
import numpy as np
import pandas as pd

from pandas.api.types import is_numeric_dtype, is_bool_dtype


def make_safe(value):
    """Convert Pandas and NumPy values into JSON-safe values."""

    if value is None or pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if isinstance(value, np.generic):
        value = value.item()

    if isinstance(value, float) and not np.isfinite(value):
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


def validate_column(
    dataframe: pd.DataFrame,
    column: str
):
    """Check whether a requested column exists."""

    if not dataframe.columns.is_unique:
        raise ValueError(
            "Analytics requires unique column names"
        )

    if column not in dataframe.columns:
        raise ValueError(
            f"Column '{column}' not found in dataset"
        )


def require_numeric(
    dataframe: pd.DataFrame,
    column: str
):
    """Ensure a column is numerical."""

    if (
        not is_numeric_dtype(dataframe[column])
        or is_bool_dtype(dataframe[column])
    ):
        raise ValueError(
            f"Column '{column}' must be numeric for this operation"
        )


def execute_aggregate(
    dataframe: pd.DataFrame,
    column: str,
    aggregation: str
):
    """Execute a statistical aggregation."""

    series = dataframe[column]

    if aggregation == "count":
        return int(series.count())

    if aggregation == "nunique":
        return int(series.nunique())

    require_numeric(dataframe, column)

    if aggregation == "sum":
        return make_safe(series.sum())

    if aggregation == "mean":
        return make_safe(series.mean())

    if aggregation == "median":
        return make_safe(series.median())

    if aggregation == "min":
        return make_safe(series.min())

    if aggregation == "max":
        return make_safe(series.max())

    raise ValueError(
        f"Unsupported aggregation: {aggregation}"
    )


def execute_analytics(
    dataframe: pd.DataFrame,
    request
) -> dict:
    """
    Execute a validated analytics request
    against a Pandas DataFrame.
    """

    if not dataframe.columns.is_unique:
        raise ValueError(
            "Analytics requires unique column names"
        )

    operation = request.operation

    # 1. Dataset summary
    if operation == "summary":

        numeric_columns = [
            str(column)
            for column in dataframe.columns
            if (
                is_numeric_dtype(dataframe[column])
                and not is_bool_dtype(dataframe[column])
            )
        ]

        categorical_columns = [
            str(column)
            for column in dataframe.columns
            if column not in numeric_columns
        ]

        result = {
            "total_rows": len(dataframe),
            "total_columns": len(dataframe.columns),
            "missing_values": int(
                dataframe.isna().sum().sum()
            ),
            "duplicate_rows": int(
                dataframe.duplicated().sum()
            ),
            "numeric_columns": numeric_columns,
            "categorical_columns": categorical_columns
        }

        explanation = (
            "Generated an overview of the dataset, "
            "including its dimensions and data quality."
        )

    # 2. Count rows
    elif operation == "count_rows":

        result = {
            "row_count": len(dataframe)
        }

        explanation = (
            f"The dataset contains {len(dataframe)} rows."
        )

    # 3. Count missing values
    elif operation == "count_missing":

        column = request.column

        validate_column(dataframe, column)

        missing_count = int(
            dataframe[column].isna().sum()
        )

        result = {
            "column": column,
            "missing_count": missing_count
        }

        explanation = (
            f"Column '{column}' contains "
            f"{missing_count} missing values."
        )

    # 4. Aggregate a column
    elif operation == "aggregate":

        column = request.column

        validate_column(dataframe, column)

        value = execute_aggregate(
            dataframe,
            column,
            request.aggregation
        )

        result = {
            "column": column,
            "aggregation": request.aggregation,
            "value": value
        }

        explanation = (
            f"Calculated {request.aggregation} "
            f"for column '{column}'."
        )

    # 5. Group and aggregate
    elif operation == "group_by":

        column = request.column
        group_column = request.group_by

        validate_column(dataframe, column)
        validate_column(dataframe, group_column)

        if column == group_column:
            raise ValueError(
                "Aggregation and grouping columns must be different"
            )

        if request.aggregation not in {"count", "nunique"}:
            require_numeric(dataframe, column)

        grouped = dataframe.groupby(
            group_column,
            dropna=False,
            sort=False
        )[column]

        if request.aggregation == "sum":
            values = grouped.sum(min_count=1)

        elif request.aggregation == "mean":
            values = grouped.mean()

        elif request.aggregation == "median":
            values = grouped.median()

        elif request.aggregation == "min":
            values = grouped.min()

        elif request.aggregation == "max":
            values = grouped.max()

        elif request.aggregation == "count":
            values = grouped.count()

        else:
            values = grouped.nunique()

        limit = request.limit if request.limit is not None else 10 
        values = values.head(limit)

        result = {
            "group_column": group_column,
            "aggregation_column": column,
            "aggregation": request.aggregation,
            "groups": [
                {
                    "group": make_safe(group),
                    "value": make_safe(value)
                }
                for group, value in values.items()
            ]
        }

        explanation = (
            f"Calculated {request.aggregation} of '{column}' "
            f"grouped by '{group_column}'."
        )

    # 6. Find top N most frequent values
    elif operation == "top_n":

        column = request.column

        validate_column(dataframe, column)

        limit = request.limit if request.limit is not None else 10 

        frequencies = (
            dataframe[column]
            .value_counts(dropna=False)
            .head(limit)
        )

        result = {
            "column": column,
            "top_values": [
                {
                    "value": make_safe(value),
                    "count": int(count)
                }
                for value, count in frequencies.items()
            ]
        }

        explanation = (
            f"Found the top {limit} most frequent "
            f"values in '{column}'."
        )

    # 7. Calculate correlation
    elif operation == "correlation":

        first_column = request.column
        second_column = request.group_by

        validate_column(dataframe, first_column)
        validate_column(dataframe, second_column)

        if first_column == second_column:
            raise ValueError(
                "Correlation requires two different columns"
            )

        require_numeric(dataframe, first_column)
        require_numeric(dataframe, second_column)

        correlation = dataframe[
            [first_column, second_column]
        ].corr().iloc[0, 1]

        result = {
            "first_column": first_column,
            "second_column": second_column,
            "pearson_correlation": make_safe(correlation)
        }

        explanation = (
            f"Calculated the Pearson correlation between "
            f"'{first_column}' and '{second_column}'."
        )

    else:
        raise ValueError(
            f"Unsupported analytics operation: {operation}"
        )

    return {
        "result": result,
        "explanation": explanation
    }
