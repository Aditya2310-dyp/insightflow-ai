"""Business view of a dataset: key metrics, insights and actions."""

import re

import pandas as pd
from pandas.api.types import (
    is_bool_dtype,
    is_datetime64_any_dtype,
    is_numeric_dtype,
)

TOTAL_WORDS = r"sales|revenue|amount|profit|cost|quantity|qty|units|income|spend|total"
MEASURE_WORDS = TOTAL_WORDS + r"|price|fare|salary|score|rating"
SKIP_WORDS = r"(^|_| )(id|year|month|day|zip|pin|code|phone|no)($|_| )|[a-z]I[dD]$"


def mentioned(name: str, question: str) -> bool:
    return bool(re.search(rf"\b{re.escape(name.lower())}\b", question.lower()))


def pick_measures(frame: pd.DataFrame, question: str) -> list[str]:
    """Numeric columns worth reporting, most relevant first."""

    ranked = []
    for name in frame.columns:
        series = frame[name]
        if not is_numeric_dtype(series) or is_bool_dtype(series):
            continue
        if series.dropna().empty:
            continue

        asked = mentioned(name, question)
        known = bool(re.search(MEASURE_WORDS, name.lower()))

        if not asked:
            if re.search(SKIP_WORDS, name, re.IGNORECASE):
                continue
            # Small whole-number sets are usually categories, not measures.
            if not known and series.nunique() <= 10:
                continue

        ranked.append(((not asked, not known), name))

    return [name for _, name in sorted(ranked, key=lambda item: item[0])]


def how_to_combine(name: str) -> str:
    text = name.lower()
    if re.search(r"price|rate|average|avg|percent", text):
        return "mean"
    return "sum" if re.search(TOTAL_WORDS, text) else "mean"


def find_dates(frame: pd.DataFrame) -> pd.Series | None:
    """Return the first column that really holds dates."""

    for name in frame.columns:
        series = frame[name]

        if is_datetime64_any_dtype(series):
            return series

        if is_numeric_dtype(series):
            continue

        text = series.dropna().astype(str).str.strip()
        parts = text.str.extract(r"^(\d{1,4})[-/](\d{1,2})[-/]\d{1,4}")

        if text.empty or parts[0].notna().mean() < 0.8:
            continue

        if (parts[0].str.len() == 4).mean() > 0.8:
            parsed = pd.to_datetime(series, errors="coerce", format="ISO8601")
        else:
            # Read as day/month unless the data shows month/day.
            day_first = not (pd.to_numeric(parts[1]) > 12).any()
            parsed = pd.to_datetime(
                series, errors="coerce", format="mixed", dayfirst=day_first
            )

        if parsed.notna().mean() >= 0.8:
            return parsed

    return None


def fmt(value: float) -> str:
    return f"{value:,.0f}" if abs(value) >= 1000 else f"{value:,.2f}"


def chart(kind, title, x_label, y_label, pairs) -> dict:
    return {
        "id": title,
        "chart_type": kind,
        "title": title,
        "x_axis_label": x_label,
        "y_axis_label": y_label,
        "data": [{"x": str(x), "y": float(y)} for x, y in pairs],
    }


def build_business(frame: pd.DataFrame, question: str = "") -> dict:
    measures = pick_measures(frame, question)
    metrics = [{"label": "Records", "value": f"{len(frame):,}"}]
    insights, actions = [], []

    for name in measures[:3]:
        how = how_to_combine(name)
        value = frame[name].agg(how)
        word = "Total" if how == "sum" else "Average"
        metrics.append({"label": f"{word} {name}", "value": fmt(value)})

    if not measures:
        return {"metrics": metrics, "insights": [], "actions": []}

    measure = measures[0]
    how = how_to_combine(measure)
    word = "total" if how == "sum" else "average"
    label = f"{word.title()} {measure}"

    # Trend over time
    dates = find_dates(frame)
    if dates is not None:
        data = pd.DataFrame({"date": dates, "value": frame[measure]}).dropna()

        if not data.empty:
            span = (data["date"].max() - data["date"].min()).days
            unit, period = (
                ("D", "day") if span <= 62
                else ("M", "month") if span <= 1100
                else ("Y", "year")
            )
            if data["date"].dt.tz is not None:
                data["date"] = data["date"].dt.tz_localize(None)

            trend = data.groupby(data["date"].dt.to_period(unit))["value"].agg(how)

            if len(trend) >= 2:
                last, before = trend.iloc[-1], trend.iloc[-2]
                text = (
                    f"{label} in {trend.index[-1]} was {fmt(last)}, against "
                    f"{fmt(before)} in {trend.index[-2]}"
                )
                if before:
                    change = (last - before) / abs(before) * 100
                    text += f" ({change:+.1f}%)"
                    if change <= -5:
                        actions.append((
                            "High",
                            f"Find out why {label.lower()} fell in {trend.index[-1]}.",
                            f"It dropped {abs(change):.1f}% from the previous {period}. "
                            f"First check that the {period} is complete.",
                        ))

                insights.append({
                    "title": f"{label} by {period}",
                    "text": text + f". The latest {period} may be incomplete.",
                    "chart": chart(
                        "line", f"{label} by {period}", period, label,
                        trend.tail(36).items(),
                    ),
                })

    # Breakdown by category
    categories = [
        name for name in frame.columns
        if (not is_numeric_dtype(frame[name]) or is_bool_dtype(frame[name]))
        and 2 <= frame[name].nunique() <= 20
    ]
    categories.sort(key=lambda name: not mentioned(name, question))

    for category in categories[:3]:
        grouped = (
            frame.groupby(category)[measure]
            .agg(how)
            .dropna()
            .sort_values(ascending=False)
        )
        if len(grouped) < 2:
            continue

        top, bottom = grouped.index[0], grouped.index[-1]
        text = (
            f"'{top}' has the highest {word} {measure} ({fmt(grouped.iloc[0])}) "
            f"and '{bottom}' the lowest ({fmt(grouped.iloc[-1])})."
        )
        if how == "sum" and grouped.min() >= 0 and grouped.sum() > 0:
            share = grouped.iloc[0] / grouped.sum() * 100
            text += f" '{top}' is {share:.1f}% of the total."

        title = f"{label} by {category}"
        insights.append({
            "title": title,
            "text": text,
            "chart": chart("bar", title, category, label, grouped.items()),
        })
        actions.append((
            "Medium",
            f"Compare '{bottom}' with '{top}' in {category}.",
            f"There is a gap in {word} {measure}; check what differs "
            "before deciding on a change.",
        ))

    return {
        "metrics": metrics,
        "insights": insights,
        "actions": [
            f"{priority} priority: {action} {reason}"
            for priority, action, reason in actions
        ],
    }