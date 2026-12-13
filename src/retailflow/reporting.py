
from pathlib import Path
import pandas as pd
from openpyxl.styles import PatternFill, Font, Alignment


def export_tables_to_excel(
    connection,
    table_to_sheet: dict[str, str],
    output_path: Path
) -> Path:
    """
    Export selected DuckDB analytics tables into a formatted Excel workbook.

    Args:
        connection: Active DuckDB connection.
        table_to_sheet: Dictionary mapping table names to worksheet names.
        output_path: Destination path for the Excel workbook.

    Returns:
        Path to the generated Excel workbook.
    """

    # REUSABLE CORE: Prepare the output folder and file path
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # REUSABLE CORE: Create workbook and export selected analytics tables
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:

        for table_name, sheet_name in table_to_sheet.items():

            # REUSABLE CORE: Retrieve analytics data from DuckDB
            dataframe = connection.execute(
                f'SELECT * FROM "{table_name}"'
            ).df()

            # REUSABLE CORE: Export data to the designated worksheet
            dataframe.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False
            )

            worksheet = writer.sheets[sheet_name]

            # CONFIGURATION: Keep headings visible and enable filters
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

            # CONFIGURATION: Format column headings
            for cell in worksheet[1]:
                cell.font = Font(
                    bold=True,
                    color="FFFFFF"
                )
                cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor="1F4E78"
                )
                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                    wrap_text=True
                )

            worksheet.row_dimensions[1].height = 32

            # CONFIGURATION: Apply appropriate formats to data columns
            for column_cells in worksheet.iter_cols(
                min_row=2,
                max_row=worksheet.max_row
            ):
                header = worksheet.cell(
                    row=1,
                    column=column_cells[0].column
                ).value

                header_lower = str(header).lower()

                numeric_values = [
                    cell.value
                    for cell in column_cells
                    if isinstance(cell.value, (int, float))
                    and not isinstance(cell.value, bool)
                ]

                # CONFIGURATION: Percentages are stored on a 0-100 scale
                if any(term in header_lower for term in [
                    "percentage", "percent", "rate", "margin"
                ]) or header_lower.endswith("_pct"):

                    for cell in column_cells:
                        cell.number_format = '0.00"%"'

                # CONFIGURATION: Detect dates by column name or actual data type
                elif (
                    "date" in header_lower
                    or pd.api.types.is_datetime64_any_dtype(dataframe[header])
                ):

                    for cell in column_cells:
                        cell.number_format = "dd-mmm-yyyy"

                # CONFIGURATION: Format financial values in Indian Rupees
                elif any(term in header_lower for term in [
                    "sales", "revenue", "cost", "value",
                    "profit", "contribution", "discount",
                    "refund", "price", "amount", "spend"
                ]):

                    for cell in column_cells:
                        cell.number_format = (
                            '₹#,##0.00;[Red]-₹#,##0.00'
                        )

                # CONFIGURATION: Display whole-number quantities without decimals
                elif numeric_values and all(
                    float(value).is_integer()
                    for value in numeric_values
                ):

                    for cell in column_cells:
                        cell.number_format = "#,##0"

                # CONFIGURATION: Retain two decimals for other numeric values
                else:

                    for cell in column_cells:
                        cell.number_format = "#,##0.00"

            # CONFIGURATION: Set readable column widths
            for column_cells in worksheet.columns:
                column_letter = column_cells[0].column_letter

                max_length = max(
                    len(str(cell.value))
                    if cell.value is not None else 0
                    for cell in column_cells
                )

                worksheet.column_dimensions[column_letter].width = min(
                    max(max_length + 3, 12),
                    35
                )

    # REUSABLE CORE: Return the generated workbook path
    return output_path



def create_pdf_styles():
    """Create reusable paragraph styles for PDF reports."""

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=27,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=10
    ))

    styles.add(ParagraphStyle(
        name="ReportSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#666666"),
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=colors.HexColor("#17365D"),
        spaceBefore=8,
        spaceAfter=10
    ))

    styles.add(ParagraphStyle(
        name="SubsectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#365F91"),
        spaceBefore=7,
        spaceAfter=5
    ))

    styles.add(ParagraphStyle(
        name="ReportBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        alignment=TA_LEFT,
        textColor=colors.HexColor("#333333"),
        spaceAfter=7
    ))

    styles.add(ParagraphStyle(
        name="ReportSmall",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#666666")
    ))

    return styles


def create_pdf_document(output_path, title):
    """Create a reusable A4 landscape PDF document with page numbering."""

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    def add_page_number(canvas, document):
        canvas.saveState()

        page_width, _ = landscape(A4)

        canvas.setStrokeColor(colors.HexColor("#D9E2F3"))
        canvas.setLineWidth(0.5)
        canvas.line(
            15 * mm,
            12 * mm,
            page_width - 15 * mm,
            12 * mm
        )

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawRightString(
            page_width - 15 * mm,
            8 * mm,
            f"Page {document.page}"
        )

        canvas.restoreState()

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=18 * mm,
        title=title,
        author="RetailFlow"
    )

    return document, add_page_number


def create_pdf_table(data, col_widths=None, repeat_rows=1):
    """Create a consistently formatted table for PDF reports."""

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table, TableStyle

    header_style = ParagraphStyle(
        name="PDFTableHeader",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.white,
        alignment=TA_CENTER
    )

    cell_style = ParagraphStyle(
        name="PDFTableCell",
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#333333"),
        alignment=TA_LEFT
    )

    formatted_data = []

    for row_index, row in enumerate(data):
        formatted_row = []

        for value in row:
            if row_index == 0:
                formatted_row.append(
                    Paragraph(str(value), header_style)
                )
            else:
                formatted_row.append(
                    Paragraph(str(value), cell_style)
                )

        formatted_data.append(formatted_row)

    table = Table(
        formatted_data,
        colWidths=col_widths,
        repeatRows=repeat_rows,
        hAlign="LEFT"
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E2F3")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#F3F6FA")
        ])
    ]))

    return table




