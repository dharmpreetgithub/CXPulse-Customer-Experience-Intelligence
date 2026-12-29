import sys
from pathlib import Path

import duckdb
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cxpulse.config import DB_PATH, PROCESSED  # noqa: E402


@pytest.fixture(scope="session")
def con():
    """The built warehouse. It is not in Git, so a fresh clone skips these tests until the pipeline has run."""
    if not DB_PATH.exists():
        pytest.skip("Warehouse not built. Run: python run_pipeline.py")
    c = duckdb.connect(str(DB_PATH), read_only=True)
    yield c
    c.close()


@pytest.fixture(scope="session")
def orders():
    return pd.read_parquet(PROCESSED / "orders.parquet")
