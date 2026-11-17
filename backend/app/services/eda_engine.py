
import numpy as np
import pandas as pd

from pandas.api.types import (
    is_numeric_dtype,
    is_bool_dtype
)


def safe_float(value):
    """
    Convert numerical values into JSON-safe floats.
    Replace NaN and infinity with None.
    """

    if value is None or pd.isna(value):
        return None

    value = float(value)

    if not np.isfinite(value):
        return None

    return value


def safe_value(value):
    """
    Convert Pandas and NumPy scalar values into
    JSON-compatible Python values.
    """

    if value is None or pd.isna(value):
        return None

    if isinstance(value, np.generic):
        value = value.item()

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    return value


def analyze_numeric_column(series: pd.Series) -> dict:
    """
    Generate descriptive statistics for a numerical column.
    """

    values = pd.to_numeric(
        series,
        errors="coerce"
    ).dropna()

    # Exclude infinite values from statistical calculations
    values = values[
        np.isfinite(values.to_numpy(dtype=float))
    ]

    if values.empty:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "standard_deviation": None,
            "minimum": None,
            "maximum": None,
            "q1": None,
            "q3": None,
            "skewness": None
        }

    return {
        "count": int(values.count()),
        "mean": safe_float(values.mean()),
        "median": safe_float(values.median()),
        "standard_deviation": safe_float(values.std()),
        "minimum": safe_float(values.min()),
        "maximum": safe_float(values.max()),
        "q1": safe_float(values.quantile(0.25)),
        "q3": safe_float(values.quantile(0.75)),
        "skewness": safe_float(values.skew())
    }


def analyze_categorical_column(series: pd.Series) -> dict:
    """
    Analyze unique values and their frequencies.
    """

    values = series.dropna()

    value_counts = values.value_counts().head(10)

    top_values = [
        {
            "value": safe_value(value),
            "count": int(count)
        }
        for value, count in value_counts.items()
    ]

    if value_counts.empty:
        most_frequent = None
        most_frequent_count = 0
    else:
        most_frequent = safe_value(value_counts.index[0])
        most_frequent_count = int(value_counts.iloc[0])

    return {
        "count": int(values.count()),
        "unique_count": int(values.nunique()),
        "most_frequent": most_frequent,
        "most_frequent_count": most_frequent_count,
        "top_values": top_values
    }


def generate_histogram(series: pd.Series) -> dict:
    """
    Generate histogram bin boundaries and frequencies.
    """

    values = pd.to_numeric(
        series,
        errors="coerce"
    ).dropna()

    values = values[
        np.isfinite(values.to_numpy(dtype=float))
    ]

    if values.empty:
        return {
            "bin_edges": [],
            "counts": []
        }

    counts, bin_edges = np.histogram(
        values,
        bins="auto"
    )

    return {
        "bin_edges": [
            safe_float(edge)
            for edge in bin_edges
        ],
        "counts": [
            int(count)
            for count in counts
        ]
    }


def detect_outliers(series: pd.Series) -> dict:
    """
    Detect outliers using the Interquartile Range method.
    """

    values = pd.to_numeric(
        series,
        errors="coerce"
    ).dropna()

    values = values[
        np.isfinite(values.to_numpy(dtype=float))
    ]

    if values.empty:
        return {
            "lower_bound": None,
            "upper_bound": None,
            "outlier_count": 0,
            "outlier_percentage": 0.0
        }

    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)

    iqr = q3 - q1

    lower_bound = q1 - (1.5 * iqr)
    upper_bound = q3 + (1.5 * iqr)

    outliers = (
        (values < lower_bound)
        | (values > upper_bound)
    )

    outlier_count = int(outliers.sum())

    outlier_percentage = (
        (outlier_count / len(values)) * 100
    )

    return {
        "lower_bound": safe_float(lower_bound),
        "upper_bound": safe_float(upper_bound),
        "outlier_count": outlier_count,
        "outlier_percentage": round(
            outlier_percentage,
            2
        )
    }


def run_eda(dataframe: pd.DataFrame) -> dict:
    """
    Perform complete exploratory data analysis
    on a Pandas DataFrame.
    """

    total_rows, total_columns = dataframe.shape

    # Identify numerical and categorical columns
    numeric_columns = [
        column
        for column in dataframe.columns
        if (
            is_numeric_dtype(dataframe[column])
            and not is_bool_dtype(dataframe[column])
        )
    ]

    categorical_columns = [
        column
        for column in dataframe.columns
        if column not in numeric_columns
    ]

    # 1. Numerical statistics
    numerical_summary = {}

    for column in numeric_columns:
        numerical_summary[column] = (
            analyze_numeric_column(dataframe[column])
        )

    # 2. Categorical statistics
    categorical_summary = {}

    for column in categorical_columns:
        categorical_summary[column] = (
            analyze_categorical_column(dataframe[column])
        )

    # 3. Correlation matrix
    correlation_matrix = {}

    if len(numeric_columns) >= 2:

        correlation = dataframe[
            numeric_columns
        ].corr(method="pearson")

        for column in numeric_columns:

            correlation_matrix[column] = {}

            for other_column in numeric_columns:

                correlation_matrix[column][other_column] = (
                    safe_float(
                        correlation.loc[column, other_column]
                    )
                )

    # 4. Histograms for numerical columns
    distributions = {}

    for column in numeric_columns:
        distributions[column] = generate_histogram(
            dataframe[column]
        )

    # 5. Outlier detection
    outlier_summary = {}

    for column in numeric_columns:
        outlier_summary[column] = detect_outliers(
            dataframe[column]
        )

    return {
        "total_rows": total_rows,
        "total_columns": total_columns,

        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,

        "numerical_summary": numerical_summary,
        "categorical_summary": categorical_summary,

        "correlation_matrix": correlation_matrix,

        "distributions": distributions,

        "outlier_summary": outlier_summary
    }
