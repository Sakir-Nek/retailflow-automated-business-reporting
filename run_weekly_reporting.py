
import sys
from pathlib import Path
from datetime import date

import duckdb


# 1. Define project paths.
PROJECT_ROOT = Path(__file__).resolve().parent

sys.path.insert(0, str(PROJECT_ROOT / "src"))

DATABASE_PATH = PROJECT_ROOT / "database" / "retailflow_demo.duckdb"

CLIENT_CONFIG_DIR = PROJECT_ROOT / "config" / "demo_client"
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "demo_client"
REPORT_DIR = PROJECT_ROOT / "reports" / "demo_client"

BUSINESS_NAME = "Demo Beauty Retailer"


# 2. Run the weekly reporting workflow.
def main():

    from retailflow.workflow import run_reporting_workflow

    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            f"Database not found: {DATABASE_PATH}"
        )

    con = duckdb.connect(str(DATABASE_PATH))

    try:
        result = run_reporting_workflow(
            con=con,
            client_config_dir=CLIENT_CONFIG_DIR,
            raw_dir=RAW_DIR,
            report_dir=REPORT_DIR,
            reporting_cutoff_date=date.today(),
            business_name=BUSINESS_NAME,
            email_approved=False,
        )

        print("\nWeekly reporting completed.")
        print("Sales Excel:", result["sales_excel_path"])
        print("Inventory Excel:", result["inventory_excel_path"])
        print("Sales PDF:", result["sales_pdf_path"])
        print("Inventory PDF:", result["inventory_pdf_path"])
        print("Archived reports:", result["archived_files"])
        print("Google Drive uploads:", result["drive_uploads"])
        print("Email deliveries:", result["email_deliveries"])

    finally:
        con.close()


if __name__ == "__main__":
    main()
