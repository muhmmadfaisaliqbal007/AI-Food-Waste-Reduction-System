from datetime import date

import pandas as pd

import database as db

CATEGORIES = ["Fruits", "Vegetables", "Dairy", "Meat", "Grains", "Bakery", "Beverages", "Snacks", "Other"]
UNITS = ["pcs", "kg", "g", "L", "ml", "pack"]
SOON_DAYS = 3


def status_of(days_left: int) -> str:
    if days_left < 0:
        return "🔴 Expired"
    if days_left <= SOON_DAYS:
        return "🟠 Expiring soon"
    return "🟢 Fresh"


def inventory_df() -> pd.DataFrame:
    cols = ["id", "name", "category", "quantity", "unit", "expiry_date", "price", "added_on"]
    df = pd.DataFrame(db.get_items(), columns=cols)
    df["expiry_date"] = pd.to_datetime(df["expiry_date"]).dt.date
    df["days_left"] = df["expiry_date"].apply(lambda d: (d - date.today()).days)
    df["status"] = df["days_left"].apply(status_of)
    return df


def history_df() -> pd.DataFrame:
    cols = ["id", "item_name", "category", "quantity", "unit", "action", "reason", "cost", "date"]
    df = pd.DataFrame(db.get_history(), columns=cols)
    df["date"] = pd.to_datetime(df["date"])
    return df


def items_for_ai(df: pd.DataFrame, only_valid=True):
    if only_valid:
        df = df[df["days_left"] >= 0]
    return df[["name", "category", "quantity", "unit", "days_left"]].to_dict("records")
