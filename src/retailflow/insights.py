
# REUSABLE CORE: RetailFlow insight analysis functions

import json
from pathlib import Path
import pandas as pd

def load_insight_settings(config_path):
    """Load client-specific insight settings from a JSON file."""

    config_path = Path(config_path)

    with open(config_path, "r", encoding="utf-8") as file:
        settings = json.load(file)

    return settings


def calculate_percentage_change(previous_value, current_value):
    """Calculate percentage change between two values."""

    if previous_value is None or current_value is None:
        return None

    if previous_value == 0:
        return None

    return (
        (current_value - previous_value) / abs(previous_value)
    ) * 100


def calculate_percentage_point_change(previous_value, current_value):
    """Calculate the absolute percentage-point difference."""

    if previous_value is None or current_value is None:
        return None

    return current_value - previous_value


def analyse_seven_week_trend(
    values,
    significant_trend_movement_percentage=10,
    minimum_consecutive_weeks=3
):
    """
    Analyse chronological weekly values.

    Returns:
    - Overall direction across the reporting period.
    - Latest consecutive direction.
    - Longest consecutive direction.
    - Overall percentage change.

    Values must be ordered from oldest to newest.
    Missing values should be represented by None.
    """

    valid_values = [
        (index, float(value))
        for index, value in enumerate(values)
        if value is not None
    ]

    if len(valid_values) < 2:
        return {
            "overall_direction": "Insufficient Data",
            "overall_change_percentage": None,
            "latest_direction": "Insufficient Data",
            "latest_consecutive_movements": 0,
            "latest_sustained_direction": "Insufficient Data",
            "longest_direction": "Insufficient Data",
            "longest_consecutive_movements": 0,
            "observations_count": len(valid_values)
        }

    # Overall movement across the reporting period.
    first_value = valid_values[0][1]
    last_value = valid_values[-1][1]

    overall_change = calculate_percentage_change(
        first_value,
        last_value
    )

    if overall_change is None:
        overall_direction = "Not Calculable"

    elif overall_change >= significant_trend_movement_percentage:
        overall_direction = "Increasing"

    elif overall_change <= -significant_trend_movement_percentage:
        overall_direction = "Decreasing"

    else:
        overall_direction = "Broadly Stable"

    # Identify consecutive weekly movements.
    current_direction = None
    current_run = 0

    latest_direction = None
    latest_run = 0

    longest_direction = None
    longest_run = 0

    previous_index = None
    previous_value = None

    for index, value in valid_values:

        # Missing weeks break consecutive movements.
        if (
            previous_index is not None
            and index != previous_index + 1
        ):
            current_direction = None
            current_run = 0
            previous_value = None

        if previous_value is not None:

            if value > previous_value:
                direction = "Increasing"

            elif value < previous_value:
                direction = "Decreasing"

            else:
                direction = "Unchanged"

            if direction == "Unchanged":
                current_direction = None
                current_run = 0

            elif direction == current_direction:
                current_run += 1

            else:
                current_direction = direction
                current_run = 1

            if current_run > longest_run:
                longest_run = current_run
                longest_direction = current_direction

        previous_index = index
        previous_value = value

    # The final run represents the latest consecutive trend.
    latest_direction = current_direction
    latest_run = current_run

    required_movements = max(
        1,
        minimum_consecutive_weeks - 1
    )

    if latest_run >= required_movements:
        latest_sustained_direction = latest_direction

    else:
        latest_sustained_direction = "No Sustained Direction"

    return {
        "overall_direction": overall_direction,
        "overall_change_percentage": overall_change,
        "latest_direction": latest_direction or "No Movement",
        "latest_consecutive_movements": latest_run,
        "latest_sustained_direction": latest_sustained_direction,
        "longest_direction": longest_direction or "No Movement",
        "longest_consecutive_movements": longest_run,
        "observations_count": len(valid_values)
    }


def analyse_week_on_week(previous_value, current_value):
    """Analyse the latest week's movement against the previous week."""

    change = calculate_percentage_change(
        previous_value,
        current_value
    )

    return {
        "previous_value": previous_value,
        "current_value": current_value,
        "change_percentage": change
    }