def generate_sales_performance_pdf(
    workbook_path,
    output_path,
    business_name,
    reporting_period,
    core_sales_insights,
    channel_insights,
    discount_insights,
    returns_insights
):
    """
    Generate a four-page Sales Performance PDF report.

    REUSABLE CORE:
    - PDF layout and formatting
    - Executive Summary and Methodology extraction
    - Business Insights presentation

    CLIENT-SPECIFIC:
    - Business name and reporting period
    - Source workbook and output path
    """

    from pathlib import Path
    from xml.sax.saxutils import escape

    from openpyxl import load_workbook

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        PageBreak
    )

    workbook_path = Path(workbook_path)
    output_path = Path(output_path)

    if not workbook_path.exists():
        raise FileNotFoundError(
            f"Sales workbook not found: {workbook_path}"
        )

    wb = load_workbook(workbook_path, data_only=True)

    required_sheets = ["Executive Summary", "Methodology"]

    for sheet_name in required_sheets:
        if sheet_name not in wb.sheetnames:
            raise ValueError(
                f"Required worksheet not found: {sheet_name}"
            )

    styles = create_pdf_styles()

    document, page_callback = create_pdf_document(
        output_path,
        "Weekly Sales Performance Report"
    )

    story = []

    navy = colors.HexColor("#17365D")
    blue = colors.HexColor("#365F91")
    light_blue = colors.HexColor("#D9E2F3")
    light_grey = colors.HexColor("#F3F6FA")
    grid_grey = colors.HexColor("#D9E0E8")
    white = colors.white

    # ---------------------------------------------------------
    # REUSABLE CORE: Local paragraph styles
    # ---------------------------------------------------------

    cover_banner_title_style = ParagraphStyle(
        "CoverBannerTitle",
        parent=styles["ReportTitle"],
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=28,
        alignment=TA_CENTER,
        textColor=colors.white,
        spaceAfter=0
    )


    cover_subtitle_style = ParagraphStyle(
        "CoverSubtitle",
        parent=styles["ReportTitle"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=21,
        alignment=TA_CENTER,
        textColor=navy,
        spaceAfter=0
    )

    cover_detail_style = ParagraphStyle(
        "CoverDetail",
        parent=styles["ReportSubtitle"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        alignment=TA_CENTER,
        textColor=blue
    )

    summary_cell_style = ParagraphStyle(
        "SummaryCell",
        fontName="Helvetica",
        fontSize=6.5,
        leading=8,
        alignment=TA_CENTER
    )

    summary_label_style = ParagraphStyle(
        "SummaryLabel",
        fontName="Helvetica",
        fontSize=6.5,
        leading=8
    )

    summary_header_style = ParagraphStyle(
        "SummaryHeader",
        fontName="Helvetica-Bold",
        fontSize=6.5,
        leading=8,
        textColor=white,
        alignment=TA_CENTER
    )

    summary_section_style = ParagraphStyle(
        "SummarySection",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=8.5,
        textColor=navy
    )

    insight_style = ParagraphStyle(
        "CompactInsight",
        parent=styles["ReportBody"],
        fontSize=8,
        leading=9.5,
        spaceAfter=2
    )

    insight_heading_style = ParagraphStyle(
        "CompactInsightHeading",
        parent=styles["SubsectionHeading"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=11,
        spaceBefore=3,
        spaceAfter=3,
        underline=True
    )

    methodology_header_style = ParagraphStyle(
        "MethodologyHeader",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=9,
        textColor=white
    )

    methodology_topic_style = ParagraphStyle(
        "MethodologyTopic",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9
    )

    methodology_body_style = ParagraphStyle(
        "MethodologyBody",
        fontName="Helvetica",
        fontSize=7.5,
        leading=9
    )

    # ---------------------------------------------------------
    # REUSABLE CORE: Table formatting
    # ---------------------------------------------------------

    def build_report_table(
        data,
        col_widths,
        table_type="standard"
    ):
        table_data = []

        for row_index, row in enumerate(data):

            formatted_row = []

            for col_index, value in enumerate(row):

                text_value = "" if value is None else str(value)
                safe_value = escape(text_value).replace("\n", "<br/>")

                if table_type == "summary":

                    if row_index == 0:
                        cell_style = summary_header_style

                    elif (
                        col_index == 0
                        and all(
                            item is None or item == ""
                            for item in row[1:]
                        )
                    ):
                        cell_style = summary_section_style

                    elif col_index == 0:
                        cell_style = summary_label_style

                    else:
                        cell_style = summary_cell_style

                elif table_type == "methodology":

                    if row_index == 0:
                        cell_style = methodology_header_style

                    elif col_index == 0:
                        cell_style = methodology_topic_style

                    else:
                        cell_style = methodology_body_style

                else:
                    cell_style = methodology_body_style

                formatted_row.append(
                    Paragraph(safe_value, cell_style)
                )

            table_data.append(formatted_row)

        table = Table(
            table_data,
            colWidths=col_widths,
            repeatRows=1,
            hAlign="LEFT"
        )

        table_style = [
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("GRID", (0, 0), (-1, -1), 0.35, grid_grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3)
        ]

        if table_type == "summary":

            table_style.extend([
                ("ALIGN", (1, 0), (-1, -1), "CENTER")
            ])

            for row_index, row in enumerate(data[1:], start=1):

                is_section = (
                    row[0] is not None
                    and all(
                        value is None or value == ""
                        for value in row[1:]
                    )
                )

                if is_section:
                    table_style.extend([
                        ("BACKGROUND", (0, row_index), (-1, row_index), light_blue),
                        ("SPAN", (0, row_index), (-1, row_index))
                    ])

                elif row_index % 2 == 0:
                    table_style.append(
                        ("BACKGROUND", (0, row_index), (-1, row_index), light_grey)
                    )

        elif table_type == "methodology":

            for row_index in range(1, len(data)):
                if row_index % 2 == 0:
                    table_style.append(
                        ("BACKGROUND", (0, row_index), (-1, row_index), light_grey)
                    )

        table.setStyle(TableStyle(table_style))

        return table

    # ---------------------------------------------------------
    # REUSABLE CORE: Executive Summary value formatting
    # ---------------------------------------------------------

    def format_summary_value(value, metric, col_index):

        if value is None:
            return ""

        if isinstance(value, str):
            return escape(value)

        metric_lower = str(metric).lower()

        # REUSABLE CORE: Percentage-point changes
        if col_index == 8 and metric_lower in [
            "gross margin %",
            "contribution %",
            "matured return rate %"
        ]:
            return f"{value:+.2f} pp"

        # REUSABLE CORE: Other week-on-week changes
        if col_index == 8:
            return f"{value:+.1f}%"

        # REUSABLE CORE: Percentage metrics
        if "%" in metric_lower:
            return f"{value:.2f}%"

        # REUSABLE CORE: Order and unit counts
        if metric_lower in [
            "orders",
            "delivered units",
            "returned units"
        ]:
            return f"{value:,.0f}"

        # REUSABLE CORE: Financial metrics
        if isinstance(value, (int, float)):
            return f"INR {value:,.2f}"

        return escape(str(value))

    # ---------------------------------------------------------
    # PAGE 1: COVER
    # ---------------------------------------------------------

    story.append(Spacer(1, 30 * mm))

    cover_title = Table(
        [[
            Paragraph(
                "Weekly Sales Performance Report",
                cover_banner_title_style
            )
        ]],
        colWidths=[230 * mm],
        style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), navy),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("LEFTPADDING", (0, 0), (-1, -1), 15),
            ("RIGHTPADDING", (0, 0), (-1, -1), 15),
            ("TOPPADDING", (0, 0), (-1, -1), 20),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 20)
        ])
    )

    story.append(cover_title)
    story.append(Spacer(1, 15 * mm))

    story.append(
        Paragraph(
            escape(business_name),
            cover_detail_style
        )
    )

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph(
            escape(reporting_period),
            cover_detail_style
        )
    )

    story.append(Spacer(1, 25 * mm))

    story.append(
        Paragraph(
            "Sales, Profitability, Channel Performance and Returns",
            cover_subtitle_style
        )
    )

    story.append(PageBreak())

    # ---------------------------------------------------------
    # PAGE 2: EXECUTIVE SUMMARY
    # ---------------------------------------------------------

    executive_sheet = wb["Executive Summary"]

    story.append(
        Paragraph(
            "Executive Summary",
            styles["SectionHeading"]
        )
    )

    summary_data = []

    # Includes header, all three section headings and all metrics.
    # Excel rows 4–21 contain the complete summary.
    for row in executive_sheet.iter_rows(
        min_row=4,
        max_row=21,
        min_col=1,
        max_col=9,
        values_only=True
    ):
        summary_data.append(list(row))

    formatted_summary_data = []

    for row in summary_data:

        metric = row[0]
        formatted_row = []

        for col_index, value in enumerate(row):

            if col_index == 0:
                formatted_row.append(
                    "" if value is None else str(value)
                )
            else:
                formatted_row.append(
                    format_summary_value(
                        value,
                        metric,
                        col_index
                    )
                )

        formatted_summary_data.append(formatted_row)

    summary_table = build_report_table(
        formatted_summary_data,
        col_widths=[
            43 * mm,
            27.5 * mm,
            27.5 * mm,
            27.5 * mm,
            27.5 * mm,
            27.5 * mm,
            27.5 * mm,
            27.5 * mm,
            27.5 * mm
        ],
        table_type="summary"
    )

    story.append(summary_table)

    story.append(PageBreak())

    # ---------------------------------------------------------
    # PAGE 3: BUSINESS INSIGHTS
    # ---------------------------------------------------------

    story.append(
        Paragraph(
            "Business Insights",
            styles["SectionHeading"]
        )
    )

    def add_insight_section(heading, insight_list):

        if not insight_list:
            return

        story.append(
            Paragraph(
                escape(heading),
                insight_heading_style
            )
        )

        for insight in insight_list:

            story.append(
                Paragraph(
                    "- " + escape(str(insight)),
                    insight_style
                )
            )
            story.append(Spacer(1, 2 * mm))

    add_insight_section(
        "Overall Sales and Profitability",
        core_sales_insights
    )

    add_insight_section(
        "Channel Performance",
        channel_insights
    )

    add_insight_section(
        "Discounts",
        discount_insights
    )

    add_insight_section(
        "Returns",
        returns_insights
    )

    story.append(Spacer(1, 3 * mm))

    story.append(
        Paragraph(
            "<b>Note:</b> Contribution after selling costs is not "
            "net profit. It excludes salaries, rent, taxes and "
            "other general business overheads.",
            styles["ReportSmall"]
        )
    )

    story.append(PageBreak())

    # ---------------------------------------------------------
    # PAGE 4: METHODOLOGY
    # ---------------------------------------------------------

    story.append(
        Paragraph(
            "Methodology",
            styles["SectionHeading"]
        )
    )

    methodology_sheet = wb["Methodology"]

    methodology_data = [
        ["Topic", "Definition", "Notes"]
    ]

    # Start from row 2 to avoid duplicating the worksheet header.
    for row in methodology_sheet.iter_rows(
        min_row=2,
        min_col=1,
        max_col=3,
        values_only=True
    ):

        if row[0] is not None:

            methodology_data.append([
                str(row[0]),
                str(row[1] or ""),
                str(row[2] or "")
            ])

    methodology_table = build_report_table(
        methodology_data,
        col_widths=[
            38 * mm,
            105 * mm,
            123 * mm
        ],
        table_type="methodology"
    )

    story.append(methodology_table)

        # REUSABLE CORE: Apply a subtle background to the cover only.
    def cover_page_callback(canvas, doc):
        canvas.saveState()

        canvas.setFillColor(
            colors.HexColor("#EAF1F8")
        )

        canvas.rect(
            0,
            0,
            doc.pagesize[0],
            doc.pagesize[1],
            fill=1,
            stroke=0
        )

        canvas.restoreState()

        page_callback(canvas, doc)

    # ---------------------------------------------------------
    # BUILD PDF
    # ---------------------------------------------------------

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    try:
        document.build(
            story,
            onFirstPage=page_callback,
            onLaterPages=page_callback
        )
    finally:
        wb.close()

    return output_path








