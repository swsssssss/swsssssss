"""App config and Looker CSV column mapping."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DEFAULT_CSV = DATA_DIR / "sample_orders.csv"

# Map logical fields → possible Looker / export column names (first match wins).
COLUMN_ALIASES: dict[str, list[str]] = {
    "order_id": ["order_id", "Order ID", "order_code", "Order Code", "id"],
    "order_date": [
        "order_date",
        "Order Date",
        "created_at",
        "Created At",
        "order_created_date",
    ],
    "status": [
        "status",
        "Order Status",
        "order_status",
        "fulfilistate",
        "State",
    ],
    "cancel_date": [
        "cancel_date",
        "Cancel Date",
        "cancelled_at",
        "Cancelled At",
    ],
    "cancel_reason": [
        "cancel_reason",
        "Cancel Reason",
        "cancellation_reason",
        "Cancellation Reason",
    ],
    "store_name": [
        "store_name",
        "Store Name",
        "store",
        "Store",
        "merchant",
        "Merchant",
        "shop_name",
    ],
    "category": [
        "category",
        "Category",
        "product_category",
        "Product Category",
    ],
    "product_name": [
        "product_name",
        "Product Name",
        "sku_name",
        "SKU Name",
        "item_name",
    ],
    "amount": [
        "amount",
        "Amount",
        "amount_hkd",
        "Amount HKD",
        "gmv",
        "GMV",
        "order_amount",
        "Order Amount",
        "total_amount",
    ],
}

# Status values treated as cancelled (case-insensitive).
CANCELLED_STATUSES = {
    "cancelled",
    "canceled",
    "cancel",
    "void",
    "voided",
}


def load_env() -> None:
    load_dotenv(ROOT / ".env")


def get_data_dir() -> Path:
    raw = os.getenv("CANCEL_RATE_DATA_DIR", str(DATA_DIR))
    path = Path(raw)
    path.mkdir(parents=True, exist_ok=True)
    return path