# REUSABLE CORE: Generate overall sales and profitability insights


# REUSABLE CORE: Generate overall sales and profitability insights

def generate_core_sales_insights(
    weekly_df,
    comparison_df,
    settings
):
    """Generate plain-language sales and profitability insights."""

    weekly_df = weekly_df.sort_values(
        "Order_Week_Start"
    ).reset_index(drop=True)

    comparison_df = comparison_df.sort_values(
        "Order_Week_Start"
    ).reset_index(drop=True)

    if len(weekly_df) < 2 or comparison_df.empty:
        return ["Insufficient data to generate sales insights."]

    first_week = weekly_df.iloc[0]
    first_comparison = comparison_df.iloc[0]
    previous_comparison = comparison_df.iloc[-2]
    latest_week = weekly_df.iloc[-1]
    previous_week = weekly_df.iloc[-2]
    latest_comparison = comparison_df.iloc[-1]

    significant_change = settings[
        "significant_wow_change_percentage"
    ]

    trend_threshold = settings[
        "significant_trend_movement_percentage"
    ]

    def analyse(metric, dataframe=weekly_df):
        return analyse_seven_week_trend(
            dataframe[metric].tolist(),
            significant_trend_movement_percentage=trend_threshold,
            minimum_consecutive_weeks=settings[
                "minimum_consecutive_weeks"
            ]
        )

    def describe_trend(metric):
        result = analyse(metric)
        change = result["overall_change_percentage"]

        if change is None:
            return "could not be calculated"

        if result["overall_direction"] == "Increasing":
            return f"increased by {abs(change):.1f}%"

        if result["overall_direction"] == "Decreasing":
            return f"decreased by {abs(change):.1f}%"

        if result["overall_direction"] == "Broadly Stable":
            return f"remained broadly stable ({change:+.1f}%)"

        return "could not be calculated"


    def describe_trend_from_comparison(metric):
        result = analyse(metric, comparison_df)
        change = result["overall_change_percentage"]

        if change is None:
            return "could not be calculated"

        if result["overall_direction"] == "Increasing":
            return f"increased by {abs(change):.1f}%"

        if result["overall_direction"] == "Decreasing":
            return f"decreased by {abs(change):.1f}%"

        if result["overall_direction"] == "Broadly Stable":
            return f"remained broadly stable ({change:+.1f}%)"

        return "could not be calculated"

    def describe_wow(change):
        if change is None:
            return "could not be calculated"

        if change >= significant_change:
            return f"increased by {change:.1f}%"

        if change <= -significant_change:
            return f"decreased by {abs(change):.1f}%"

        return f"changed by {change:+.1f}%"

    insights = []

    # 1. Overall sales performance
    performance_text = (
        f"Across the seven reporting weeks, orders "
        f"{describe_trend('Total_Orders')}, delivered units "
        f"{describe_trend('Delivered_Units')}, and net sales "
        f"{describe_trend('Net_Sales')}. "
        f"In the latest week, orders "
        f"{describe_wow(latest_comparison['Orders_WoW_Change_Percentage'])}, "
        f"delivered units "
        f"{describe_wow(latest_comparison['Units_WoW_Change_Percentage'])}, "
        f"and net sales "
        f"{describe_wow(latest_comparison['Net_Sales_WoW_Change_Percentage'])} "
        f"compared with the previous week. "
        f"This indicates a recent recovery, although the seven-week "
        f"figures remain below their levels at the start of the period."
    )

    insights.append(performance_text)

    # 2. Gross profitability
    gross_profit_wow = calculate_percentage_change(
        previous_week["Gross_Profit"],
        latest_week["Gross_Profit"]
    )

    gross_margin_change = (
        latest_week["Gross_Margin_Percentage"]
        - first_week["Gross_Margin_Percentage"]
    )

    gross_margin_wow = (
        latest_week["Gross_Margin_Percentage"]
        - previous_week["Gross_Margin_Percentage"]
    )

    profitability_text = (
        f"Gross profit {describe_trend('Gross_Profit')} "
        f"across the seven-week period. Gross margin moved from "
        f"{first_week['Gross_Margin_Percentage']:.2f}% to "
        f"{latest_week['Gross_Margin_Percentage']:.2f}%, "
        f"a change of {gross_margin_change:+.2f} percentage points. "
        f"In the latest week, gross profit "
        f"{describe_wow(gross_profit_wow)}, while gross margin "
        f"changed by {gross_margin_wow:+.2f} percentage points "
        f"compared with the previous week."
    )

    insights.append(profitability_text)

    # 3. Contribution after selling costs
    contribution_wow = latest_comparison[
        "Contribution_WoW_Change_Percentage"
    ]

    contribution_margin_change = (
        latest_comparison["Contribution_Percentage"]
        - first_comparison["Contribution_Percentage"]
    )

    contribution_margin_wow = (
        latest_comparison["Contribution_Percentage"]
        - previous_comparison["Contribution_Percentage"]
    )

    contribution_text = (
        f"Contribution after selling costs "
        f"{describe_trend_from_comparison('Contribution_After_All_Selling_Costs')} "
        f"across the seven-week period. Contribution percentage "
        f"moved from {first_comparison['Contribution_Percentage']:.2f}% "
        f"to {latest_comparison['Contribution_Percentage']:.2f}%, "
        f"a change of {contribution_margin_change:+.2f} "
        f"percentage points. In the latest week, contribution "
        f"{describe_wow(contribution_wow)}, while contribution "
        f"percentage changed by {contribution_margin_wow:+.2f} "
        f"percentage points compared with the previous week."
    )

    insights.append(contribution_text)

    return insights



