# RetailFlow – Automated Weekly Business Reporting

RetailFlow is a Python-based reporting workflow built for a fictional beauty retailer. It brings together sales, returns, channel costs, purchasing and inventory data to prepare weekly business reports.

The project demonstrates how recurring reporting tasks can be organised into a repeatable process, with data checks, SQL-based analysis, business observations and automated report generation.

**Project type:** Portfolio project  
**Business:** Fictional beauty retailer  
**Reporting outputs:** Excel workbooks and PDF reports

## 1. Business objective

Retail businesses often maintain sales, returns, costs and inventory information across multiple datasets. Preparing weekly reports from these sources can involve repeated data loading, checking, calculations and formatting.

RetailFlow brings these steps into one workflow. It prepares separate sales and inventory reports to help business users review performance, identify changes and monitor stock position.

## 2. What the project does

- Loads 11 source datasets into a local DuckDB database.
- Checks incoming data before proceeding with reporting.
- Converts source fields into suitable data types.
- Builds reporting tables using SQL.
- Generates business observations using configurable rules and thresholds.
- Produces weekly sales and inventory reports in Excel and PDF formats.
- Archives generated reports by reporting period.
- Supports optional Google Drive uploads.
- Includes an email delivery safeguard requiring explicit approval.

## 3. Reports generated

### Sales Performance Report

The sales report covers:

- Weekly sales performance and comparisons.
- Product and subcategory performance.
- Sales channel performance.
- Discounts and discount rates.
- Returns and refund information.
- Profitability based on recorded product and selling costs.

### Inventory Performance Report

The inventory report covers:

- Overall inventory position and estimated purchase cost.
- Sellable and unsellable inventory.
- Inventory by product subcategory and stock condition.
- Inventory ageing based on batch dates.
- Inventory movement trends.
- SKU-level replenishment information.

The inventory valuation uses recorded purchase cost. It should not be interpreted as selling price or potential revenue.

## 4. Workflow

The main entry point is `run_weekly_reporting.py`.

The workflow follows these steps:

1. Connects to the local DuckDB database.
2. Loads the source CSV data into the database.
3. Checks the input data using the configured validation rules.
4. Creates processed tables with the required data types.
5. Builds the analytics tables used by the reports.
6. Generates business observations using configured thresholds.
7. Creates the Excel workbooks and PDF reports.
8. Archives the generated reports.
9. Uploads reports to Google Drive when enabled in the local configuration.
10. Sends email only when the delivery settings and explicit approval conditions allow it.

If the configured input validation checks fail, the workflow stops and reports the identified issues rather than continuing with the report generation.

## 5. Technology used

| Technology | Purpose |
|---|---|
| Python | Workflow automation and report preparation |
| DuckDB | Local analytical database |
| SQL | Data preparation and business analysis |
| Pandas | Working with analysis results |
| OpenPyXL | Excel report creation and formatting |
| ReportLab | PDF report generation |
| Google Drive API | Optional report uploads |
| Gmail API | Optional email delivery |

## 6. Project structure

The main project folders are organised as follows:

```text
RetailFlow_Automated_Business_Reporting/
│
├── run_weekly_reporting.py
│
├── src/
│   └── retailflow/
│       ├── analytics.py
│       ├── config.py
│       ├── gmail.py
│       ├── google_drive.py
│       ├── insights.py
│       ├── processing.py
│       ├── reporting.py
│       ├── validation.py
│       └── workflow.py
│
├── config/
│   ├── demo_client/
│   │   ├── insight_settings.json
│   │   ├── processing_settings.json
│   │   └── validation_settings.json
│   └── secrets/
│
├── data/
│   └── raw/
│       └── demo_client/
│
├── database/
│
├── docs/
│   └── Data_Dictionary.xlsx
│
├── notebooks/
│
├── reports/
│
└── logs/
```

Local data, database files, generated reports, logs and authentication credentials are not intended for the public source repository.

## 7. Source datasets

The workflow is configured for the following 11 datasets:

1. Product_Master
2. Sales_Transactions
3. Returns
4. Channel_Selling_Costs
5. Marketing_Costs
6. Purchase_Order_Lines
7. Goods_Receipts
8. Inventory_Movements
9. Inventory_Snapshots
10. Replenishment_Settings
11. Supplier_Master

The data dictionary in `docs/Data_Dictionary.xlsx` describes the datasets, their fields and their intended use.

## 8. Running the project

The project was developed and tested in a local Windows environment.

To run it:

1. Set up Python and create a virtual environment.
2. Install the required Python packages:

```powershell
python -m pip install duckdb pandas openpyxl reportlab google-api-python-client google-auth google-auth-oauthlib
```

3. Place the required CSV files in `data\raw\demo_client\`.
4. Prepare the local DuckDB database at `database\retailflow_demo.duckdb` using the data-loading notebook and project workflow.
5. Review the settings under `config\demo_client\`, including the input validation and reporting thresholds.
6. If Google Drive delivery is required, configure OAuth credentials locally and update the local delivery settings.
7. Open PowerShell in the project root and run:

```powershell
python run_weekly_reporting.py
```

The generated reports are saved under `reports\demo_client\`.

**Note:** The source repository does not include the demonstration CSV files, database or Google authentication credentials. These need to be supplied and configured locally before running the workflow.

## 9. Configuration

The project keeps several business rules in configuration files:

- `processing_settings.json` – required input files and selected data type conversion rules.
- `validation_settings.json` – input validation rules.
- `insight_settings.json` – thresholds used to identify significant changes and trends.
- `delivery_settings.json` – local Google Drive and email delivery settings.

The local `delivery_settings.json` contains account- and folder-specific information and should not be committed to GitHub.

## 10. Scope and limitations

- This is a portfolio project using fictional demonstration data, not a live client deployment.
- The workflow is designed around the RetailFlow dataset structure. Adapting it to another business may require changes to field mappings, validation settings and SQL logic.
- Report accuracy depends on the completeness and quality of the source data and the configured business rules.
- Google Drive delivery requires valid local credentials and appropriate folder permissions.
- Email delivery is protected by an explicit approval parameter and is not approved by default.

## 11. Portfolio purpose

RetailFlow demonstrates practical experience in:

- Python-based workflow automation.
- SQL and DuckDB analytics.
- Data preparation and input validation.
- Sales and inventory reporting.
- Business insight generation.
- Excel and PDF report generation.
- Integration with external reporting and delivery services.
