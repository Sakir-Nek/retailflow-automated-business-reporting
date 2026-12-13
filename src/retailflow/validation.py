"""Config-driven validation for RetailFlow input tables."""
from pathlib import Path
import json
import math


def check_required_files(raw_dir: Path, required_files: list[str]) -> list[str]:
    return [name for name in required_files if not (raw_dir / name).is_file()]


def check_required_columns(dataframe, required_columns: list[str]) -> list[str]:
    return [column for column in required_columns if column not in dataframe.columns]


def check_missing_values(dataframe, required_columns: list[str]) -> dict[str, int]:
    return {column: int(dataframe[column].isna().sum()) for column in required_columns
            if column in dataframe.columns and dataframe[column].isna().any()}


def check_duplicate_records(dataframe, key_columns: list[str]) -> int:
    if not key_columns:
        return 0
    return int(dataframe.duplicated(subset=key_columns).sum())


def check_reference_values(source_dataframe, source_column: str,
                           reference_dataframe, reference_column: str) -> list:
    source_values = set(source_dataframe[source_column].dropna().unique())
    reference_values = set(reference_dataframe[reference_column].dropna().unique())
    return sorted(source_values - reference_values, key=str)


def _load_settings(path):
    with Path(path).open('r', encoding='utf-8') as f:
        return json.load(f)