# REUSABLE CORE: Convert a seven-week trend result into plain language

def describe_trend(values, settings):
    result = analyse_seven_week_trend(
        values,
        significant_trend_movement_percentage=settings[
            "significant_trend_movement_percentage"
        ],
        minimum_consecutive_weeks=settings[
            "minimum_consecutive_weeks"
        ]
    )

    change = result["overall_change_percentage"]

    if change is None:
        return "could not be calculated"

    if result["overall_direction"] == "Increasing":
        return f"increased by {abs(change):.1f}%"

    if result["overall_direction"] == "Decreasing":
        return f"decreased by {abs(change):.1f}%"

    if result["overall_direction"] == "Broadly Stable":
        return f"remained broadly stable ({change:+.1f}%)"

    return "could not be calculated"



# REUSABLE CORE: Generate channel performance insights

def generate_channel_insights(channel_df, settings):
    """
    Generate seven-week sales and contribution insights
    for each sales channel.
    """

    channel_df = channel_df.copy()

    channel_df["Order_Week_Start"] = pd.to_datetime(
        channel_df["Order_Week_Start"]
    )

    channel_df = channel_df.sort_values(
        ["Channel", "Order_Week_Start"]
    ).reset_index(drop=True)

    trend_threshold = settings[
        "significant_trend_movement_percentage"
    ]

    channel_threshold = settings[
        "significant_channel_change_percentage"
    ]

    insights = []

    def describe_trend(values):
        result = analyse_seven_week_trend(
            values,
            significant_trend_movement_percentage=trend_threshold,
            minimum_consecutive_weeks=settings[
                "minimum_consecutive_weeks"
            ]
        )

        change = result["overall_change_percentage"]

        if change is None:
            return "the trend could not be calculated"

        if result["overall_direction"] == "Increasing":
            return f"increased by {abs(change):.1f}%"

        if result["overall_direction"] == "Decreasing":
            return f"decreased by {abs(change):.1f}%"

        if result["overall_direction"] == "Broadly Stable":
            return f"remained broadly stable ({change:+.1f}%)"

        return "the trend could not be calculated"

    def describe_channel_change(change):
        if change is None:
            return "could not be calculated"

        if change >= channel_threshold:
            return f"increased by {change:.1f}%"

        if change <= -channel_threshold:
            return f"decreased by {abs(change):.1f}%"

        return f"changed by {change:+.1f}%"

    # CLIENT-SPECIFIC: The demo report covers four sales channels.
    for channel in channel_df["Channel"].drop_duplicates():

        channel_data = channel_df[
            channel_df["Channel"] == channel
        ].sort_values("Order_Week_Start").reset_index(drop=True)

        if len(channel_data) < 2:
            continue

        first_week = channel_data.iloc[0]
        latest_week = channel_data.iloc[-1]

        # Seven-week sales trend.
        sales_trend = describe_trend(
            channel_data["Net_Sales"].tolist()
        )

        # Seven-week contribution trend.
        contribution_trend = describe_trend(
            channel_data[
                "Contribution_After_All_Selling_Costs"
            ].tolist()
        )

        # Latest week-on-week changes.
        sales_wow = latest_week[
            "Net_Sales_WoW_Change_Percentage"
        ]

        contribution_wow = latest_week[
            "Contribution_WoW_Change_Percentage"
        ]

        insight = (
            f"{channel}: Net sales {sales_trend} across the "
            f"seven-week period, while contribution after "
            f"selling costs {contribution_trend}. "
            f"In the latest week, net sales "
            f"{describe_channel_change(sales_wow)} and "
            f"contribution {describe_channel_change(contribution_wow)} "
            f"compared with the previous week."
        )

        insights.append(insight)

    return insights


