
# ============================================================
# MODULE: processing.py
#
# PURPOSE:
# Reusable functions for loading and preparing client datasets.
#
# REUSABLE CORE:
# Functions in this module should work across different clients.
#
# CLIENT-SPECIFIC:
# File names, table names and business rules will be supplied
# through configuration or function arguments.
# ============================================================

from pathlib import Path
import duckdb


# ============================================================
# FUNCTION 1: LOAD RAW TABLES INTO DUCKDB
# ============================================================

def load_raw_tables(
    con: duckdb.DuckDBPyConnection,
    raw_dir: Path,
    required_files: list[str]
) -> dict[str, int]:
    """
    Load required CSV files into DuckDB tables.

    Args:
        con:
            An active DuckDB database connection.

        raw_dir:
            Folder containing the client's raw CSV files.

        required_files:
            List of CSV filenames that need to be loaded.

    Returns:
        A dictionary containing each table name and its row count.

    Raises:
        FileNotFoundError:
            If one or more required CSV files are missing.

    Notes:
        Existing tables with the same names are replaced.
        Raw CSV files themselves are not modified.
    """

    # Check that all required files exist before loading anything.
    missing_files = [
        filename
        for filename in required_files
        if not (raw_dir / filename).is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            f"Required CSV files are missing: {missing_files}"
        )

    # Store the row count for each successfully loaded table.
    loaded_row_counts = {}

    # Load each CSV file into a DuckDB table.
    for filename in required_files:

        # Use the CSV filename, without its extension, as the table name.
        table_name = Path(filename).stem

        # Quote the table name safely for use in SQL.
        quoted_table_name = (
            '"' + table_name.replace('"', '""') + '"'
        )

        # Build the complete path to the source CSV file.
        csv_path = raw_dir / filename

        # Replace the existing raw table with the latest CSV contents.
        con.execute(
            f"""
            CREATE OR REPLACE TABLE {quoted_table_name} AS
            SELECT *
            FROM read_csv_auto(?)
            """,
            [str(csv_path)]
        )

        # Record the number of rows loaded into the table.
        row_count = con.execute(
            f"SELECT COUNT(*) FROM {quoted_table_name}"
        ).fetchone()[0]

        loaded_row_counts[table_name] = row_count

    return loaded_row_counts



# ============================================================
# FUNCTION 2: CREATE A PROCESSED TABLE WITH TYPE CONVERSIONS
# ============================================================

def create_typed_table(
    con: duckdb.DuckDBPyConnection,
    source_table: str,
    target_table: str,
    column_types: dict[str, str]
) -> None:
    """
    Create a processed DuckDB table with selected column types.

    Args:
        con:
            An active DuckDB database connection.

        source_table:
            Name of the existing source table.

        target_table:
            Name of the processed table to create.

        column_types:
            Dictionary containing column names and their
            required DuckDB data types.

    Returns:
        None. Creates or replaces the target table.

    Notes:
        Columns not included in column_types retain their
        existing data types.
        Source tables are not modified.
    """

    # Allow only supported data types to avoid unsafe SQL input.
    allowed_types = {
        "VARCHAR",
        "DATE",
        "BIGINT",
        "INTEGER",
        "DOUBLE",
        "FLOAT",
        "DECIMAL(18,2)"
    }

    # Check that all requested data types are supported.
    for column_name, data_type in column_types.items():

        if data_type.upper() not in allowed_types:
            raise ValueError(
                f"Unsupported data type for {column_name}: {data_type}"
            )

    # Retrieve the source table's column information.
    source_schema = con.execute(
        f'DESCRIBE "{source_table}"'
    ).df()

    source_columns = source_schema["column_name"].tolist()

    # Check that all requested columns exist in the source table.
    missing_columns = (
        set(column_types.keys()) - set(source_columns)
    )

    if missing_columns:
        raise ValueError(
            f"Columns not found in {source_table}: {missing_columns}"
        )

    # Build the SELECT expressions, converting only specified columns.
    select_expressions = []

    for column_name in source_columns:

        quoted_column = (
            '"' + column_name.replace('"', '""') + '"'
        )

        if column_name in column_types:

            data_type = column_types[column_name].upper()

            select_expressions.append(
                f"CAST({quoted_column} AS {data_type}) "
                f'AS {quoted_column}'
            )

        else:
            select_expressions.append(quoted_column)

    # Create the processed table without modifying the source.
    con.execute(
        f'''
        CREATE OR REPLACE TABLE "{target_table}" AS
        SELECT {", ".join(select_expressions)}
        FROM "{source_table}"
        '''
    )
