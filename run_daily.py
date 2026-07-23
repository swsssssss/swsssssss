"""Daily orchestrator: download CSV from Looker → ready for cancel-rate dashboard.

Background: this script's main job is downloading Looker data into `data/`.
Open the dashboard afterwards with: streamlit run dashboard.py
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from cancel_rate import load_orders, summary_metrics
from config import load_env
from fetch_looker import download_csv, setup_logging as setup_fetch_logging


def main() -> int:
    p = argparse.ArgumentParser(
        description="Daily Cancel Rate: Looker download + summary (dashboard reads data/*.csv)"
    )
    p.add_argument("--headed", action="store_true", help="Show browser (when Looker automation is wired)")
    p.add_argument("--debug", action="store_true", help="Verbose / debug logging")
    p.add_argument("--skip-download", action="store_true", help="Use existing CSV only")
    p.add_argument("--csv", help="Explicit CSV path")
    args = p.parse_args()

    load_env()
    setup_fetch_logging(verbose=args.debug)
    log = logging.getLogger("cancel_rate_daily")

    csv_path: str | None = args.csv
    try:
        if not args.skip_download and not args.csv:
            headed = args.headed or os.getenv("PREORDER_HEADLESS", "true").lower() == "false"
            csv_path = str(download_csv(headed=headed, debug=args.debug))
            log.info("Downloaded: %s", csv_path)
        elif args.skip_download and not csv_path:
            data = Path(__file__).resolve().parent / "data"
            csvs = sorted(data.glob("*.csv"), key=lambda x: x.stat().st_mtime, reverse=True)
            if not csvs:
                raise FileNotFoundError("No CSV in data/; run without --skip-download or pass --csv")
            csv_path = str(csvs[0])
            log.info("Using existing CSV: %s", csv_path)

        df = load_orders(csv_path)
        metrics = summary_metrics(df)
        log.info(
            "Cancel rate %.2f%% (%s / %s orders); GMV cancel rate %.2f%%",
            metrics["cancel_rate_pct"],
            metrics["cancelled_orders"],
            metrics["total_orders"],
            metrics["gmv_cancel_rate_pct"],
        )
        print(
            f"OK csv={csv_path} cancel_rate={metrics['cancel_rate_pct']}% "
            f"cancelled={metrics['cancelled_orders']}/{metrics['total_orders']}"
        )
        print("Open dashboard: streamlit run dashboard.py")
        return 0
    except Exception as exc:
        log.exception("Daily job failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
