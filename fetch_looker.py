"""Looker CSV download adapter.

Wire this to your existing Playwright / Looker export when ready.
Until then, `download_csv` copies or returns the latest local CSV so
`run_daily.py` and the dashboard can share the same data folder.
"""

from __future__ import annotations

import logging
import os
import shutil
from datetime import datetime
from pathlib import Path

from config import DEFAULT_CSV, get_data_dir

log = logging.getLogger("fetch_looker")


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def download_csv(*, headed: bool = False, debug: bool = False) -> Path:
    """Download order CSV from Looker into `data/`.

    Integration points (replace stub body with real Looker automation):
    - Login / SSO
    - Open Look / Explore
    - Export CSV
    - Save under get_data_dir() with timestamped filename

    Env:
      LOOKER_CSV_SOURCE — optional path to an already-exported CSV to ingest
      PREORDER_HEADLESS — used by callers; ignored in stub
    """
    _ = headed, debug
    data_dir = get_data_dir()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = data_dir / f"orders_{stamp}.csv"

    source = os.getenv("LOOKER_CSV_SOURCE")
    if source:
        src = Path(source)
        if not src.exists():
            raise FileNotFoundError(f"LOOKER_CSV_SOURCE not found: {src}")
        shutil.copy2(src, dest)
        log.info("Ingested LOOKER_CSV_SOURCE → %s", dest)
        return dest

    if DEFAULT_CSV.exists():
        shutil.copy2(DEFAULT_CSV, dest)
        log.warning(
            "Looker download not configured; copied sample CSV to %s. "
            "Set LOOKER_CSV_SOURCE or implement Playwright export in fetch_looker.download_csv.",
            dest,
        )
        return dest

    raise RuntimeError(
        "No Looker download configured and sample CSV missing. "
        "Place a CSV in data/ or set LOOKER_CSV_SOURCE."
    )