def generate_inventory_performance_pdf(
    workbook_path,
    output_path,
    business_name,
    reporting_period,
    inventory_position_insights,
    ageing_insights,
    condition_insights,
    replenishment_insights
):
    """
    Generate a four-page Inventory Performance PDF report.

    REUSABLE CORE:
    - PDF layout and formatting
    - Executive Summary and Methodology extraction
    - Business Insights presentation

    CLIENT-SPECIFIC:
    - Business name and reporting period
    - Source workbook and output path
    """

    from pathlib import Path
    from xml.sax.saxutils import escape

    from openpyxl import load_workbook

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import (
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        PageBreak
    )

    workbook_path = Path(workbook_path)
    output_path = Path(output_path)

    if not workbook_path.exists():
        raise FileNotFoundError(
            f"Inventory workbook not found: {workbook_path}"
        )

    wb = load_workbook(workbook_path, data_only=True)

    required_sheets = ["Executive Summary", "Methodology"]

    for sheet_name in required_sheets:
        if sheet_name not in wb.sheetnames:
            wb.close()
            raise ValueError(
                f"Required worksheet not found: {sheet_name}"
            )

    styles = create_pdf_styles()

    document, page_callback = create_pdf_document(
        output_path,
        "Weekly Inventory Performance Report"
    )

    story = []

    navy = colors.HexColor("#17365D")
    blue = colors.HexColor("#365F91")
    light_blue = colors.HexColor("#D9E2F3")
    light_grey = colors.HexColor("#F3F6FA")
    grid_grey = colors.HexColor("#D9E0E8")
    white = colors.white

    # ---------------------------------------------------------
    # REUSABLE CORE: Local paragraph styles
    # ---------------------------------------------------------

    cover_banner_title_style = ParagraphStyle(
        "InventoryCoverBannerTitle",
        parent=styles["ReportTitle"],
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=28,
        alignment=TA_CENTER,
        textColor=white,
        spaceAfter=0
    )

    cover_subtitle_style = ParagraphStyle(
        "InventoryCoverSubtitle",
        parent=styles["ReportTitle"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=21,
        alignment=TA_CENTER,
        textColor=navy
    )

    cover_detail_style = ParagraphStyle(
        "InventoryCoverDetail",
        parent=styles["ReportSubtitle"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        alignment=TA_CENTER,
        textColor=blue
    )

    summary_header_style = ParagraphStyle(
        "InventorySummaryHeader",
        fontName="Helvetica-Bold",
        fontSize=6.5,
        leading=8,
        textColor=white,
        alignment=TA_CENTER
    )

    summary_cell_style = ParagraphStyle(
        "InventorySummaryCell",
        fontName="Helvetica",
        fontSize=6.5,
        leading=8
    )

    summary_metric_style = ParagraphStyle(
        "InventorySummaryMetric",
        fontName="Helvetica-Bold",
        fontSize=6.5,
        leading=8
    )

    section_cell_style = ParagraphStyle(
        "InventorySectionCell",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=8,
        textColor=navy
    )

    insight_heading_style = ParagraphStyle(
        "InventoryInsightHeading",
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=12,
        textColor=navy,
        spaceBefore=3,
        spaceAfter=3,
        underline=True
    )

    insight_body_style = ParagraphStyle(
        "InventoryInsightBody",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        spaceAfter=3
    )

    reporting_note_style = ParagraphStyle(
        "InventoryReportingNote",
        fontName="Helvetica",
        fontSize=6.8,
        leading=8,
        leftIndent=5
    )

    methodology_header_style = ParagraphStyle(
        "InventoryMethodologyHeader",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=9,
        textColor=white
    )

    methodology_topic_style = ParagraphStyle(
        "InventoryMethodologyTopic",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9
    )

    methodology_body_style = ParagraphStyle(
        "InventoryMethodologyBody",
        fontName="Helvetica",
        fontSize=7.5,
        leading=9
    )

    small_note_style = ParagraphStyle(
        "InventorySmallNote",
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#555555")
    )

    # ---------------------------------------------------------
    # REUSABLE CORE: Formatting helpers
    # ---------------------------------------------------------

    def safe_paragraph(value, style):
        if value is None:
            value = ""

        return Paragraph(
            escape(str(value)).replace("\n", "<br/>"),
            style
        )

    def format_number(value):
        if value is None:
            return ""

        return f"{value:,.0f}"

    def format_currency(value):
        if value is None:
            return ""

        return f"INR {value:,.2f}"

    def format_percentage(value):
        if value is None:
            return ""

        return f"{value:.2f}%"

    def format_wow(metric, value):
        if value is None:
            return ""

        if metric == "Unsellable Inventory %":
            return f"{value:+.2f} pp"

        return f"{value:+.1f}%"

    def format_summary_value(metric, value):
        if value is None:
            return ""

        if metric in (
            "Total Inventory Value",
            "Unsellable Inventory Value"
        ):
            return format_currency(value)

        if metric == "Unsellable Inventory %":
            return format_percentage(value)

        if metric in (
            "Total Inventory Units",
            "Sellable Units",
            "Unsellable Units",
            "Inventory Aged 91–180 Days",
            "Inventory Aged Above 180 Days"
        ):
            return format_number(value)

        return str(value)

    # ---------------------------------------------------------
    # REUSABLE CORE: Cover page
    # ---------------------------------------------------------

    cover_banner = Table(
        [[Paragraph(
            "Weekly Inventory Performance Report",
            cover_banner_title_style
        )]],
        colWidths=[267 * mm],
        rowHeights=[48 * mm]
    )

    cover_banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), navy),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
    ]))

    story.append(Spacer(1, 32 * mm))
    story.append(cover_banner)
    story.append(Spacer(1, 12 * mm))

    story.append(Paragraph(
        "Inventory Position, Ageing, Condition and Replenishment",
        cover_subtitle_style
    ))

    story.append(Spacer(1, 15 * mm))

    story.append(Paragraph(
        escape(business_name),
        cover_detail_style
    ))

    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph(
        escape(reporting_period),
        cover_detail_style
    ))

    story.append(PageBreak())

    # ---------------------------------------------------------
    # CLIENT-SPECIFIC: Executive Summary
    # ---------------------------------------------------------

    summary_ws = wb["Executive Summary"]

    summary_data = []

    for row_index in range(4, 15):
        row = [
            summary_ws.cell(row_index, col).value
            for col in range(1, 10)
        ]

        metric = row[0]

        if metric is None:
            continue

        if row_index == 4:
            formatted_row = [
                safe_paragraph(metric, summary_header_style)
            ]

            for value in row[1:]:
                header_parts = str(value or "").split("\n")

                header_text = "<br/>".join(
                    escape(part.strip())
                    for part in header_parts
                )

                formatted_row.append(
                    Paragraph(
                        header_text,
                        summary_header_style
                    )
                )

            summary_data.append(formatted_row)
            continue

        if row_index in (5, 12):
            formatted_row = [
                safe_paragraph(metric, section_cell_style)
            ] + [
                safe_paragraph("", summary_cell_style)
                for _ in range(8)
            ]

            summary_data.append(formatted_row)
            continue

        formatted_row = [
            safe_paragraph(metric, summary_metric_style)
        ]

        for value in row[1:8]:
            formatted_row.append(
                safe_paragraph(
                    format_summary_value(metric, value),
                    summary_cell_style
                )
            )

        formatted_row.append(
            safe_paragraph(
                format_wow(metric, row[8]),
                summary_cell_style
            )
        )

        summary_data.append(formatted_row)

    summary_table = Table(
        summary_data,
        colWidths=[48 * mm] + [27.3 * mm] * 8,
        repeatRows=1,
        hAlign="LEFT"
    )

    summary_table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("GRID", (0, 0), (-1, -1), 0.35, grid_grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3)
    ]

    for index, row_index in enumerate(range(4, 15)):
        if row_index in (5, 12):
            table_row = index - 3

            summary_table_style.extend([
                ("BACKGROUND", (0, table_row), (-1, table_row), light_blue),
                ("SPAN", (0, table_row), (-1, table_row))
            ])

    summary_table.setStyle(TableStyle(summary_table_style))

    story.append(Paragraph(
        "Inventory Position and Ageing",
        styles["SectionHeading"]
    ))

    story.append(summary_table)
    story.append(Spacer(1, 3 * mm))

    # ---------------------------------------------------------
    # CLIENT-SPECIFIC: Latest Snapshot Indicators
    # ---------------------------------------------------------

    snapshot_date = summary_ws["A18"].value

    story.append(Paragraph(
        "Latest Snapshot Indicators",
        styles["SectionHeading"]
    ))

    if snapshot_date:
        story.append(Paragraph(
            escape(str(snapshot_date)),
            small_note_style
        ))

    latest_data = [[
        safe_paragraph("Metric", summary_header_style),
        safe_paragraph("Latest Snapshot", summary_header_style)
    ]]

    for row_index in (21, 22, 23):
        metric = summary_ws.cell(row_index, 1).value
        value = summary_ws.cell(row_index, 2).value

        if value is None:
            value_text = ""
        elif metric == "Average Stock Cover (Days)":
            value_text = f"{value:,.2f} days"
        else:
            value_text = format_number(value)

        latest_data.append([
            safe_paragraph(metric, summary_metric_style),
            safe_paragraph(value_text, summary_cell_style)
        ])

    latest_table = Table(
        latest_data,
        colWidths=[85 * mm, 55 * mm],
        hAlign="LEFT"
    )

    latest_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("GRID", (0, 0), (-1, -1), 0.35, grid_grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3)
    ]))

    story.append(latest_table)
    story.append(Spacer(1, 2 * mm))

    story.append(Paragraph(
        "These indicators reflect the latest available inventory snapshot only "
        "and are not weekly trends.",
        small_note_style
    ))

    # ---------------------------------------------------------
    # CLIENT-SPECIFIC: Reporting Notes
    # ---------------------------------------------------------

    story.append(Spacer(1, 2 * mm))

    story.append(Paragraph(
        "Reporting Notes",
        styles["SectionHeading"]
    ))

    for row_index in range(29, 34):
        note = summary_ws.cell(row_index, 1).value

        if note:
            note = str(note).lstrip("• ").strip()

            story.append(Paragraph(
                f"- {escape(note)}",
                reporting_note_style
            ))

    story.append(PageBreak())

    # ---------------------------------------------------------
    # CLIENT-SPECIFIC: Business Insights
    # ---------------------------------------------------------

    story.append(Paragraph(
        "Business Insights",
        styles["ReportTitle"]
    ))

    insight_sections = [
        (
            "Inventory Position",
            inventory_position_insights
        ),
        (
            "Inventory Ageing",
            ageing_insights
        ),
        (
            "Inventory Condition",
            condition_insights
        ),
        (
            "Replenishment",
            replenishment_insights
        )
    ]

    for heading, insights in insight_sections:

        story.append(Paragraph(
            escape(heading),
            insight_heading_style
        ))

        if isinstance(insights, str):
            insights = [insights]

        for item in insights:
            story.append(Paragraph(
                escape(str(item)),
                insight_body_style
            ))

        story.append(Spacer(1, 2 * mm))

    story.append(PageBreak())

    # ---------------------------------------------------------
    # REUSABLE CORE: Methodology
    # ---------------------------------------------------------

    methodology_ws = wb["Methodology"]

    methodology_data = []

    for row_index in range(1, methodology_ws.max_row + 1):

        row = [
            methodology_ws.cell(row_index, col).value
            for col in range(1, 4)
        ]

        if not any(value is not None for value in row):
            continue

        formatted_row = []

        for col_index, value in enumerate(row):

            if row_index == 1:
                cell_style = methodology_header_style
            elif col_index == 0:
                cell_style = methodology_topic_style
            else:
                cell_style = methodology_body_style

            formatted_row.append(
                safe_paragraph(value, cell_style)
            )

        methodology_data.append(formatted_row)

    methodology_table = Table(
        methodology_data,
        colWidths=[38 * mm, 105 * mm, 124 * mm],
        repeatRows=1,
        hAlign="LEFT"
    )

    methodology_table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("GRID", (0, 0), (-1, -1), 0.35, grid_grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3)
    ]

    for row_index in range(1, len(methodology_data)):
        if row_index % 2 == 0:
            methodology_table_style.append(
                ("BACKGROUND", (0, row_index), (-1, row_index), light_grey)
            )

    methodology_table.setStyle(
        TableStyle(methodology_table_style)
    )

    story.append(Paragraph(
        "Methodology and Business Definitions",
        styles["ReportTitle"]
    ))

    story.append(Spacer(1, 3 * mm))
    story.append(methodology_table)

    # ---------------------------------------------------------
    # REUSABLE CORE: Cover background and PDF generation
    # ---------------------------------------------------------

    def cover_page_callback(canvas, doc):
        page_width, page_height = landscape(A4)

        canvas.saveState()
        canvas.setFillColor(light_blue)
        canvas.rect(
            0,
            0,
            page_width,
            page_height,
            fill=1,
            stroke=0
        )
        canvas.restoreState()

        page_callback(canvas, doc)

    try:
        document.build(
            story,
            onFirstPage=cover_page_callback,
            onLaterPages=page_callback
        )
    finally:
        wb.close()

    return output_path