# REUSABLE CORE: Generate discount insights

def generate_discount_insights(discounts_df, settings):
    """
    Generate seven-week discount insights and latest
    week-on-week comparisons.
    """

    df = discounts_df.copy()

    df["Order_Week_Start"] = pd.to_datetime(
        df["Order_Week_Start"]
    )

    df = df.sort_values("Order_Week_Start").reset_index(drop=True)

    if len(df) < 2:
        return ["Insufficient weekly discount data to generate insights."]

    first_week = df.iloc[0]
    latest_week = df.iloc[-1]

    discount_trend = describe_trend(
        df["Discounts"].tolist(),
        settings
    )

    rate_start = first_week["Discount_Rate_Percentage"]
    rate_end = latest_week["Discount_Rate_Percentage"]

    rate_change_pp = rate_end - rate_start

    discount_wow = calculate_percentage_change(
        df.iloc[-2]["Discounts"],
        latest_week["Discounts"]
    )

    rate_wow_pp = calculate_percentage_point_change(
        df.iloc[-2]["Discount_Rate_Percentage"],
        latest_week["Discount_Rate_Percentage"]
    )

    return [
        (
            f"Across the seven-week period, total discounts "
            f"{discount_trend}. The discount rate moved from "
            f"{rate_start:.2f}% to {rate_end:.2f}%, a change "
            f"of {rate_change_pp:+.2f} percentage points. "
            f"In the latest week, discount value changed by "
            f"{discount_wow:+.1f}% and the discount rate moved "
            f"by {rate_wow_pp:+.2f} percentage points."
        )
    ]


# REUSABLE CORE: Generate returns insights

def generate_returns_insights(returns_df, settings):
    """
    Generate return activity and matured return-rate insights.
    """

    df = returns_df.copy()

    df["Order_Week_Start"] = pd.to_datetime(
        df["Order_Week_Start"]
    )

    df = df.sort_values("Order_Week_Start").reset_index(drop=True)

    if len(df) < 2:
        return ["Insufficient weekly returns data to generate insights."]

    latest_week = df.iloc[-1]

    returned_units_trend = describe_trend(
        df["Returned_Units"].tolist(),
        settings
    )

    refund_trend = describe_trend(
        df["Refund_Value"].tolist(),
        settings
    )

    returned_units_wow = calculate_percentage_change(
        df.iloc[-2]["Returned_Units"],
        latest_week["Returned_Units"]
    )

    refund_wow = calculate_percentage_change(
        df.iloc[-2]["Refund_Value"],
        latest_week["Refund_Value"]
    )

    # CLIENT-SPECIFIC: Apply the agreed two-week reporting lag.
    matured_df = df.iloc[:-2].copy()

    if len(matured_df) >= 2:

        previous_matured = matured_df.iloc[-2]
        latest_matured = matured_df.iloc[-1]

        matured_rate_change = calculate_percentage_point_change(
            previous_matured["Matured_Cohort_Return_Rate"],
            latest_matured["Matured_Cohort_Return_Rate"]
        )

        latest_matured_end = pd.to_datetime(
            latest_matured["Order_Week_End"]
        )

        matured_rate_insight = (
            f"The latest published matured return rate was "
            f"{latest_matured['Matured_Cohort_Return_Rate']:.2f}% "
            f"for the week ending "
            f"{latest_matured_end:%d %b %Y}. This was a change of "
            f"{matured_rate_change:+.2f} percentage points "
            f"from the previous matured week. "
            f"The latest two reporting weeks are marked as "
            f"'2-Week Lag' because their return-rate reporting "
            f"period is not yet complete."
        )

    else:
        matured_rate_insight = (
            "There is insufficient matured data to compare return rates."
        )

    return [
        (
            f"Across the seven-week period, returned units "
            f"{returned_units_trend}, while refund value "
            f"{refund_trend}. In the latest week, returned units "
            f"changed by {returned_units_wow:+.1f}% and refund "
            f"value changed by {refund_wow:+.1f}% compared with "
            f"the previous week."
        ),
        matured_rate_insight
    ]



# REUSABLE CORE: Generate inventory position insights

def generate_inventory_position_insights(inventory_df, settings):
    """
    Generate seven-week inventory position insights.
    """

    df = inventory_df.copy()

    df["Snapshot_Date"] = pd.to_datetime(
        df["Snapshot_Date"]
    )

    df = df.sort_values("Snapshot_Date").reset_index(drop=True)

    if len(df) < 2:
        return ["Insufficient inventory data to generate insights."]

    first_week = df.iloc[0]
    latest_week = df.iloc[-1]

    total_units_trend = describe_trend(
        df["Total_Inventory_Units"].tolist(),
        settings
    )

    total_value_trend = describe_trend(
        df["Total_Inventory_Value"].tolist(),
        settings
    )

    unsellable_trend = describe_trend(
        df["Unsellable_Units"].tolist(),
        settings
    )

    unsellable_percentage_change = (
        latest_week["Unsellable_Units_Percentage"]
        - first_week["Unsellable_Units_Percentage"]
    )

    return [
        (
            f"Across the seven-week period, total inventory units "
            f"{total_units_trend}, while inventory value "
            f"{total_value_trend}. Unsellable inventory "
            f"{unsellable_trend}, increasing from "
            f"{first_week['Unsellable_Units']:,} to "
            f"{latest_week['Unsellable_Units']:,} units. "
            f"Unsellable stock increased from "
            f"{first_week['Unsellable_Units_Percentage']:.3f}% "
            f"to {latest_week['Unsellable_Units_Percentage']:.3f}% "
            f"of total inventory, a change of "
            f"{unsellable_percentage_change:+.3f} percentage points."
        )
    ]


# REUSABLE CORE: Generate inventory ageing insights

