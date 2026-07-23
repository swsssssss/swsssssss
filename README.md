# Cancel Rate Dashboard

Streamlit dashboard that measures **order cancel rate** from Looker-exported CSV.

## Pipeline

1. `run_daily.py` downloads (or ingests) order CSV into `data/`
2. `dashboard.py` reads `data/*.csv` and charts cancel rate

Cancel rate formula:

- Order cancel rate = cancelled orders ÷ total orders × 100
- GMV cancel rate = cancelled GMV ÷ total GMV × 100

Cancelled statuses (case-insensitive): `Cancelled`, `Canceled`, `Cancel`, `Void`, `Voided`

## Quick start

```bash
pip install -r requirements.txt
python run_daily.py --skip-download --csv data/sample_orders.csv
streamlit run dashboard.py
```

## Looker download

`run_daily.py` mirrors the daily orchestrator pattern (Looker → CSV → report).

Until Playwright Looker automation is wired in `fetch_looker.py`:

```bash
# Point at an already-exported Looker CSV
export LOOKER_CSV_SOURCE=/path/to/looker_export.csv
python run_daily.py
```

Or pass a path directly:

```bash
python run_daily.py --csv /path/to/orders.csv
```

## CSV columns

Column names are flexible. Logical fields map to common Looker aliases in `config.py`:

| Field | Examples |
| --- | --- |
| status (required) | `status`, `Order Status` |
| order_id | `order_id`, `Order ID` |
| order_date | `order_date`, `Order Date` |
| cancel_date | `cancel_date`, `Cancelled At` |
| cancel_reason | `cancel_reason`, `Cancel Reason` |
| store_name | `store_name`, `Store`, `Merchant` |
| category | `category`, `Product Category` |
| product_name | `product_name`, `SKU Name` |
| amount | `amount_hkd`, `GMV`, `Order Amount` |

Sample data: `data/sample_orders.csv`

## Dashboard views

- KPI cards: cancel rate, cancelled/total, GMV cancel rate, cancelled GMV
- Daily cancel-rate trend
- Breakdown by store / category
- Cancel reason mix
- Top cancelled products
- Sidebar filters: store, category, date range
- Upload CSV or pick from `data/`
