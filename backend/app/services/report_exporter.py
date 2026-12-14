"""Build the PDF and Excel versions of a saved report."""

import io
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing, String
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

BLUE = colors.HexColor("#2563EB")
LIGHT = colors.HexColor("#EFF6FF")
BORDER = colors.HexColor("#CBD5E1")
PALETTE = [colors.HexColor(c) for c in (
    "#2563EB", "#059669", "#D97706", "#DC2626",
    "#7C3AED", "#0891B2", "#DB2777", "#65A30D",
)]
WIDTH = 480


def load_fonts() -> tuple[str, str]:
    """Prefer a Unicode font so symbols such as the rupee sign print."""

    options = [
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]

    for regular, bold in options:
        if Path(regular).is_file() and Path(bold).is_file():
            pdfmetrics.registerFont(TTFont("ReportFont", regular))
            pdfmetrics.registerFont(TTFont("ReportFont-Bold", bold))
            pdfmetrics.registerFontFamily(
                "ReportFont", normal="ReportFont", bold="ReportFont-Bold",
                italic="ReportFont", boldItalic="ReportFont-Bold",
            )
            return "ReportFont", "ReportFont-Bold"

    return "Helvetica", "Helvetica-Bold"


FONT, BOLD = load_fonts()


def number(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.2f}"
    return str(value)


def short(value, limit=30) -> str:
    text = str(value)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def pretty_date(value: str) -> str:
    try:
        return datetime.fromisoformat(value).strftime("%d %b %Y, %H:%M UTC")
    except (TypeError, ValueError):
        return str(value)


def build_styles():
    styles = getSampleStyleSheet()

    for style in styles.byName.values():
        if hasattr(style, "fontName"):
            is_heading = style.name.startswith(("Title", "Heading"))
            style.fontName = BOLD if is_heading else FONT

    cell = styles["BodyText"].clone("Cell", fontSize=8, leading=10)
    styles.add(cell)
    return styles


def paragraph(text, style) -> Paragraph:
    """Escape user text so characters like < and & cannot break the PDF."""

    return Paragraph(escape(str(text)).replace("\n", "<br/>"), style)


def make_table(headers, rows, styles, widths=None) -> Table:
    widths = widths or [WIDTH / len(headers)] * len(headers)
    data = [
        [paragraph(short(value, 120), styles["Cell"]) for value in row]
        for row in [headers, *rows]
    ]
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return table


def style_axis(chart):
    chart.x, chart.y, chart.width, chart.height = 55, 55, 400, 140
    chart.valueAxis.labels.fontName = FONT
    chart.valueAxis.labels.fontSize = 7
    chart.categoryAxis.labels.fontName = FONT
    chart.categoryAxis.labels.fontSize = 7
    chart.categoryAxis.labels.angle = 30
    chart.categoryAxis.labels.boxAnchor = "ne"
    chart.categoryAxis.joinAxisMode = "bottom"


