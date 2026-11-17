
import numpy as np
import pandas as pd

from pandas.api.types import is_numeric_dtype, is_bool_dtype


def make_json_safe(value):
    """Convert Pandas and NumPy values into JSON-safe values."""

    if value is None or pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if isinstance(value, np.generic):
        value = value.item()

    if isinstance(value, (str, int, float, bool)):
        if isinstance(value, float) and not np.isfinite(value):
            return None
        return value

    return str(value)


def validate_chart_columns(
    dataframe: pd.DataFrame,
    columns: list[str]
):
    """Validate that requested columns exist."""

    if not dataframe.columns.is_unique:
        raise ValueError(
            "Visualization requires unique column names"
        )

    missing = [
        column
        for column in columns
        if column not in dataframe.columns
    ]

    if missing:
        raise ValueError(
            f"Columns not found in dataset: {missing}"
        )


def require_numeric(
    dataframe: pd.DataFrame,
    column: str
):
    """Ensure a column contains numeric data."""

    if (
        not is_numeric_dtype(dataframe[column])
        or is_bool_dtype(dataframe[column])
    ):
        raise ValueError(
            f"Column '{column}' must be numeric for this chart"
        )


def create_bar_or_line_chart(
    dataframe: pd.DataFrame,
    request
) -> dict:

    x = request.x_column
    y = request.y_column

    if x == y:
        raise ValueError(
            "X and Y columns must be different"
        )

    if request.aggregation != "count":
        require_numeric(dataframe, y)

    grouped = dataframe.groupby(
        x,
        dropna=False,
        sort=False
    )[y]

    if request.aggregation == "sum":
        result = grouped.sum(min_count=1)

    elif request.aggregation == "mean":
        result = grouped.mean()

    elif request.aggregation == "median":
        result = grouped.median()

    else:
        result = grouped.count()

    result = result.head(request.limit)

    data = [
        {
            "x": make_json_safe(category),
            "y": make_json_safe(value)
        }
        for category, value in result.items()
    ]

    return {
        "title": f"{request.chart_type.title()} Chart: {y} by {x}",
        "x_axis_label": x,
        "y_axis_label": f"{request.aggregation.title()} of {y}",
        "data": data
    }


def create_scatter_chart(
    dataframe: pd.DataFrame,
    request
) -> dict:

    x = request.x_column
    y = request.y_column

    if x == y:
        raise ValueError(
            "X and Y columns must be different"
        )

    require_numeric(dataframe, x)
    require_numeric(dataframe, y)

    selected = dataframe[[x, y]].dropna()

    selected = selected[
        np.isfinite(selected[x].to_numpy(dtype=float))
        & np.isfinite(selected[y].to_numpy(dtype=float))
    ]

    selected = selected.head(request.limit)

    data = [
        {
            "x": make_json_safe(row[x]),
            "y": make_json_safe(row[y])
        }
        for _, row in selected.iterrows()
    ]

    return {
        "title": f"Scatter Plot: {y} vs {x}",
        "x_axis_label": x,
        "y_axis_label": y,
        "data": data
    }


def create_pie_chart(
    dataframe: pd.DataFrame,
    request
) -> dict:

    x = request.x_column
    y = request.y_column

    if y is None:
        result = dataframe[x].value_counts(
            dropna=False
        ).head(request.limit)

        data = [
            {
                "label": str(make_json_safe(category)),
                "value": int(count)
            }
            for category, count in result.items()
        ]

        value_label = "Count"

    else:
        if x == y:
            raise ValueError(
                "Category and value columns must be different"
            )

        require_numeric(dataframe, y)

        result = (
            dataframe.groupby(
                x,
                dropna=False,
                sort=False
            )[y]
            .sum(min_count=1)
            .sort_values(ascending=False)
            .head(request.limit)
        )

        data = [
            {
                "label": str(make_json_safe(category)),
                "value": make_json_safe(value)
            }
            for category, value in result.items()
        ]

        value_label = y

    return {
        "title": f"Pie Chart: {x} Distribution",
        "x_axis_label": x,
        "y_axis_label": value_label,
        "data": data
    }


def create_histogram(
    dataframe: pd.DataFrame,
    request
) -> dict:

    column = request.x_column

    require_numeric(dataframe, column)

    values = dataframe[column].dropna()

    values = values[
        np.isfinite(values.to_numpy(dtype=float))
    ]

    if values.empty:
        raise ValueError(
            f"Column '{column}' has no valid numeric values"
        )

    counts, edges = np.histogram(
        values,
        bins=request.bins
    )

    data = [
        {
            "bin_start": safe_start,
            "bin_end": safe_end,
            "count": int(count)
        }
        for safe_start, safe_end, count in zip(
            [make_json_safe(edge) for edge in edges[:-1]],
            [make_json_safe(edge) for edge in edges[1:]],
            counts
        )
    ]

    return {
        "title": f"Histogram: {column}",
        "x_axis_label": column,
        "y_axis_label": "Frequency",
        "data": data
    }


def create_heatmap(dataframe: pd.DataFrame) -> dict:

    numeric_columns = [
        column
        for column in dataframe.columns
        if (
            is_numeric_dtype(dataframe[column])
            and not is_bool_dtype(dataframe[column])
        )
    ]

    if len(numeric_columns) < 2:
        raise ValueError(
            "Heatmap requires at least two numeric columns"
        )

    correlation = dataframe[numeric_columns].corr(
        method="pearson"
    )

    labels = [str(column) for column in numeric_columns]

    matrix = [
        [
            make_json_safe(correlation.loc[row, column])
            for column in numeric_columns
        ]
        for row in numeric_columns
    ]

    return {
        "title": "Numerical Correlation Heatmap",
        "x_axis_label": "Numerical Columns",
        "y_axis_label": "Numerical Columns",
        "labels": labels,
        "matrix": matrix
    }


def generate_visualization(
    dataframe: pd.DataFrame,
    request
) -> dict:
    """
    Generate chart-ready data for the requested chart type.
    """

    if dataframe.empty:
        raise ValueError(
            "Cannot generate a visualization from an empty dataset"
        )

    if request.chart_type == "heatmap":
        return create_heatmap(dataframe)

    columns = []

    if request.x_column:
        columns.append(request.x_column)

    if request.y_column:
        columns.append(request.y_column)

    validate_chart_columns(dataframe, columns)

    if request.chart_type in {"bar", "line"}:
        return create_bar_or_line_chart(dataframe, request)

    if request.chart_type == "scatter":
        return create_scatter_chart(dataframe, request)

    if request.chart_type == "pie":
        return create_pie_chart(dataframe, request)

    if request.chart_type == "histogram":
        return create_histogram(dataframe, request)

    raise ValueError(
        f"Unsupported chart type: {request.chart_type}"
    )
