"""Cancel rate metrics from pre-order / order CSV."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from config import CANCELLED_STATUSES, COLUMN_ALIASES, DEFAULT_CSV


def _resolve_columns(df: pd.DataFrame) -> dict[str, str]:
    """Map logical field names to actual CSV columns."""
    lower = {c.lower().strip(): c for c in df.columns}
    resolved: dict[str, str] = {}
    for logical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            key = alias.lower().strip()
            if key in lower:
                resolved[logical] = lower[key]
                break
    return resolved


def _is_cancelled(status: Any) -> bool:
    if status is None or (isinstance(status, float) and pd.isna(status)):
        return False
    return str(status).strip().lower() in CANCELLED_STATUSES


def load_orders(csv_path: str | Path | None = None) -> pd.DataFrame:
    """Load and normalise order CSV for cancel-rate analysis."""
    path = Path(csv_path) if csv_path else DEFAULT_CSV
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")

    df = pd.read_csv(path)
    cols = _resolve_columns(df)
    if "status" not in cols:
        raise ValueError(
            "CSV must include an order status column "
            f"(tried: {COLUMN_ALIASES['status']}). Found: {list(df.columns)}"
        )

    out = pd.DataFrame()
    out["status"] = df[cols["status"]].astype(str)
    out["is_cancelled"] = out["status"].map(_is_cancelled)

    if "order_id" in cols:
        out["order_id"] = df[cols["order_id"]].astype(str)
    else:
        out["order_id"] = df.index.astype(str)

    if "order_date" in cols:
        out["order_date"] = pd.to_datetime(df[cols["order_date"]], errors="coerce")
    else:
        out["order_date"] = pd.NaT

    if "cancel_date" in cols:
        out["cancel_date"] = pd.to_datetime(df[cols["cancel_date"]], errors="coerce")
    else:
        out["cancel_date"] = pd.NaT

    if "cancel_reason" in cols:
        out["cancel_reason"] = df[cols["cancel_reason"]].fillna("Unknown").astype(str)
    else:
        out["cancel_reason"] = "Unknown"

    if "store_name" in cols:
        out["store_name"] = df[cols["store_name"]].fillna("Unknown").astype(str)
    else:
        out["store_name"] = "Unknown"

    if "category" in cols:
        out["category"] = df[cols["category"]].fillna("Unknown").astype(str)
    else:
        out["category"] = "Unknown"

    if "product_name" in cols:
        out["product_name"] = df[cols["product_name"]].fillna("Unknown").astype(str)
    else:
        out["product_name"] = "Unknown"

    if "amount" in cols:
        out["amount"] = pd.to_numeric(df[cols["amount"]], errors="coerce").fillna(0.0)
    else:
        out["amount"] = 0.0

    return out


def filter_orders(
    df: pd.DataFrame,
    *,
    start_date: pd.Timestamp | None = None,
    end_date: pd.Timestamp | None = None,
    stores: list[str] | None = None,
    categories: list[str] | None = None,
) -> pd.DataFrame:
    out = df.copy()
    if start_date is not None and out["order_date"].notna().any():
        out = out[out["order_date"] >= pd.Timestamp(start_date)]
    if end_date is not None and out["order_date"].notna().any():
        out = out[out["order_date"] <= pd.Timestamp(end_date)]
    if stores:
        out = out[out["store_name"].isin(stores)]
    if categories:
        out = out[out["category"].isin(categories)]
    return out


def summary_metrics(df: pd.DataFrame) -> dict[str, float | int]:
    total = len(df)
    cancelled = int(df["is_cancelled"].sum())
    active = total - cancelled
    total_gmv = float(df["amount"].sum())
    cancelled_gmv = float(df.loc[df["is_cancelled"], "amount"].sum())

    order_rate = (cancelled / total * 100.0) if total else 0.0
    gmv_rate = (cancelled_gmv / total_gmv * 100.0) if total_gmv else 0.0

    return {
        "total_orders": total,
        "cancelled_orders": cancelled,
        "active_orders": active,
        "cancel_rate_pct": round(order_rate, 2),
        "total_gmv": round(total_gmv, 2),
        "cancelled_gmv": round(cancelled_gmv, 2),
        "gmv_cancel_rate_pct": round(gmv_rate, 2),
    }


def cancel_rate_by(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=[group_col, "total_orders", "cancelled_orders", "cancel_rate_pct", "cancelled_gmv"]
        )

    grouped = df.groupby(group_col, dropna=False)
    rows = []
    for key, part in grouped:
        m = summary_metrics(part)
        rows.append(
            {
                group_col: key,
                "total_orders": m["total_orders"],
                "cancelled_orders": m["cancelled_orders"],
                "cancel_rate_pct": m["cancel_rate_pct"],
                "cancelled_gmv": m["cancelled_gmv"],
                "total_gmv": m["total_gmv"],
                "gmv_cancel_rate_pct": m["gmv_cancel_rate_pct"],
            }
        )
    out = pd.DataFrame(rows)
    return out.sort_values("cancel_rate_pct", ascending=False).reset_index(drop=True)


def daily_trend(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or df["order_date"].isna().all():
        return pd.DataFrame(
            columns=["order_date", "total_orders", "cancelled_orders", "cancel_rate_pct"]
        )

    tmp = df.dropna(subset=["order_date"]).copy()
    tmp["order_day"] = tmp["order_date"].dt.floor("D")
    rows = []
    for day, part in tmp.groupby("order_day"):
        m = summary_metrics(part)
        rows.append(
            {
                "order_date": day,
                "total_orders": m["total_orders"],
                "cancelled_orders": m["cancelled_orders"],
                "cancel_rate_pct": m["cancel_rate_pct"],
                "gmv_cancel_rate_pct": m["gmv_cancel_rate_pct"],
            }
        )
    return pd.DataFrame(rows).sort_values("order_date").reset_index(drop=True)


def top_cancelled_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    cancelled = df[df["is_cancelled"]]
    if cancelled.empty:
        return pd.DataFrame(columns=["product_name", "cancelled_orders", "cancelled_gmv"])
    out = (
        cancelled.groupby("product_name", dropna=False)
        .agg(cancelled_orders=("order_id", "count"), cancelled_gmv=("amount", "sum"))
        .reset_index()
        .sort_values("cancelled_orders", ascending=False)
        .head(n)
        .reset_index(drop=True)
    )
    out["cancelled_gmv"] = out["cancelled_gmv"].round(2)
    return out
