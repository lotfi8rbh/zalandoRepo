"""Step 2 - run sql/kpis.sql with DuckDB (a small database that runs inside Python).

Run:  python -m src.kpis
"""
from pathlib import Path

import duckdb
import pandas as pd

from src.generate_data import DATA_DIR

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "kpis.sql"


def weekly_kpis(articles: pd.DataFrame, sales: pd.DataFrame) -> pd.DataFrame:
    with duckdb.connect() as con:                 # in-memory database
        con.register("articles", articles)        # make the DataFrames visible as SQL tables
        con.register("daily_sales", sales)
        return con.execute(SQL_FILE.read_text(encoding="utf-8")).df()


if __name__ == "__main__":
    print(weekly_kpis(pd.read_csv(DATA_DIR / "articles.csv"),
                      pd.read_csv(DATA_DIR / "daily_sales.csv")).to_string(index=False))