def archive_weekly_reports(report_directory, reporting_end_date):
    """
    Archive weekly Excel and PDF reports into Sales
    and Inventory folders using the reporting end date.
    """

    import shutil
    from pathlib import Path

    report_directory = Path(report_directory)

    archive_directory = report_directory / "archive"

    date_suffix = reporting_end_date.strftime("%Y-%m-%d")

    report_files = {
        "Sales": "Sales_Performance_Report",
        "Inventory": "Inventory_Performance_Report"
    }

    archived_files = []

    for report_category, report_name in report_files.items():

        destination_directory = archive_directory / report_category

        destination_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        for extension in ["xlsx", "pdf"]:

            source_file = (
                report_directory
                / f"{report_name}_{date_suffix}.{extension}"
            )

            if not source_file.is_file():
                raise FileNotFoundError(
                    f"Report file not found: {source_file}"
                )

            destination_file = (
                destination_directory / source_file.name
            )

            if destination_file.exists():
                print(f"Already archived; skipping: {destination_file.name}")
                archived_files.append(str(destination_file))
                continue

            shutil.copy2(
                source_file,
                destination_file
            )

            archived_files.append(str(destination_file))

    print(f"Successfully archived {len(archived_files)} reports.")

    return archived_files





def make_week_label(start_date, end_date):
    """Create a readable label for a Sunday-to-Saturday reporting week."""

    start_date = pd.Timestamp(start_date)
    end_date = pd.Timestamp(end_date)

    if start_date.month == end_date.month:
        return (
            f"{start_date.day}–{end_date.day} "
            f"{end_date.strftime('%b %Y')}"
        )

    return (
        f"{start_date.day} {start_date.strftime('%b')}–"
        f"{end_date.day} {end_date.strftime('%b %Y')}"
    )


def build_executive_summary(dataframe, metric_specs, labels):
    """Build a weekly executive summary with week-on-week changes."""

    if len(dataframe) < 2:
        raise ValueError(
            "At least two reporting periods are required "
            "to calculate week-on-week changes."
        )

    result_rows = []

    for metric_label, source_column, change_type in metric_specs:

        values = dataframe[source_column].tolist()

        latest_value = values[-1]
        previous_value = values[-2]

        if pd.isna(latest_value) or pd.isna(previous_value):
            wow_change = "N/A"

        elif change_type == "percentage_points":
            wow_change = latest_value - previous_value

        elif previous_value == 0:
            wow_change = "N/A"

        else:
            wow_change = (
                (latest_value - previous_value)
                / abs(previous_value)
            ) * 100

        result_rows.append({
            "Metric": metric_label,
            **{
                label: value
                for label, value in zip(labels, values)
            },
            "WoW Change": wow_change
        })

    return pd.DataFrame(result_rows)