def category_chart(labels, values, line=False) -> Drawing:
    drawing = Drawing(WIDTH, 210)
    chart = HorizontalLineChart() if line else VerticalBarChart()
    style_axis(chart)
    chart.data = [values]
    step = max(1, len(labels) // 20)
    chart.categoryAxis.categoryNames = [
        short(label, 14) if index % step == 0 else ""
        for index, label in enumerate(labels)
    ]

    if line:
        chart.lines[0].strokeColor = BLUE
    else:
        chart.bars[0].fillColor = BLUE
        chart.bars[0].strokeColor = None

    if min(values) >= 0:
        chart.valueAxis.valueMin = 0

    drawing.add(chart)
    return drawing


def pie_chart(labels, values) -> Drawing:
    drawing = Drawing(WIDTH, 200)
    pie = Pie()
    pie.x, pie.y, pie.width, pie.height = 40, 20, 160, 160
    pie.data = values
    pie.labels = None
    total = sum(values)

    for index, (label, value) in enumerate(zip(labels, values)):
        color = PALETTE[index % len(PALETTE)]
        pie.slices[index].fillColor = color
        y = 180 - index * 15
        if y > 0:
            drawing.add(String(
                240, y,
                f"{short(label, 24)}: {number(value)} ({value / total:.1%})",
                fontName=FONT, fontSize=8, fillColor=color,
            ))

    drawing.add(pie)
    return drawing


def scatter_chart(points) -> Drawing:
    drawing = Drawing(WIDTH, 210)
    plot = LinePlot()
    plot.x, plot.y, plot.width, plot.height = 55, 30, 400, 165
    plot.data = [sorted(points)]
    plot.joinedLines = 0
    marker = makeMarker("FilledCircle")
    marker.size = 3
    marker.fillColor = BLUE
    marker.strokeColor = BLUE
    plot.lines[0].symbol = marker

    for axis in (plot.xValueAxis, plot.yValueAxis):
        axis.labels.fontName = FONT
        axis.labels.fontSize = 7

    drawing.add(plot)
    return drawing


def heatmap_table(labels, matrix, styles) -> Table:
    labels, matrix = labels[:8], [row[:8] for row in matrix[:8]]
    rows = [["", *labels]]
    for label, row in zip(labels, matrix):
        rows.append([label, *["-" if v is None else f"{v:.2f}" for v in row]])

    table = make_table(rows[0], rows[1:], styles)
    for r, row in enumerate(matrix, start=1):
        for c, value in enumerate(row, start=1):
            if value is not None:
                base = BLUE if value >= 0 else colors.HexColor("#DC2626")
                shade = colors.linearlyInterpolatedColor(
                    colors.white, base, 0, 1, min(abs(value), 1) * 0.6
                )
                table.setStyle(TableStyle([("BACKGROUND", (c, r), (c, r), shade)]))
    return table


def chart_flowable(chart: dict, styles):
    """Redraw one saved visualization. Returns None if it has no data."""

    kind = chart.get("chart_type")

    if kind == "heatmap":
        if not chart.get("labels") or not chart.get("matrix"):
            return None
        return heatmap_table(chart["labels"], chart["matrix"], styles)

    data = chart.get("data") or []

    if kind in ("bar", "line"):
        pairs = [(d.get("x"), d.get("y")) for d in data if d.get("y") is not None]
        if not pairs or (kind == "line" and len(pairs) < 2):
            return None
        labels, values = zip(*pairs[:60])
        return category_chart(labels, list(values), line=kind == "line")

    if kind == "histogram":
        if not data:
            return None
        labels = [f"{d['bin_start']:,.4g} to {d['bin_end']:,.4g}" for d in data]
        return category_chart(labels, [d["count"] for d in data])

    if kind == "pie":
        pairs = [
            (d.get("label"), d.get("value")) for d in data
            if (d.get("value") or 0) > 0
        ]
        if not pairs:
            return None
        labels, values = zip(*pairs[:12])
        return pie_chart(labels, list(values))

    if kind == "scatter":
        points = [
            (d["x"], d["y"]) for d in data
            if d.get("x") is not None and d.get("y") is not None
        ]
        return scatter_chart(points) if len(points) > 1 else None

    return None


def build_pdf(report: dict) -> io.BytesIO:
    buffer = io.BytesIO()
    styles = build_styles()
    body, heading, sub = styles["BodyText"], styles["Heading2"], styles["Heading3"]
    sections = report.get("sections", {})
    story = [
        paragraph(report["title"], styles["Title"]),
        paragraph(
            f"Dataset: {report['dataset_name']}  |  "
            f"Generated: {pretty_date(report['created_at'])}",
            body,
        ),
        Spacer(1, 14),
    ]
    count = 0

    def title(text):
        nonlocal count
        count += 1
        story.append(paragraph(f"{count}. {text}", heading))

    summary = sections.get("summary", {})

    if summary:
        title("Executive Summary")
        if summary.get("question"):
            story.append(paragraph(f"Question: {summary['question']}", sub))
        story.append(paragraph(summary.get("text", ""), body))

    if summary.get("metrics"):
        title("Key Metrics")
        metrics = summary["metrics"]
        story.append(make_table(
            [m["label"] for m in metrics], [[m["value"] for m in metrics]], styles
        ))

    if summary.get("insights"):
        title("Insights")
        for insight in summary["insights"]:
            story.append(KeepTogether([
                paragraph(insight["title"], sub),
                paragraph(insight["text"], body),
                chart_flowable(insight["chart"], styles) or Spacer(1, 1),
            ]))

    if summary.get("recommendations"):
        title("Recommendations")
        for action in summary["recommendations"]:
            story.append(paragraph(f"• {action}", body))

    charts = [
        (chart, chart_flowable(chart, styles))
        for chart in sections.get("visualizations", [])
    ]
    charts = [(chart, drawing) for chart, drawing in charts if drawing is not None]
    if charts:
        title("Saved Charts")
        for chart, drawing in charts:
            story.append(KeepTogether([
                paragraph(chart.get("title", "Chart"), sub), drawing, Spacer(1, 8),
            ]))

    if sections.get("ai_analysis"):
        title("AI Analyst Questions and Answers")
        for conversation in sections["ai_analysis"]:
            for message in conversation.get("messages", []):
                speaker = "Q" if message.get("role") == "user" else "A"
                story.append(paragraph(
                    f"{speaker}: {str(message.get('content', ''))[:2000]}", body
                ))
            story.append(Spacer(1, 8))

    title("Limitations")
    story.append(paragraph(
        "These results describe this dataset only. Correlation does not "
        "prove cause, and flagged outliers may be valid values.", body,
    ))

    # Data details go last, for readers who want to check them.
    story.append(PageBreak())
    story.append(paragraph("Appendix: Data Details", heading))

    overview = sections.get("overview")
    if overview:
        story.append(paragraph("Columns", sub))
        story.append(make_table(
            ["Column", "Data type"],
            [[c["name"], c["data_type"]] for c in overview["columns"]],
            styles,
        ))

    quality = sections.get("data_quality")
    if quality:
        story.append(paragraph("Data Quality", sub))
        story.append(paragraph(
            f"Score {quality['quality_score']} / 100. "
            f"Duplicate rows: {number(quality['duplicate_rows'])}.", body,
        ))
        story.append(make_table(
            ["Column", "Missing", "Missing %", "Unique values"],
            [
                [c["name"], number(c["missing_count"]),
                 f"{c['missing_percentage']}%", number(c["unique_count"])]
                for c in quality["column_profiles"]
            ],
            styles, [200, 90, 90, 100],
        ))

    numeric = sections.get("exploratory_analysis", {}).get("numerical_summary")
    if numeric:
        story.append(paragraph("Numerical Summary", sub))
        keys = ("mean", "median", "minimum", "maximum", "standard_deviation")
        story.append(make_table(
            ["Column", "Mean", "Median", "Min", "Max", "Std dev"],
            [[name, *[number(s.get(k)) for k in keys]] for name, s in numeric.items()],
            styles, [105, 75, 75, 75, 75, 75],
        ))

    if summary.get("key_findings"):
        story.append(paragraph("Data Findings", sub))
        for finding in summary["key_findings"]:
            story.append(paragraph(f"• {finding}", body))

    def page_number(canvas, document):
        canvas.setFont(FONT, 8)
        canvas.drawRightString(A4[0] - 40, 25, f"Page {document.page}")

    SimpleDocTemplate(
        buffer, pagesize=A4, title=report["title"],
        leftMargin=55, rightMargin=55, topMargin=50, bottomMargin=45,
    ).build(story, onFirstPage=page_number, onLaterPages=page_number)

    buffer.seek(0)
    return buffer

def add_sheet(workbook, name, headers, rows):
    sheet = workbook.create_sheet(name)

    for row in [headers, *rows]:
        sheet.append([
            ILLEGAL_CHARACTERS_RE.sub("", value)[:32000]
            if isinstance(value, str) else value
            for value in row
        ])

    for row in sheet.iter_rows():
        for cell in row:
            # Keep text such as "=1+1" from running as a formula.
            if isinstance(cell.value, str):
                cell.data_type = "s"
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DBEAFE")

    for column in sheet.columns:
        longest = max(len(str(cell.value or "")) for cell in column)
        sheet.column_dimensions[column[0].column_letter].width = min(longest + 3, 60)

    sheet.freeze_panes = "A2"


def build_excel(report: dict) -> io.BytesIO:
    workbook = Workbook()
    workbook.remove(workbook.active)
    sections = report.get("sections", {})
    summary = sections.get("summary", {})

    add_sheet(workbook, "Summary", ["Item", "Detail"], [
        ["Report title", report["title"]],
        ["Dataset", report["dataset_name"]],
        ["Generated", pretty_date(report["created_at"])],
        *([["Executive summary", summary["text"]]] if summary else []),
        *[["Insight", i["text"]] for i in summary.get("insights", [])],
        *[["Finding", item] for item in summary.get("key_findings", [])],
        *[["Recommendation", item] for item in summary.get("recommendations", [])],
    ])

    quality = sections.get("data_quality")
    overview = sections.get("overview")
    if quality:
        add_sheet(
            workbook, "Columns",
            ["Column", "Data type", "Missing", "Missing %", "Unique values"],
            [
                [c["name"], c["data_type"], c["missing_count"],
                 c["missing_percentage"], c["unique_count"]]
                for c in quality["column_profiles"]
            ],
        )
    elif overview:
        add_sheet(workbook, "Columns", ["Column", "Data type"],
                  [[c["name"], c["data_type"]] for c in overview["columns"]])

    numeric = sections.get("exploratory_analysis", {}).get("numerical_summary")
    if numeric:
        keys = ("count", "mean", "median", "standard_deviation",
                "minimum", "maximum", "q1", "q3", "skewness")
        add_sheet(
            workbook, "Numeric Stats",
            ["Column", *[k.replace("_", " ").title() for k in keys]],
            [[name, *[s.get(k) for k in keys]] for name, s in numeric.items()],
        )

    rows = []
    for chart in sections.get("visualizations", []):
        name = chart.get("title", "Chart")
        for point in chart.get("data", []):
            if "bin_start" in point:
                rows.append([name, f"{point['bin_start']} to {point['bin_end']}",
                             point["count"]])
            elif "label" in point:
                rows.append([name, point["label"], point["value"]])
            else:
                rows.append([name, point.get("x"), point.get("y")])
        labels = chart.get("labels", [])
        for label, values in zip(labels, chart.get("matrix", [])):
            rows.extend(
                [name, f"{label} / {other}", value]
                for other, value in zip(labels, values)
            )
    if rows:
        add_sheet(workbook, "Chart Data", ["Chart", "Category / X", "Value / Y"], rows)

    messages = [
        [index, message.get("role", ""), str(message.get("content", ""))]
        for index, conversation in enumerate(sections.get("ai_analysis", []), 1)
        for message in conversation.get("messages", [])
    ]
    if messages:
        add_sheet(workbook, "AI Analysis", ["Conversation", "From", "Message"], messages)

    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer
