"""Keep a running server in step with the files on disk.

A host such as Streamlit Cloud updates the files after a push without restarting the process. Cached tables and
imported modules then belong to the old version, and pages fail when old and new meet."""
import sys
import threading
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
WATCHED = ("src/cxpulse/*.py", "app/ui.py", "data/processed/*.parquet", "reports/*", "models/*")
_lock = threading.Lock()
_seen = None


def fingerprint(root=ROOT):
    files = sorted(p for pattern in WATCHED for p in root.glob(pattern) if p.is_file())
    return tuple((str(p), s.st_mtime_ns, s.st_size) for p in files for s in [p.stat()])


def drop_stale():
    """Clear caches and project modules when a watched file changed. Returns True if it did."""
    global _seen
    with _lock:
        now = fingerprint()
        if now == _seen:
            return False
        for name in [m for m in sys.modules if m == "ui" or m.split(".")[0] == "cxpulse"]:
            del sys.modules[name]
        st.cache_data.clear()
        st.cache_resource.clear()
        _seen = now
        return True