def build_executive_summary_data(connection, weeks=7):
    """
    Retrieve weekly Sales and Inventory data and prepare
    the data required for both Executive Summary worksheets.
    """

    # Sales, profitability and returns
    sales_weekly_df = connection.execute("""
        SELECT
            s.Order_Week_Start,
            s.Order_Week_End,
            s.Total_Orders,
            s.Delivered_Units,
            s.Gross_Sales,
            s.Recognised_Discounts,
            s.Net_Sales,
            s.Product_Cost,
            s.Gross_Profit,
            s.Gross_Margin_Percentage,
            p.Channel_Selling_Costs,
            p.Marketing_Cost,
            p.Contribution_After_All_Selling_Costs,
            p.Contribution_Percentage,
            r.Returned_Units,
            r.Matured_Cohort_Return_Rate
        FROM Analytics_Weekly_Sales s
        LEFT JOIN Analytics_Weekly_Profitability p
            ON s.Order_Week_Start = p.Order_Week_Start
        LEFT JOIN Analytics_Weekly_Returns r
            ON s.Order_Week_Start = r.Order_Week_Start
        ORDER BY s.Order_Week_Start DESC
        LIMIT ?
    """, [weeks]).df()

    sales_weekly_df = (
        sales_weekly_df
        .sort_values("Order_Week_Start")
        .reset_index(drop=True)
    )

    # Inventory snapshots
    inventory_weekly_df = connection.execute("""
        SELECT *
        FROM Analytics_Weekly_Inventory_Summary
        ORDER BY Snapshot_Date DESC
        LIMIT ?
    """, [weeks]).df()

    inventory_weekly_df = (
        inventory_weekly_df
        .sort_values("Snapshot_Date")
        .reset_index(drop=True)
    )

    # Inventory ageing quantities
    ageing_df = connection.execute("""
        SELECT
            Snapshot_Date,
            SUM(
                CASE WHEN Age_Band = '91-180 Days'
                     THEN Inventory_Units ELSE 0 END
            ) AS Inventory_Aged_91_180_Days,
            SUM(
                CASE WHEN Age_Band = 'Above 180 Days'
                     THEN Inventory_Units ELSE 0 END
            ) AS Inventory_Aged_Above_180_Days
        FROM Analytics_Weekly_Inventory_Ageing
        GROUP BY Snapshot_Date
    """).df()

    inventory_weekly_df = inventory_weekly_df.merge(
        ageing_df,
        on="Snapshot_Date",
        how="left"
    )

    if len(sales_weekly_df) < 2 or len(inventory_weekly_df) < 2:
        raise ValueError(
            "At least two Sales weeks and two Inventory snapshots "
            "are required to prepare the executive summaries."
        )

    # Reporting-period labels
    week_labels = [
        make_week_label(row.Order_Week_Start, row.Order_Week_End)
        for row in sales_weekly_df.itertuples()
    ]

    inventory_week_labels = [
        pd.Timestamp(date).strftime("%d %b %Y")
        for date in inventory_weekly_df["Snapshot_Date"]
    ]

    # Sales metrics
    sales_metric_specs = [
        ("Orders", "Total_Orders", "percentage"),
        ("Delivered Units", "Delivered_Units", "percentage"),
        ("Gross Sales", "Gross_Sales", "percentage"),
        ("Discounts", "Recognised_Discounts", "percentage"),
        ("Net Sales", "Net_Sales", "percentage"),
        ("Product Cost", "Product_Cost", "percentage"),
        ("Gross Profit", "Gross_Profit", "percentage"),
        ("Gross Margin %", "Gross_Margin_Percentage", "percentage_points"),
        ("Channel Selling Costs", "Channel_Selling_Costs", "percentage"),
        ("Marketing Costs", "Marketing_Cost", "percentage"),
        (
            "Contribution After Selling Costs",
            "Contribution_After_All_Selling_Costs",
            "percentage"
        ),
        ("Contribution %", "Contribution_Percentage", "percentage_points"),
        ("Returned Units", "Returned_Units", "percentage"),
        (
            "Matured Return Rate %",
            "Matured_Cohort_Return_Rate",
            "percentage_points"
        )
    ]

    sales_executive_summary = build_executive_summary(
        sales_weekly_df,
        sales_metric_specs,
        week_labels
    )

    # Inventory metrics
    inventory_metric_specs = [
        ("Total Inventory Units", "Total_Inventory_Units", "percentage"),
        ("Total Inventory Value", "Total_Inventory_Value", "percentage"),
        ("Sellable Units", "Sellable_Units", "percentage"),
        ("Unsellable Units", "Unsellable_Units", "percentage"),
        (
            "Unsellable Inventory Value",
            "Unsellable_Inventory_Value",
            "percentage"
        ),
        (
            "Unsellable Inventory %",
            "Unsellable_Units_Percentage",
            "percentage_points"
        ),
        (
            "Inventory Aged 91–180 Days",
            "Inventory_Aged_91_180_Days",
            "percentage"
        ),
        (
            "Inventory Aged Above 180 Days",
            "Inventory_Aged_Above_180_Days",
            "percentage"
        )
    ]

    inventory_executive_summary = build_executive_summary(
        inventory_weekly_df,
        inventory_metric_specs,
        inventory_week_labels
    )

    # Latest replenishment indicators
    latest_replenishment = connection.execute("""
        SELECT
            MAX(Snapshot_Date) AS Snapshot_Date,
            COUNT(DISTINCT SKU_ID) AS Active_SKUs,
            AVG(Stock_Cover_Days) AS Average_Stock_Cover_Days,
            COUNT(DISTINCT CASE
                WHEN Units_Below_Reorder_Level > 0 THEN SKU_ID
            END) AS SKUs_Below_Reorder_Level
        FROM Analytics_SKU_Replenishment
    """).df()

    latest_replenishment_summary = pd.DataFrame({
        "Metric": [
            "Active SKUs",
            "Average Stock Cover (Days)",
            "SKUs Below Reorder Level"
        ],
        "Latest Snapshot": [
            latest_replenishment.loc[0, "Active_SKUs"],
            latest_replenishment.loc[0, "Average_Stock_Cover_Days"],
            latest_replenishment.loc[0, "SKUs_Below_Reorder_Level"]
        ]
    })

    return {
        "sales_weekly_df": sales_weekly_df,
        "inventory_weekly_df": inventory_weekly_df,
        "week_labels": week_labels,
        "inventory_week_labels": inventory_week_labels,
        "sales_executive_summary": sales_executive_summary,
        "inventory_executive_summary": inventory_executive_summary,
        "latest_replenishment": latest_replenishment,
        "latest_replenishment_summary": latest_replenishment_summary
    }

