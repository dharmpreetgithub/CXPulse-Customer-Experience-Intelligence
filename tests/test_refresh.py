"""After a deploy the server keeps running, so old cached data and modules must be dropped."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import refresh  # noqa: E402


@pytest.fixture
def project(tmp_path, monkeypatch):
    for d in ("src/cxpulse", "app", "data/processed", "reports", "models"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "data/processed/orders.parquet").write_bytes(b"old")
    real = refresh.fingerprint
    monkeypatch.setattr(refresh, "fingerprint", lambda: real(tmp_path))
    monkeypatch.setattr(refresh, "_seen", None)
    saved = {k: v for k, v in sys.modules.items() if k == "ui" or k.split(".")[0] == "cxpulse"}
    yield tmp_path
    sys.modules.update(saved)


def test_nothing_is_dropped_when_files_are_unchanged(project):
    assert refresh.drop_stale()          # first run in this process
    assert not refresh.drop_stale()


@pytest.mark.parametrize("changed", ["data/processed/orders.parquet", "src/cxpulse/simulator.py", "reports/insights.json"])
def test_changed_files_drop_modules_and_caches(project, changed):
    refresh.drop_stale()
    sys.modules["cxpulse.stale_example"] = object()
    (project / changed).write_bytes(b"new version")
    assert refresh.drop_stale()
    assert "cxpulse.stale_example" not in sys.modules