def validate_input_tables(con, settings_path):
    """Validate loaded raw DuckDB tables. Raises ValueError on any errors.

    Returns a compact summary if all checks pass. Validation is deliberately
    fail-fast at the workflow level: reports are not generated from invalid input.
    """
    settings = _load_settings(settings_path)
    datasets = settings.get('datasets', {})
    frames = {}
    errors = []

    # Read all configured raw tables and check their expected structure.
    for table, rules in datasets.items():
        try:
            df = con.execute(f'SELECT * FROM "{table}"').df()
        except Exception as exc:
            errors.append(f'{table}: unable to read table ({exc})')
            continue
        frames[table] = df
        missing = check_required_columns(df, rules.get('required_columns', []))
        if missing:
            errors.append(f'{table}: missing columns: {missing}')
            continue
        nulls = check_missing_values(df, rules.get('not_null_columns', []))
        for col, count in nulls.items():
            errors.append(f'{table}.{col}: {count} blank value(s)')
        key = rules.get('unique_key', [])
        if key:
            dupes = check_duplicate_records(df, key)
            if dupes:
                errors.append(f'{table}: {dupes} duplicate row(s) for key {key}')
        for col, values in rules.get('allowed_values', {}).items():
            invalid = sorted(set(df[col].dropna().unique()) - set(values), key=str)
            if invalid:
                errors.append(f'{table}.{col}: unsupported value(s): {invalid[:10]}')

    # Reference checks are run only when both datasets and columns are available.
    for rule in settings.get('foreign_keys', []):
        st, sc = rule['table'], rule['column']
        rt, rc = rule['reference_table'], rule['reference_column']
        if st not in frames or rt not in frames:
            continue
        if sc not in frames[st].columns or rc not in frames[rt].columns:
            continue
        missing = check_reference_values(frames[st], sc, frames[rt], rc)
        # Some source systems use synthetic identifiers for opening balances
        # (for example OPEN-SKU-0017). These are valid source IDs but do not
        # originate from the Goods_Receipts table. Prefix exemptions are
        # explicitly configured per relationship in validation_settings.json.
        ignored_prefixes = rule.get('ignore_prefixes', [])
        if ignored_prefixes:
            missing = [
                value for value in missing
                if not any(str(value).startswith(prefix) for prefix in ignored_prefixes)
            ]
        if missing:
            errors.append(f'{st}.{sc}: {len(missing)} value(s) not found in {rt}.{rc}; examples: {missing[:10]}')

    # Business-rule checks supported directly by the data dictionary.
    def check(condition, message):
        if condition:
            errors.append(message)

    if 'Sales_Transactions' in frames:
        s = frames['Sales_Transactions']
        for col in ['Order_Quantity', 'Delivered_Quantity']:
            if col in s:
                bad = s[col].notna() & (s[col] < (1 if col == 'Order_Quantity' else 0))
                check(int(bad.sum()) > 0, f'Sales_Transactions.{col}: {int(bad.sum())} value(s) outside allowed minimum')
        if {'Order_Quantity','Delivered_Quantity'} <= set(s.columns):
            n=int((s['Delivered_Quantity'] > s['Order_Quantity']).sum())
            check(n>0, f'Sales_Transactions: {n} row(s) have Delivered_Quantity greater than Order_Quantity')
        if {'Delivered_Quantity','Delivery_Date'} <= set(s.columns):
            n=int(((s['Delivered_Quantity']>0) & s['Delivery_Date'].isna()).sum())
            check(n>0, f'Sales_Transactions: {n} delivered row(s) have no Delivery_Date')
        if {'Discount_Amount','Order_Line_Gross_Value'} <= set(s.columns):
            n=int((s['Discount_Amount'] > s['Order_Line_Gross_Value']).sum())
            check(n>0, f'Sales_Transactions: {n} row(s) have Discount_Amount greater than Order_Line_Gross_Value')
        if {'Order_Quantity','Unit_Selling_Price','Order_Line_Gross_Value'} <= set(s.columns):
            expected=s['Order_Quantity']*s['Unit_Selling_Price']
            n=int(((s['Order_Line_Gross_Value']-expected).abs()>0.02).sum())
            check(n>0, f'Sales_Transactions: {n} row(s) do not reconcile Order_Line_Gross_Value')
        if {'Order_Line_Gross_Value','Discount_Amount','Order_Line_Net_Value'} <= set(s.columns):
            expected=s['Order_Line_Gross_Value']-s['Discount_Amount']
            n=int(((s['Order_Line_Net_Value']-expected).abs()>0.02).sum())
            check(n>0, f'Sales_Transactions: {n} row(s) do not reconcile Order_Line_Net_Value')
        if {'Delivered_Quantity','Unit_Purchase_Cost','Total_Product_Cost'} <= set(s.columns):
            expected=s['Delivered_Quantity']*s['Unit_Purchase_Cost']
            n=int(((s['Total_Product_Cost']-expected).abs()>0.02).sum())
            check(n>0, f'Sales_Transactions: {n} row(s) do not reconcile Total_Product_Cost')

    if 'Returns' in frames:
        r=frames['Returns']
        if {'Return_Request_Date','Return_Processed_Date'} <= set(r.columns):
            n=int((r['Return_Request_Date']>r['Return_Processed_Date']).sum())
            check(n>0, f'Returns: {n} row(s) have Return_Request_Date after Return_Processed_Date')
        if {'Order_Line_ID','Returned_Quantity'} <= set(r.columns) and 'Sales_Transactions' in frames:
            totals=r.groupby('Order_Line_ID', dropna=False)['Returned_Quantity'].sum()
            sales=frames['Sales_Transactions'].set_index('Order_Line_ID')['Delivered_Quantity']
            joined=totals.to_frame('returned').join(sales.rename('delivered'), how='left')
            n=int((joined['returned']>joined['delivered']).sum())
            check(n>0, f'Returns: {n} order line(s) have cumulative returned quantity above delivered quantity')

    if 'Channel_Selling_Costs' in frames:
        c=frames['Channel_Selling_Costs']
        cost_cols=['Marketplace_Commission','Fulfilment_Cost','Shipping_Cost','Payment_Gateway_Fee','Other_Selling_Cost']
        if set(cost_cols+['Total_Selling_Cost']) <= set(c.columns):
            expected=c[cost_cols].sum(axis=1)
            n=int(((c['Total_Selling_Cost']-expected).abs()>0.02).sum())
            check(n>0, f'Channel_Selling_Costs: {n} row(s) do not reconcile Total_Selling_Cost')
        if 'Sales_Transactions' in frames and {'Order_Line_ID','Order_ID','Channel'} <= set(c.columns):
            s=frames['Sales_Transactions'].set_index('Order_Line_ID')
            for col in ['Order_ID','Channel']:
                if col in s.columns:
                    m=c[['Order_Line_ID',col]].merge(s[[col]], left_on='Order_Line_ID', right_index=True, suffixes=('_cost','_sales'))
                    n=int((m[f'{col}_cost'] != m[f'{col}_sales']).sum())
                    check(n>0, f'Channel_Selling_Costs: {n} row(s) have {col} inconsistent with Sales_Transactions')

    if 'Goods_Receipts' in frames:
        g=frames['Goods_Receipts']
        if {'Received_Quantity','Accepted_Quantity','Rejected_Quantity'} <= set(g.columns):
            n=int((g['Received_Quantity'] != g['Accepted_Quantity']+g['Rejected_Quantity']).sum())
            check(n>0, f'Goods_Receipts: {n} row(s) do not reconcile Received_Quantity = Accepted_Quantity + Rejected_Quantity')
        if {'Rejected_Quantity','Rejection_Reason'} <= set(g.columns):
            n=int(((g['Rejected_Quantity']>0) & (g['Rejection_Reason'].isna() | (g['Rejection_Reason'].astype(str).str.strip()==''))).sum())
            check(n>0, f'Goods_Receipts: {n} row(s) with rejected units have no Rejection_Reason')

    # General quantity and amount rules stated in the data dictionary.
    positive_columns = {
        'Returns': ['Returned_Quantity'],
        'Purchase_Order_Lines': ['Ordered_Quantity'],
        'Goods_Receipts': ['Received_Quantity'],
        'Replenishment_Settings': ['Supplier_Lead_Time_Days', 'Target_Stock_Cover_Days', 'Reorder_Level_Units', 'Minimum_Order_Quantity'],
    }
    nonnegative_columns = {
        'Sales_Transactions': ['Unit_Selling_Price', 'Discount_Amount', 'Unit_Purchase_Cost', 'Total_Product_Cost'],
        'Returns': ['Refund_Value'],
        'Purchase_Order_Lines': ['Unit_Purchase_Cost'],
        'Goods_Receipts': ['Accepted_Quantity', 'Rejected_Quantity'],
        'Inventory_Snapshots': ['Units', 'Unit_Purchase_Cost', 'Inventory_Value'],
        'Replenishment_Settings': ['Safety_Stock_Units'],
        'Channel_Selling_Costs': ['Marketplace_Commission', 'Fulfilment_Cost', 'Shipping_Cost', 'Payment_Gateway_Fee', 'Other_Selling_Cost', 'Total_Selling_Cost'],
        'Marketing_Costs': ['Cost_Amount'],
    }
    for table, columns in positive_columns.items():
        if table not in frames:
            continue
        df=frames[table]
        for col in columns:
            if col in df.columns:
                n=int((df[col].notna() & (df[col] <= 0)).sum())
                check(n>0, f'{table}.{col}: {n} value(s) must be greater than zero')
    for table, columns in nonnegative_columns.items():
        if table not in frames:
            continue
        df=frames[table]
        for col in columns:
            if col in df.columns:
                n=int((df[col].notna() & (df[col] < 0)).sum())
                check(n>0, f'{table}.{col}: {n} negative value(s) are not allowed')

    if 'Purchase_Order_Lines' in frames:
        po=frames['Purchase_Order_Lines']
        if {'PO_Date','Expected_Delivery_Date'} <= set(po.columns):
            n=int((po['Expected_Delivery_Date'] < po['PO_Date']).sum())
            check(n>0, f'Purchase_Order_Lines: {n} row(s) have Expected_Delivery_Date before PO_Date')

    if 'Inventory_Movements' in frames:
        m=frames['Inventory_Movements']
        if 'Quantity_Change' in m.columns:
            n=int((m['Quantity_Change']==0).sum())
            check(n>0, f'Inventory_Movements: {n} row(s) have zero Quantity_Change')

    if 'Inventory_Snapshots' in frames:
        i=frames['Inventory_Snapshots']
        if {'Units','Unit_Purchase_Cost','Inventory_Value'} <= set(i.columns):
            expected=i['Units']*i['Unit_Purchase_Cost']
            n=int(((i['Inventory_Value']-expected).abs()>0.02).sum())
            check(n>0, f'Inventory_Snapshots: {n} row(s) do not reconcile Inventory_Value')
        if 'Units' in i:
            n=int((i['Units']<0).sum())
            check(n>0, f'Inventory_Snapshots: {n} row(s) have negative Units')

    if errors:
        preview='\n - '.join(errors[:40])
        more=f'\n... plus {len(errors)-40} additional issue(s)' if len(errors)>40 else ''
        raise ValueError(f'Input data validation failed with {len(errors)} issue(s):\n - {preview}{more}')

    return {table: {'rows': len(df), 'columns': len(df.columns)} for table, df in frames.items()}