def add_executive_summary_sheet(
    workbook_path,
    summary_df,
    title,
    subtitle,
    summary_type,
    latest_snapshot_df=None,
    latest_snapshot_date=None
):
    """
    Add a formatted Executive Summary as the first worksheet.

    Existing worksheets are preserved. If an Executive Summary
    already exists, it is replaced.
    """

    workbook_path = Path(workbook_path)

    # REUSABLE CORE: Open the existing workbook
    workbook = load_workbook(workbook_path)

    # REUSABLE CORE: Replace an existing summary sheet if present
    if "Executive Summary" in workbook.sheetnames:
        del workbook["Executive Summary"]

    worksheet = workbook.create_sheet(
        "Executive Summary",
        index=0
    )

    # CONFIGURATION: Define worksheet styling
    dark_blue = "1F4E78"
    medium_blue = "D9EAF7"
    light_blue = "EAF2F8"
    white = "FFFFFF"
    grey = "666666"

    thin_grey = Side(
        style="thin",
        color="D9E1F2"
    )

    # CONFIGURATION: Add title and reporting-period description
    last_column = len(summary_df.columns)

    worksheet.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=last_column
    )

    title_cell = worksheet.cell(
        row=1,
        column=1,
        value=title
    )
    title_cell.font = Font(
        bold=True,
        size=16,
        color=white
    )
    title_cell.fill = PatternFill(
        "solid",
        fgColor=dark_blue
    )
    title_cell.alignment = Alignment(
        vertical="center"
    )

    worksheet.row_dimensions[1].height = 30

    worksheet.merge_cells(
        start_row=2,
        start_column=1,
        end_row=2,
        end_column=last_column
    )

    subtitle_cell = worksheet.cell(
        row=2,
        column=1,
        value=subtitle
    )
    subtitle_cell.font = Font(
        italic=True,
        size=10,
        color=grey
    )
    subtitle_cell.alignment = Alignment(
        vertical="center"
    )

    # REUSABLE CORE: Write the main summary table
    header_row = 4

    for column_index, column_name in enumerate(
        summary_df.columns,
        start=1
    ):
        cell = worksheet.cell(
            row=header_row,
            column=column_index,
            value=column_name
        )

        cell.font = Font(
            bold=True,
            color=white
        )
        cell.fill = PatternFill(
            "solid",
            fgColor=dark_blue
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    worksheet.row_dimensions[header_row].height = 32

    # REUSABLE CORE: Write summary values and apply number formats
    for row_index, row_data in enumerate(
        summary_df.itertuples(index=False, name=None),
        start=header_row + 1
    ):

        metric_name = str(row_data[0])

        for column_index, value in enumerate(
            row_data,
            start=1
        ):

            cell = worksheet.cell(
                row=row_index,
                column=column_index,
                value=value
            )

            cell.alignment = Alignment(
                vertical="center"
            )

            if column_index == 1:
                cell.font = Font(bold=True)
                cell.alignment = Alignment(
                    vertical="center",
                    wrap_text=True
                )

            elif isinstance(value, (int, float)):

                # CONFIGURATION: Format financial values in INR
                if any(term in metric_name.lower() for term in [
                    "sales", "discount", "cost", "profit",
                    "value", "contribution"
                ]):
                    cell.number_format = (
                        '₹#,##0.00;[Red]-₹#,##0.00'
                    )

                # CONFIGURATION: Format percentage metrics
                elif "%" in metric_name:
                    cell.number_format = '0.00"%"'

                # CONFIGURATION: Format unit and order counts
                else:
                    cell.number_format = "#,##0"

            # CONFIGURATION: Format WoW change
            if summary_df.columns[column_index - 1] == "WoW Change":

                if isinstance(value, (int, float)):

                    if summary_type == "sales" and metric_name in [
                        "Gross Margin %",
                        "Contribution %",
                        "Matured Return Rate %"
                    ]:
                        cell.number_format = (
                            '+0.00" pp";[Red]-0.00" pp";0.00" pp"'
                        )

                    elif summary_type == "inventory" and metric_name == (
                        "Unsellable Inventory %"
                    ):
                        cell.number_format = (
                            '+0.00" pp";[Red]-0.00" pp";0.00" pp"'
                        )

                    else:
                        cell.number_format = (
                            '+0.00"%";[Red]-0.00"%";0.00"%"'
                        )

                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center"
                )

        # CONFIGURATION: Add subtle row borders
        for cell in worksheet[row_index]:
            cell.border = Border(
                bottom=thin_grey
            )

    # CONFIGURATION: Add filters and freeze the metric column
    last_data_row = header_row + len(summary_df)

    worksheet.auto_filter.ref = (
        f"A{header_row}:"
        f"{get_column_letter(last_column)}{last_data_row}"
    )

    worksheet.freeze_panes = "B5"

    # CONFIGURATION: Add latest-snapshot indicators to inventory summary
    if latest_snapshot_df is not None:

        section_row = last_data_row + 3

        worksheet.merge_cells(
            start_row=section_row,
            start_column=1,
            end_row=section_row,
            end_column=2
        )

        section_cell = worksheet.cell(
            row=section_row,
            column=1,
            value="Latest Snapshot Indicators"
        )

        section_cell.font = Font(
            bold=True,
            color=white
        )
        section_cell.fill = PatternFill(
            "solid",
            fgColor=dark_blue
        )

        worksheet.cell(
            row=section_row + 1,
            column=1,
            value=f"Snapshot Date: {latest_snapshot_date}"
        ).font = Font(
            italic=True,
            color=grey
        )

        for column_index, column_name in enumerate(
            latest_snapshot_df.columns,
            start=1
        ):
            cell = worksheet.cell(
                row=section_row + 2,
                column=column_index,
                value=column_name
            )
            cell.font = Font(
                bold=True,
                color=white
            )
            cell.fill = PatternFill(
                "solid",
                fgColor=dark_blue
            )
            cell.alignment = Alignment(
                horizontal="center"
            )

        for row_index, row_data in enumerate(
            latest_snapshot_df.itertuples(index=False, name=None),
            start=section_row + 3
        ):

            for column_index, value in enumerate(
                row_data,
                start=1
            ):
                cell = worksheet.cell(
                    row=row_index,
                    column=column_index,
                    value=value
                )

                if column_index == 1:
                    cell.font = Font(bold=True)

                elif isinstance(value, (int, float)):
                    if "Cover" in str(row_data[0]):
                        cell.number_format = "#,##0.0"
                    else:
                        cell.number_format = "#,##0"

        # CONFIGURATION: Add explanation for snapshot-only indicators
        note_row = section_row + 3 + len(latest_snapshot_df) + 1

        worksheet.merge_cells(
            start_row=note_row,
            start_column=1,
            end_row=note_row,
            end_column=2
        )

        note_cell = worksheet.cell(
            row=note_row,
            column=1,
            value=(
                "These indicators reflect the latest available inventory "
                "snapshot only and are not weekly trends."
            )
        )
        note_cell.font = Font(
            italic=True,
            size=9,
            color=grey
        )
        note_cell.alignment = Alignment(
            wrap_text=True
        )

    # CONFIGURATION: Add report-specific methodology notes
    note_start_row = worksheet.max_row + 3

    if summary_type == "sales":
        notes = [
            "Reporting weeks run Sunday to Saturday.",
            "Sales are recognised using delivered quantities. Pending and cancelled quantities are excluded.",
            "Returns and matured return rates are grouped by the original order week.",
            "Matured return rate includes only sales cohorts that have completed the seven-day return window.",
            "Contribution after selling costs is not net profit; it excludes business overheads, salaries, rent and taxes."
        ]

    else:
        notes = [
            "Inventory figures represent weekly closing snapshots.",
            "Unsellable inventory includes damaged, defective and quality-hold stock.",
            "Inventory ageing is based on the original batch receipt date; returned stock ageing starts from its return movement date.",
            "Ageing quantities include all stock conditions, not only sellable inventory.",
            "Stock cover and replenishment indicators are based on the latest available snapshot and recent delivered sales demand."
        ]

    worksheet.merge_cells(
        start_row=note_start_row,
        start_column=1,
        end_row=note_start_row,
        end_column=last_column
    )

    notes_heading = worksheet.cell(
        row=note_start_row,
        column=1,
        value="Reporting Notes"
    )
    notes_heading.font = Font(
        bold=True,
        color=dark_blue
    )

    for offset, note in enumerate(notes, start=1):
        row_number = note_start_row + offset

        worksheet.merge_cells(
            start_row=row_number,
            start_column=1,
            end_row=row_number,
            end_column=last_column
        )

        note_cell = worksheet.cell(
            row=row_number,
            column=1,
            value=f"• {note}"
        )
        note_cell.font = Font(
            size=9,
            color=grey
        )
        note_cell.alignment = Alignment(
            wrap_text=True,
            vertical="center"
        )

    # CONFIGURATION: Set practical column widths
    worksheet.column_dimensions["A"].width = 34

    for column_index in range(2, last_column + 1):
        worksheet.column_dimensions[
            get_column_letter(column_index)
        ].width = 18

    worksheet.sheet_view.showGridLines = False

    # REUSABLE CORE: Save the updated workbook
    workbook.save(workbook_path)
    workbook.close()

    return workbook_path



# ---------------------------------------------------------------------------
# Excel workbook generation and executive-summary formatting
# ---------------------------------------------------------------------------

from openpyxl import load_workbook
from openpyxl.styles import Border, Side
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries


SALES_TABLE_TO_SHEET = {
    "Analytics_Weekly_Performance_Comparison": "Weekly Overview",
    "Analytics_Weekly_Sales": "Weekly Sales",
    "Analytics_Subcategory_Performance": "Subcategory",
    "Analytics_Weekly_Channel_Comparison": "Channel Performance",
    "Analytics_Weekly_Product_Comparison": "Product Performance",
    "Analytics_Weekly_Discounts": "Discounts",
    "Analytics_Weekly_Returns": "Returns",
    "Analytics_Weekly_Profitability": "Profitability",
}

INVENTORY_TABLE_TO_SHEET = {
    "Analytics_Weekly_Inventory_Summary": "Inventory Overview",
    "Analytics_Weekly_Inventory_By_Subcategory": "By Subcategory",
    "Analytics_Weekly_Inventory_Condition": "Inventory Condition",
    "Analytics_Weekly_Inventory_Ageing": "Inventory Ageing",
    "Analytics_Weekly_Inventory_Movements": "Inventory Movements",
    "Analytics_SKU_Replenishment": "Replenishment",
}

