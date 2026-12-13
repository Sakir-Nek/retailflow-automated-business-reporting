
from pathlib import Path
from datetime import date
import json
import logging
from functools import wraps

from retailflow import (
    config,
    processing,
    validation,
    analytics,
    insights,
    reporting,
    google_drive,
    gmail,
)


def _read_table(con, table_name):
    return con.execute(
        f'SELECT * FROM "{table_name}"'
    ).df()

def log_workflow_execution(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        project_directory = Path(__file__).resolve().parents[2]
        log_directory = project_directory / "logs"
        log_directory.mkdir(parents=True, exist_ok=True)

        logger = logging.getLogger("retailflow.workflow")
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.FileHandler(
                log_directory / "workflow.log",
                encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s"
            ))
            logger.addHandler(handler)

        logger.info("Weekly reporting workflow started.")

        try:
            result = func(*args, **kwargs)
            logger.info("Weekly reporting workflow completed successfully.")
            return result

        except Exception:
            logger.exception("Weekly reporting workflow failed.")
            raise

    return wrapper

@log_workflow_execution

def run_reporting_workflow(
    con,
    client_config_dir,
    raw_dir,
    report_dir,
    reporting_cutoff_date,
    business_name,
    weeks=7,
    return_rate_lag_weeks=2,
    return_window_days=7,
    demand_lookback_days=63,
    email_approved=False
):
    """
    Run the complete weekly reporting process for one client.

    Loads and validates source data, builds analytics and insights,
    generates reports, archives them, and handles configured delivery.
    """

    client_config_dir = Path(client_config_dir)
    raw_dir = Path(raw_dir)
    report_dir = Path(report_dir)

    report_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load client processing settings.
    processing_settings = config.load_client_config(
        client_config_dir, "processing_settings.json"
    )

    required_files = processing_settings["required_files"]
    type_rules = processing_settings.get("type_conversion_rules", {})

    # 2. Check required files and load raw data.
    missing_files = validation.check_required_files(
        raw_dir, required_files
    )

    if missing_files:
        raise FileNotFoundError(
            f"Required files are missing: {missing_files}"
        )

    loaded_rows = processing.load_raw_tables(
        con, raw_dir, required_files
    )

    # 2A. Validate source data before creating processed and analytics tables.
    validation_settings_path = client_config_dir / "validation_settings.json"
    if validation_settings_path.is_file():
        validation_summary = validation.validate_input_tables(
            con, validation_settings_path
        )
        print("Input validation passed:", validation_summary)
    else:
        raise FileNotFoundError(
            f"Validation settings file not found: {validation_settings_path}"
        )

    # 3. Create processed tables for every source table.
    processed_rows = {}

    for filename in required_files:
        source_table = Path(filename).stem
        target_table = f"Processed_{source_table}"

        column_types = type_rules.get(source_table, {})

        processing.create_typed_table(
            con,
            source_table,
            target_table,
            column_types,
        )

        processed_rows[target_table] = con.execute(
            f'SELECT COUNT(*) FROM "{target_table}"'
        ).fetchone()[0]

    # 4. Build analytics tables.
    created_tables = analytics.build_analytics_tables(
        con=con,
        reporting_cutoff_date=reporting_cutoff_date,
        return_window_days=return_window_days,
        demand_lookback_days=demand_lookback_days,
    )

    # 5. Load insight settings and prepare report data.
    insight_settings = insights.load_insight_settings(
        client_config_dir / "insight_settings.json"
    )

    weekly_sales = _read_table(con, "Analytics_Weekly_Sales")
    weekly_comparison = _read_table(
        con, "Analytics_Weekly_Performance_Comparison"
    )
    channel_comparison = _read_table(
        con, "Analytics_Weekly_Channel_Comparison"
    )
    discounts = _read_table(con, "Analytics_Weekly_Discounts")
    returns = _read_table(con, "Analytics_Weekly_Returns")

    inventory_summary = _read_table(
        con, "Analytics_Weekly_Inventory_Summary"
    )
    inventory_ageing = _read_table(
        con, "Analytics_Weekly_Inventory_Ageing"
    )
    inventory_condition = _read_table(
        con, "Analytics_Weekly_Inventory_Condition"
    )
    replenishment = _read_table(con, "Analytics_SKU_Replenishment")

    # 6. Generate business insights.
    sales_insights = insights.generate_core_sales_insights(
        weekly_sales, weekly_comparison, insight_settings
    )
    channel_insights = insights.generate_channel_insights(
        channel_comparison, insight_settings
    )
    discount_insights = insights.generate_discount_insights(
        discounts, insight_settings
    )
    returns_insights = insights.generate_returns_insights(
        returns, insight_settings
    )

    inventory_position_insights = (
        insights.generate_inventory_position_insights(
            inventory_summary, insight_settings
        )
    )
    ageing_insights = insights.generate_inventory_ageing_insights(
        inventory_ageing, insight_settings
    )
    condition_insights = insights.generate_inventory_condition_insights(
        inventory_condition, insight_settings
    )
    replenishment_insights = insights.generate_replenishment_insights(
        replenishment
    )

    # 7. Determine the latest reporting week.
    latest_week = weekly_sales.sort_values(
        "Order_Week_End"
    ).iloc[-1]

    week_start = latest_week["Order_Week_Start"]
    week_end = latest_week["Order_Week_End"]

    if hasattr(week_start, "date"):
        week_start = week_start.date()
    if hasattr(week_end, "date"):
        week_end = week_end.date()

    reporting_period = reporting.make_week_label(
        week_start, week_end
    )

    report_date = str(week_end)

    # 8. Generate Excel reports.
    sales_excel_path = (
        report_dir / f"Sales_Performance_Report_{report_date}.xlsx"
    )
    inventory_excel_path = (
        report_dir / f"Inventory_Performance_Report_{report_date}.xlsx"
    )

    reporting.build_weekly_excel_reports(
        connection=con,
        sales_output_path=sales_excel_path,
        inventory_output_path=inventory_excel_path,
        weeks=weeks,
        return_rate_lag_weeks=return_rate_lag_weeks,
    )

    # 9. Generate PDF reports.
    sales_pdf_path = (
        report_dir / f"Sales_Performance_Report_{report_date}.pdf"
    )
    inventory_pdf_path = (
        report_dir / f"Inventory_Performance_Report_{report_date}.pdf"
    )

    reporting.generate_sales_performance_pdf(
        sales_excel_path,
        sales_pdf_path,
        business_name,
        reporting_period,
        sales_insights,
        channel_insights,
        discount_insights,
        returns_insights,
    )

    reporting.generate_inventory_performance_pdf(
        inventory_excel_path,
        inventory_pdf_path,
        business_name,
        reporting_period,
        inventory_position_insights,
        ageing_insights,
        condition_insights,
        replenishment_insights,
    )

    # 10. Archive generated reports.
    archived_files = reporting.archive_weekly_reports(
        report_directory=report_dir,
        reporting_end_date=week_end,
    )

    # 11. Upload reports to Google Drive.
    delivery_settings = config.load_client_config(
        client_config_dir, "delivery_settings.json"
    )

    drive_settings = delivery_settings["google_drive"]
    drive_uploads = []

    if drive_settings.get("enabled", False):

        for report_path in [sales_excel_path, sales_pdf_path]:
            drive_uploads.append(
                google_drive.upload_report_to_drive(
                    report_path,
                    drive_settings["sales_folder_id"],
                )
            )

        for report_path in [inventory_excel_path, inventory_pdf_path]:
            drive_uploads.append(
                google_drive.upload_report_to_drive(
                    report_path,
                    drive_settings["inventory_folder_id"],
                )
            )

    # 12. Send reports by email only when explicitly approved.
    email_settings = delivery_settings["email"]
    email_deliveries = []

    if email_settings.get("enabled", False):

        if email_approved:

            if email_settings.get("sales_recipients"):
                email_deliveries.append(
                    gmail.send_email_with_attachments(
                        recipients=email_settings["sales_recipients"],
                        subject=f"Weekly Sales Performance Report - {week_end}",
                        body=f"Please find attached the weekly Sales Performance Report for the week ending {week_end}.",
                        attachment_paths=[sales_excel_path, sales_pdf_path],
                        approved=True,
                    )
                )

            if email_settings.get("inventory_recipients"):
                email_deliveries.append(
                    gmail.send_email_with_attachments(
                        recipients=email_settings["inventory_recipients"],
                        subject=f"Weekly Inventory Performance Report - {week_end}",
                        body=f"Please find attached the weekly Inventory Performance Report for the week ending {week_end}.",
                        attachment_paths=[inventory_excel_path, inventory_pdf_path],
                        approved=True,
                    )
                )    

    return {
        "reporting_period": reporting_period,
        "loaded_rows": loaded_rows,
        "processed_rows": processed_rows,
        "analytics_tables_created": created_tables,
        "sales_excel_path": sales_excel_path,
        "inventory_excel_path": inventory_excel_path,
        "sales_pdf_path": sales_pdf_path,
        "inventory_pdf_path": inventory_pdf_path,
        "archived_files": archived_files,
        "drive_uploads": drive_uploads,
        "email_deliveries": email_deliveries,
    }
