"""Step 1 - create FICTIONAL sales data that contains a price effect we know.

Because we choose the true effect ourselves, we can later check whether the
analysis finds it again. Nothing in here is real data from any company.

Run:  python -m src.generate_data
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

SEED = 42                      # same seed = same data every time
BRAND = "Nordlys Studio (fictional)"
START_DATE = "2026-09-07"      # a Monday
N_WEEKS = 8                    # 4 weeks before the price change + 4 weeks after
TEST_START = "2026-10-05"      # first day of the new price (start of week 5)
PRICE_CHANGE = -0.10           # test articles become 10% cheaper
COST_SHARE = 0.344             # cost as a share of price; see README "margin roughly flat"
ARTICLES_PER_GROUP = 20        # per category: 20 test + 20 control

# true_uplift = the extra units caused by the -10% price.
# The three categories sell similar volumes, so the average is +18%.
CATEGORIES = {
    "Sneakers": {"price": 80, "return_rate": 0.30, "true_uplift": 0.25},
    "Dresses":  {"price": 60, "return_rate": 0.40, "true_uplift": 0.18},
    "T-shirts": {"price": 25, "return_rate": 0.20, "true_uplift": 0.11},
}

# Things that move sales for BOTH groups and have nothing to do with our price.
WEEKLY_GROWTH = 0.03                                      # autumn season picks up
WEEKDAY_FACTOR = [0.9, 0.9, 0.9, 1.0, 1.0, 1.1, 1.2]      # Monday ... Sunday


def generate(seed: int = SEED) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (articles, daily_sales)."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(START_DATE, periods=N_WEEKS * 7)
    week_index = np.arange(len(dates)) // 7               # 0 ... 7
    is_after = dates >= TEST_START                        # True from week 5 on
    # Shared demand pattern: seasonal growth x weekday pattern
    calendar = (1 + WEEKLY_GROWTH) ** week_index * np.array(WEEKDAY_FACTOR)[dates.day_of_week]

    articles, sales = [], []
    for category, info in CATEGORIES.items():
        # Random split inside each category, so both groups are comparable.
        groups = rng.permutation(["test", "control"] * ARTICLES_PER_GROUP)
        for group in groups:
            article_id = f"ART-{len(articles) + 1:03d}"
            base_price = round(info["price"] * rng.uniform(0.8, 1.2), 2)
            cost = round(base_price * COST_SHARE, 2)
            articles.append((article_id, BRAND, category, base_price, cost))

            # Only test articles, and only after the start date, get the new price.
            treated = is_after & (group == "test")
            price = np.where(treated, round(base_price * (1 + PRICE_CHANGE), 2), base_price)

            # Expected units = article popularity x calendar x price effect
            popularity = rng.lognormal(mean=np.log(15), sigma=0.35)
            # Each article also drifts a little by itself (bad photo, sold-out size...).
            drift = np.where(is_after, rng.normal(1, 0.05), 1)
            expected = popularity * calendar * drift * np.where(treated, 1 + info["true_uplift"], 1)

            units = rng.poisson(expected)                 # random day-to-day noise
            returns = rng.binomial(units, info["return_rate"])
            sales.append(pd.DataFrame({
                "date": dates, "article_id": article_id, "price": price,
                "units": units, "returns": returns, "group": group,
            }))

    articles = pd.DataFrame(articles, columns=["article_id", "brand", "category", "base_price", "cost"])
    return articles, pd.concat(sales, ignore_index=True)


def add_metrics(articles: pd.DataFrame, sales: pd.DataFrame) -> pd.DataFrame:
    """Join both tables and add the columns every later step needs."""
    df = sales.merge(articles, on="article_id", validate="many_to_one")
    df["date"] = pd.to_datetime(df["date"])
    df["week"] = (df["date"] - df["date"].min()).dt.days // 7 + 1
    df["period"] = np.where(df["date"] >= TEST_START, "after", "before")
    kept = df["units"] - df["returns"]                    # returned items earn nothing
    df["revenue"] = (df["price"] * kept).round(2)
    df["margin"] = ((df["price"] - df["cost"]) * kept).round(2)
    return df


def load() -> pd.DataFrame:
    """Read the two CSV files and return the joined table."""
    return add_metrics(pd.read_csv(DATA_DIR / "articles.csv"), pd.read_csv(DATA_DIR / "daily_sales.csv"))


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    articles, sales = generate()
    articles.to_csv(DATA_DIR / "articles.csv", index=False)
    sales.to_csv(DATA_DIR / "daily_sales.csv", index=False)
    # One flat table: easiest format for a Google Sheets pivot.
    add_metrics(articles, sales).to_csv(DATA_DIR / "google_sheets_export.csv", index=False)
    print(f"FICTIONAL data written: {len(articles)} articles, {len(sales)} daily rows -> {DATA_DIR}")


if __name__ == "__main__":
    main()