SALES_METHODOLOGY = pd.DataFrame([{'Area': 'Reporting Period', 'Calculation / Rule': 'Weekly reporting from Sunday to Saturday.', 'Notes and Limitations': 'Weekly comparisons use the latest completed reporting week against the previous week.'}, {'Area': 'Sales Recognition', 'Calculation / Rule': 'Sales are recognised only for quantities delivered to customers.', 'Notes and Limitations': 'Pending and cancelled quantities are excluded. Partially delivered orders include only the delivered quantity.'}, {'Area': 'Gross Sales', 'Calculation / Rule': 'Delivered quantity multiplied by selling price before discounts.', 'Notes and Limitations': 'Undelivered quantities are excluded.'}, {'Area': 'Discounts', 'Calculation / Rule': 'Order-line discounts are allocated in proportion to delivered quantity.', 'Notes and Limitations': 'The calculation does not attribute discounts to individual marketing campaigns.'}, {'Area': 'Net Sales', 'Calculation / Rule': 'Gross sales minus allocated discounts on delivered quantities.', 'Notes and Limitations': 'Sales are assigned to the original order week.'}, {'Area': 'Product Cost', 'Calculation / Rule': 'Delivered quantity multiplied by unit purchase cost.', 'Notes and Limitations': 'Uses the purchase cost recorded in the sales data; separate historical cost tracking is not available.'}, {'Area': 'Gross Profit', 'Calculation / Rule': 'Net sales minus product cost.', 'Notes and Limitations': 'Does not include selling expenses or general business overheads.'}, {'Area': 'Gross Margin', 'Calculation / Rule': 'Gross profit divided by net sales, multiplied by 100.', 'Notes and Limitations': 'Expressed as a percentage of net sales.'}, {'Area': 'Channel Selling Costs', 'Calculation / Rule': 'Includes applicable channel commission, fulfilment, shipping, payment gateway and other recorded selling costs.', 'Notes and Limitations': 'Order-level costs are allocated across order lines. Undelivered lines carry zero recognised selling costs.'}, {'Area': 'Marketing Costs', 'Calculation / Rule': 'Marketing expenses are included at channel and weekly level.', 'Notes and Limitations': 'Shared marketing costs are not used. Costs without platform-specific attribution are assigned to Own Website. Campaign-level product attribution is unavailable.'}, {'Area': 'Contribution After Selling Costs', 'Calculation / Rule': 'Gross profit minus channel selling costs and marketing costs.', 'Notes and Limitations': 'This is not net profit. Salaries, rent, taxes and other general overheads are excluded.'}, {'Area': 'Returns', 'Calculation / Rule': 'Return activity is tracked by original order week.', 'Notes and Limitations': 'Return requests are allowed within 7 days after delivery. Return rate uses only delivered quantities from sales lines that have completed the 7-day maturity period.'}, {'Area': 'Return Rate', 'Calculation / Rule': 'Returned units from matured sales lines divided by delivered units from matured sales lines, multiplied by 100.', 'Notes and Limitations': 'Returns from sales lines that have not yet completed the 7-day period are excluded from the rate.'}, {'Area': 'Weekly Comparisons', 'Calculation / Rule': 'Percentage change compares the latest week with the previous week.', 'Notes and Limitations': "Percentage change is not calculated where the previous week's value is zero."}, {'Area': 'Product Performance', 'Calculation / Rule': 'Product results are reported by SKU and week.', 'Notes and Limitations': 'Marketing expenses are not allocated to individual products, so product contribution is before marketing costs.'}])
INVENTORY_METHODOLOGY = pd.DataFrame([{'Area': 'Reporting Period', 'Calculation / Rule': 'Weekly inventory reporting based on Sunday-to-Saturday periods.', 'Notes and Limitations': 'Inventory position is based on the available weekly closing snapshots.'}, {'Area': 'Inventory Units', 'Calculation / Rule': 'Total inventory units include sellable and unsellable stock.', 'Notes and Limitations': 'The report includes active and discontinued products unless a worksheet specifically focuses on active products.'}, {'Area': 'Sellable Inventory', 'Calculation / Rule': 'Stock classified as available for sale.', 'Notes and Limitations': 'Reserved, damaged, defective and quality-hold stock is excluded.'}, {'Area': 'Unsellable Inventory', 'Calculation / Rule': 'Stock classified as damaged, defective or quality hold.', 'Notes and Limitations': 'These conditions are shown separately in the Inventory Condition worksheet.'}, {'Area': 'Inventory Valuation', 'Calculation / Rule': 'Inventory units multiplied by recorded unit purchase cost.', 'Notes and Limitations': 'Values represent estimated purchase cost, not selling price or potential revenue.'}, {'Area': 'Inventory Condition', 'Calculation / Rule': 'Inventory is grouped by its recorded stock condition.', 'Notes and Limitations': 'The demo data includes Damaged, Defective and Quality Hold conditions.'}, {'Area': 'Inventory Ageing', 'Calculation / Rule': 'Age is calculated from the original batch receipt date to the reporting date.', 'Notes and Limitations': 'Returned stock uses its return movement date. Batches without a reliable receipt date are classified as Age Unknown.'}, {'Area': 'Ageing Groups', 'Calculation / Rule': '0–30 days, 31–60 days, 61–90 days, 91–180 days and above 180 days.', 'Notes and Limitations': 'Ageing is based on batch age, not the date of the latest stock movement.'}, {'Area': 'Inventory Movements', 'Calculation / Rule': 'Receipts and returns increase stock; sales, write-offs and stock reductions decrease stock.', 'Notes and Limitations': 'Adjustments can increase or decrease stock. Movement quantities are reported in units, not monetary value.'}, {'Area': 'Inventory Reconciliation', 'Calculation / Rule': 'Opening inventory plus recorded movements equals closing inventory.', 'Notes and Limitations': 'Reconciliation is based on the available movement and snapshot records.'}, {'Area': 'Stock Cover', 'Calculation / Rule': 'Sellable inventory divided by average daily delivered sales over the latest 63 days.', 'Notes and Limitations': 'Stock cover is an estimate based on recent sales and does not account for future demand changes.'}, {'Area': 'Average Daily Demand', 'Calculation / Rule': 'Delivered units over the latest 63 days divided by 63.', 'Notes and Limitations': 'Products with no recent sales have no calculable stock cover.'}, {'Area': 'Reorder Level', 'Calculation / Rule': 'Average daily demand multiplied by supplier lead time, plus safety stock.', 'Notes and Limitations': 'Lead time and safety stock are based on the configured replenishment settings.'}, {'Area': 'Replenishment Status', 'Calculation / Rule': 'Compares stock cover and available sellable units against replenishment settings.', 'Notes and Limitations': 'The report covers active SKUs only. Minimum order quantity is illustrative and should be confirmed with suppliers.'}, {'Area': 'Weekly Inventory Snapshots', 'Calculation / Rule': 'Inventory positions are captured at weekly closing dates.', 'Notes and Limitations': 'Stockouts occurring and resolving between snapshots may not be visible.'}, {'Area': 'Demo Data', 'Calculation / Rule': 'Inventory and sales records are synthetic data created for this demonstration.', 'Notes and Limitations': 'The results illustrate the reporting framework and should not be treated as actual business performance.'}])


def add_methodology_sheet(workbook_path, methodology_df):
    """Add the formatted Methodology worksheet without changing other sheets."""
    workbook_path = Path(workbook_path)
    workbook = load_workbook(workbook_path)

    if "Methodology" in workbook.sheetnames:
        del workbook["Methodology"]

    worksheet = workbook.create_sheet("Methodology")
    for row in methodology_df.itertuples(index=False, name=None):
        worksheet.append(row)

    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(fill_type="solid", fgColor="1F4E78")
        cell.alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    worksheet.row_dimensions[1].height = 30
    worksheet.column_dimensions["A"].width = 32
    worksheet.column_dimensions["B"].width = 65
    worksheet.column_dimensions["C"].width = 75

    for row in worksheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    workbook.move_sheet(worksheet, offset=-workbook.index(worksheet))
    workbook.save(workbook_path)
    workbook.close()
    return workbook_path


def _add_outer_border(worksheet, min_row, max_row, min_col, max_col):
    side = Side(style="thick", color="1F1F1F")
    for row in range(min_row, max_row + 1):
        for col in range(min_col, max_col + 1):
            cell = worksheet.cell(row=row, column=col)
            old = cell.border
            cell.border = Border(
                left=side if col == min_col else old.left,
                right=side if col == max_col else old.right,
                top=side if row == min_row else old.top,
                bottom=side if row == max_row else old.bottom,
                diagonal=old.diagonal,
                diagonal_direction=old.diagonal_direction,
                diagonalUp=old.diagonalUp,
                diagonalDown=old.diagonalDown,
                outline=old.outline,
                vertical=old.vertical,
                horizontal=old.horizontal,
            )


