"""Build and query the local DuckDB warehouse."""
import duckdb

from .config import DB_PATH, PROCESSED, RAW, RAW_TABLES, SQL


def load_raw(con):
    for table, filename in RAW_TABLES.items():
        path = (RAW / filename).as_posix()
        # Everything is read as text: typing happens in sql/01_staging.sql, where it is visible.
        con.execute(
            f"CREATE OR REPLACE TABLE {table} AS "
            f"SELECT * FROM read_csv('{path}', header=true, all_varchar=true, quote='\"', escape='\"')"
        )


def run_sql_file(con, path):
    con.execute(path.read_text(encoding="utf-8"))


def build():
    """Create the warehouse from CSV. Returns an open connection."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    load_raw(con)
    for name in ("01_staging.sql", "02_marts.sql", "03_model_features.sql", "04_recovery_features.sql"):
        if (SQL / name).exists():
            run_sql_file(con, SQL / name)
    return con


def query(con, name):
    """Run a reusable analysis query from sql/analysis and return a DataFrame."""
    return con.execute((SQL / "analysis" / f"{name}.sql").read_text(encoding="utf-8")).df()
