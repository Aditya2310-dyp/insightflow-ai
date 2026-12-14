from datetime import datetime, timezone

import pandas as pd

from app.services.data_profiler import profile_dataset
from app.services.eda_engine import run_eda
from app.services.report_insights import build_findings
from app.services.report_business import build_business


def generate_report_content(
    dataframe: pd.DataFrame,
    dataset: dict,
    title: str,
    include_overview: bool = True,
    include_data_quality: bool = True,
    include_visualizations: bool = True,
    include_ai_analysis: bool = True,
    saved_visualizations: list | None = None,
    ai_analysis: list | None = None,
    question: str = ""
) -> dict:

    # MongoDB needs text keys, and Excel headers can be numbers or dates.
    dataframe = dataframe.rename(columns=str)

    profile = profile_dataset(dataframe)
    eda = run_eda(dataframe)
    findings, cleaning_actions = build_findings(profile, eda)
    business = build_business(dataframe, question)

    # Business actions first, then data cleaning.
    recommendations = business["actions"] + [
        f"Low priority: {action}" for action in cleaning_actions
    ]
    headline = [item["text"] for item in business["insights"][:3]]

    report = {
        "title": title,
        "dataset_id": str(dataset["_id"]),
        "dataset_name": dataset["name"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "sections": {
            "summary": {
                "text": " ".join(headline or findings[:3]),
                "question": question,
                "metrics": business["metrics"],
                "insights": business["insights"],
                "ai_written": False,
                "key_findings": findings,
                "recommendations": recommendations
            }
        }
    }

    if include_overview:
        report["sections"]["overview"] = {
            "total_rows": profile["total_rows"],
            "total_columns": profile["total_columns"],
            "total_cells": profile["total_cells"],
            "columns": [
                {
                    "name": str(column),
                    "data_type": str(dataframe[column].dtype)
                }
                for column in dataframe.columns
            ]
        }

    if include_data_quality:
        report["sections"]["data_quality"] = profile

    if include_visualizations:
        report["sections"]["visualizations"] = (
            saved_visualizations or []
        )

    if include_ai_analysis:
        report["sections"]["ai_analysis"] = ai_analysis or []

    report["sections"]["exploratory_analysis"] = eda

    return report