def format_executive_summary(workbook_path, report_type, periods):
    """Apply week labels, section headings, movement colours and borders."""
    workbook = load_workbook(workbook_path)
    worksheet = workbook["Executive Summary"]

    # Preserve merged ranges while section rows are inserted. openpyxl does not
    # automatically move merged ranges when insert_rows() is used.
    original_merged_ranges = list(worksheet.merged_cells.ranges)
    for merged_range in original_merged_ranges:
        worksheet.unmerge_cells(str(merged_range))

    inserted_rows = []

    higher_is_better = {
        "Orders", "Delivered Units", "Gross Sales", "Net Sales",
        "Gross Profit", "Gross Margin %",
        "Contribution After Selling Costs", "Contribution %",
    }
    lower_is_better_sales = {
        "Discounts", "Product Cost", "Channel Selling Costs",
        "Returned Units", "Matured Return Rate %",
    }
    lower_is_better_inventory = {
        "Unsellable Units", "Unsellable Inventory Value",
        "Unsellable Inventory %", "Inventory Aged 91–180 Days",
        "Inventory Aged Above 180 Days",
    }

    # Add week numbers and reporting dates to the seven period headings.
    for col, period in enumerate(periods, start=2):
        start = pd.Timestamp(period["start"])
        end = pd.Timestamp(period["end"])
        week_number = start.strftime("%U")
        if report_type == "sales":
            date_label = make_week_label(start, end)
        else:
            date_label = end.strftime("%d %b %Y")
        cell = worksheet.cell(row=4, column=col)
        cell.value = f"Week {week_number}\n{date_label}"
        cell.alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )
    worksheet.row_dimensions[4].height = 42

    # Remove the section headers first if this function is rerun.
    section_names = {
        "Orders & Sales", "Costs & Profitability", "Returns",
        "Inventory Position", "Inventory Ageing", "Replenishment",
    }
    for row in range(worksheet.max_row, 4, -1):
        if worksheet.cell(row, 1).value in section_names:
            worksheet.delete_rows(row)

    sections = (
        [
            ("Orders & Sales", "Orders"),
            ("Costs & Profitability", "Product Cost"),
            ("Returns", "Returned Units"),
        ]
        if report_type == "sales"
        else [
            ("Inventory Position", "Total Inventory Units"),
            ("Inventory Ageing", "Inventory Aged 91–180 Days"),
            ("Replenishment", "Active SKUs"),
        ]
    )

    for section_name, first_metric in reversed(sections):
        target_row = next(
            (
                row for row in range(5, worksheet.max_row + 1)
                if worksheet.cell(row, 1).value == first_metric
            ),
            None,
        )
        if target_row is not None:
            worksheet.insert_rows(target_row)
            inserted_rows.append(target_row)
            for col in range(1, 10):
                cell = worksheet.cell(target_row, col)
                cell.fill = PatternFill("solid", fgColor="D9EAF7")
                cell.font = Font(bold=True, color="1F1F1F", size=10)
                cell.alignment = Alignment(
                    horizontal="left", vertical="center"
                )
            worksheet.cell(target_row, 1).value = section_name
            worksheet.row_dimensions[target_row].height = 22

    # Restore merged ranges at their shifted positions after inserting headings.
    for merged_range in original_merged_ranges:
        min_col, min_row, max_col, max_row = range_boundaries(str(merged_range))
        row_shift = sum(1 for inserted_row in inserted_rows if inserted_row <= min_row)
        end_row_shift = sum(1 for inserted_row in inserted_rows if inserted_row <= max_row)
        worksheet.merge_cells(
            start_row=min_row + row_shift,
            start_column=min_col,
            end_row=max_row + end_row_shift,
            end_column=max_col,
        )

    # Colour week-on-week movements only where direction has a clear meaning.
    for row in range(5, worksheet.max_row + 1):
        metric = worksheet.cell(row, 1).value
        cell = worksheet.cell(row, 9)
        value = cell.value
        if not isinstance(value, (int, float)) or value == 0:
            continue
        if report_type == "sales":
            if metric in higher_is_better:
                favorable = value > 0
            elif metric in lower_is_better_sales:
                favorable = value < 0
            else:
                continue
        else:
            if metric in lower_is_better_inventory:
                favorable = value < 0
            else:
                continue
        cell.fill = PatternFill(
            "solid", fgColor="C6EFCE" if favorable else "FFC7CE"
        )

    # Keep the report title and table aligned and visually separated.
    worksheet["A1"].alignment = Alignment(
        horizontal="center", vertical="center", wrap_text=True
    )
    worksheet.sheet_view.showGridLines = False
    _add_outer_border(worksheet, 1, worksheet.max_row, 1, 9)

    # Separate outline around the core metrics table.
    table_end_marker = (
        "Latest Snapshot Indicators"
        if report_type == "inventory"
        else "Reporting Notes"
    )
    marker_rows = [
        row for row in range(5, worksheet.max_row + 1)
        if worksheet.cell(row, 1).value == table_end_marker
    ]
    last_metric_row = (marker_rows[0] - 1) if marker_rows else worksheet.max_row
    _add_outer_border(worksheet, 4, last_metric_row, 1, 9)
    if report_type == "inventory":
        _add_outer_border(worksheet, 4, last_metric_row, 9, 9)

    # Keep the Matured Return Rate WoW value centred.
    if report_type == "sales":
        for row in range(5, worksheet.max_row + 1):
            if worksheet.cell(row, 1).value == "Matured Return Rate %":
                worksheet.cell(row, 9).alignment = Alignment(
                    horizontal="center", vertical="center"
                )
                break

    workbook.save(workbook_path)
    workbook.close()
    return Path(workbook_path)


def apply_return_rate_reporting_lag(summary_df, lag_weeks=2):
    """
    Mark the latest configured number of weeks as '2-Week Lag'.

    The week-on-week comparison uses the two most recent periods that
    have matured return rates. No weekly return-rate values are hardcoded.
    """
    if lag_weeks < 0:
        raise ValueError("lag_weeks cannot be negative.")

    result = summary_df.copy()
    row_mask = result["Metric"].eq("Matured Return Rate %")
    if not row_mask.any():
        raise ValueError("Matured Return Rate % metric is missing.")

    metric_columns = list(result.columns[1:-1])
    row_index = result.index[row_mask][0]
    # These columns contain numbers and the text lag marker.
    result[metric_columns] = result[metric_columns].astype(object)
    values = result.loc[row_index, metric_columns].tolist()

    mature_count = max(0, len(values) - lag_weeks)
    for index in range(mature_count, len(values)):
        result.at[row_index, metric_columns[index]] = "2-Week Lag"

    if mature_count >= 2:
        latest = values[mature_count - 1]
        previous = values[mature_count - 2]
        if pd.notna(latest) and pd.notna(previous):
            wow = float(latest) - float(previous)
        else:
            wow = "N/A"
    else:
        wow = "N/A"

    result.at[row_index, "WoW Change"] = wow
    return result


# Retain the original data-retrieval logic and apply the reporting lag dynamically.
_build_executive_summary_data_without_lag = build_executive_summary_data


def build_executive_summary_data(connection, weeks=7, return_rate_lag_weeks=2):
    data = _build_executive_summary_data_without_lag(connection, weeks=weeks)
    data["sales_executive_summary"] = apply_return_rate_reporting_lag(
        data["sales_executive_summary"],
        lag_weeks=return_rate_lag_weeks,
    )
    return data


def build_weekly_excel_reports(
    connection,
    sales_output_path,
    inventory_output_path,
    weeks=7,
    return_rate_lag_weeks=2,
):
    """
    Build both complete Excel reports from the analytics tables.

    Returns a dictionary containing the two report paths and summary data.
    """
    sales_path = export_tables_to_excel(
        connection, SALES_TABLE_TO_SHEET, Path(sales_output_path)
    )
    inventory_path = export_tables_to_excel(
        connection, INVENTORY_TABLE_TO_SHEET, Path(inventory_output_path)
    )

    data = build_executive_summary_data(
        connection,
        weeks=weeks,
        return_rate_lag_weeks=return_rate_lag_weeks,
    )

    sales_periods = [
        {"start": row.Order_Week_Start, "end": row.Order_Week_End}
        for row in data["sales_weekly_df"].itertuples()
    ]
    inventory_periods = [
        {
            "start": pd.Timestamp(date) - pd.Timedelta(days=6),
            "end": date,
        }
        for date in data["inventory_weekly_df"]["Snapshot_Date"]
    ]

    if len(sales_periods) != weeks or len(inventory_periods) != weeks:
        raise ValueError(
            f"Expected {weeks} periods in each report; found "
            f"{len(sales_periods)} sales weeks and "
            f"{len(inventory_periods)} inventory snapshots."
        )

    add_methodology_sheet(sales_path, SALES_METHODOLOGY)
    add_methodology_sheet(inventory_path, INVENTORY_METHODOLOGY)

    latest_snapshot_date = pd.Timestamp(
        data["latest_replenishment"].loc[0, "Snapshot_Date"]
    ).strftime("%d %b %Y")

    add_executive_summary_sheet(
        workbook_path=sales_path,
        summary_df=data["sales_executive_summary"],
        title="Weekly Sales Performance – Executive Summary",
        subtitle=(
            f"{weeks} complete reporting weeks | "
            f"{sales_periods[0]['start']:%d %b} – "
            f"{sales_periods[-1]['end']:%d %b %Y}"
        ),
        summary_type="sales",
    )

    add_executive_summary_sheet(
        workbook_path=inventory_path,
        summary_df=data["inventory_executive_summary"],
        title="Weekly Inventory Performance – Executive Summary",
        subtitle=(
            f"{weeks} latest weekly inventory snapshots | "
            f"{inventory_periods[0]['end']:%d %b} – "
            f"{inventory_periods[-1]['end']:%d %b %Y}"
        ),
        summary_type="inventory",
        latest_snapshot_df=data["latest_replenishment_summary"],
        latest_snapshot_date=latest_snapshot_date,
    )

    # Add the return-rate lag explanation to the Sales methodology sheet.
    workbook = load_workbook(sales_path)
    method_ws = workbook["Methodology"]
    method_ws.append([
        "Return Rate Reporting Lag",
        (
            "The matured return rate is reported with a two-week lag "
            "to allow the return window to close and returns to be recorded."
        ),
        (
            "The latest two sales weeks are marked as '2-Week Lag'. "
            "Week-on-week change compares the two latest weeks with "
            "matured return rates."
        ),
    ])
    for cell in method_ws[method_ws.max_row]:
        cell.alignment = Alignment(vertical="top", wrap_text=True)
    method_ws.row_dimensions[method_ws.max_row].height = 48
    workbook.save(sales_path)
    workbook.close()

    format_executive_summary(sales_path, "sales", sales_periods)
    format_executive_summary(inventory_path, "inventory", inventory_periods)

    return {
        "sales_report_path": sales_path,
        "inventory_report_path": inventory_path,
        **data,
    }
