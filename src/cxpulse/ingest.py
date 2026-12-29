"""Download the nine Olist CSV files into data/raw (skips files already present)."""
import shutil
import urllib.request

from .config import RAW, RAW_TABLES, SOURCE_URL


def missing_files():
    return [f for f in RAW_TABLES.values() if not (RAW / f).exists()]


def download():
    RAW.mkdir(parents=True, exist_ok=True)
    for name in missing_files():
        print(f"  downloading {name}")
        tmp = RAW / (name + ".part")
        with urllib.request.urlopen(SOURCE_URL + name, timeout=120) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.rename(RAW / name)   # rename last, so an interrupted download is never mistaken for a full one


if __name__ == "__main__":
    download()