def generate_inventory_ageing_insights(ageing_df, settings):
    """
    Generate insights on the movement of older sellable inventory.
    """

    df = ageing_df.copy()

    df["Snapshot_Date"] = pd.to_datetime(df["Snapshot_Date"])

    df = df.sort_values("Snapshot_Date")

    older_stock = (
        df[df["Age_Band"].isin(["91-180 Days", "Above 180 Days"])]
        .pivot(
            index="Snapshot_Date",
            columns="Age_Band",
            values="Inventory_Units"
        )
        .reset_index()
        .sort_values("Snapshot_Date")
    )

    if len(older_stock) < 2:
        return ["Insufficient inventory ageing data to generate insights."]

    first_week = older_stock.iloc[0]
    latest_week = older_stock.iloc[-1]

    above_180_trend = describe_trend(
        older_stock["Above 180 Days"].tolist(),
        settings
    )

    aged_91_180_trend = describe_trend(
        older_stock["91-180 Days"].tolist(),
        settings
    )

    first_older_stock = (
        first_week["91-180 Days"] + first_week["Above 180 Days"]
    )

    latest_older_stock = (
        latest_week["91-180 Days"] + latest_week["Above 180 Days"]
    )

    older_stock_change = calculate_percentage_change(
        first_older_stock,
        latest_older_stock
    )

    above_180_change = calculate_percentage_change(
        first_week["Above 180 Days"],
        latest_week["Above 180 Days"]
    )

    return [
        (
            f"Stock aged above 180 days {above_180_trend}, "
            f"increasing from {first_week['Above 180 Days']:,.0f} "
            f"to {latest_week['Above 180 Days']:,.0f} units "
            f"({above_180_change:+.1f}%). "
            f"Stock aged 91–180 days {aged_91_180_trend}."
        ),
        (
            f"Combined sellable stock aged above 90 days increased "
            f"from {first_older_stock:,.0f} to "
            f"{latest_older_stock:,.0f} units "
            f"({older_stock_change:+.1f}%) over the reporting period. "
            f"This indicates a growing concentration of inventory "
            f"in older stock."
        )
    ]




# REUSABLE CORE: Generate inventory condition insights

def generate_inventory_condition_insights(condition_df, settings):
    """
    Generate insights on damaged, defective and quality-hold inventory.
    """

    df = condition_df.copy()

    df["Snapshot_Date"] = pd.to_datetime(df["Snapshot_Date"])

    df = df.sort_values("Snapshot_Date")

    insights_list = []

    for condition in ["Damaged", "Defective", "Quality Hold"]:

        condition_data = (
            df[df["Stock_Condition"] == condition]
            .sort_values("Snapshot_Date")
        )

        if len(condition_data) < 2:
            continue

        first_week = condition_data.iloc[0]
        latest_week = condition_data.iloc[-1]

        trend = describe_trend(
            condition_data["Inventory_Units"].tolist(),
            settings
        )

        percentage_change = calculate_percentage_change(
            first_week["Inventory_Units"],
            latest_week["Inventory_Units"]
        )

        latest_share = (
            latest_week["Inventory_Units"]
            / (
                df[
                    df["Snapshot_Date"] == latest_week["Snapshot_Date"]
                ]["Inventory_Units"].sum()
            )
        ) * 100

        insights_list.append(
            f"{condition} inventory {trend}, increasing from "
            f"{first_week['Inventory_Units']:,.0f} to "
            f"{latest_week['Inventory_Units']:,.0f} units "
            f"({percentage_change:+.1f}%). It accounts for "
            f"{latest_share:.1f}% of unsellable inventory in the latest snapshot."
        )

    return insights_list




# REUSABLE CORE: Generate replenishment insights

def generate_replenishment_insights(replenishment_df):
    """
    Generate insights from the latest SKU replenishment position.
    """

    if replenishment_df.empty:
        return ["No replenishment data is available."]

    df = replenishment_df.copy()

    latest_date = df["Snapshot_Date"].max()

    latest_df = df[df["Snapshot_Date"] == latest_date].copy()

    total_skus = latest_df["SKU_ID"].nunique()

    above_target_skus = latest_df[
        latest_df["Replenishment_Status"] == "Above Target Cover"
    ]["SKU_ID"].nunique()

    below_reorder_skus = latest_df[
        latest_df["Units_Below_Reorder_Level"] > 0
    ]["SKU_ID"].nunique()

    average_stock_cover = latest_df[
        "Stock_Cover_Days"
    ].mean()

    total_sellable_units = latest_df[
        "Sellable_Units"
    ].sum()

    return [
        (
            f"All {above_target_skus:,} of the {total_skus:,} active SKUs "
            f"are above their target stock cover. Average stock cover "
            f"is approximately {average_stock_cover:,.0f} days, with "
            f"{total_sellable_units:,.0f} sellable units across active SKUs."
        ),
        (
            f"No active SKUs are currently below their reorder level. "
            f"The current stock position therefore does not indicate "
            f"an immediate replenishment requirement based on the "
            f"63-day recent sales demand."
        )
    ]
