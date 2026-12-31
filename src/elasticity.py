"""Step 4 - price elasticity per category.

Elasticity = by how many % do units change when the price goes up by 1%?
    -1.8 means: price +1% -> units about -1.8%; price -1% -> units about +1.8%.
    Beyond -1 (e.g. -1.8): shoppers react strongly, so a lower price raises revenue.
    Between -1 and 0:      shoppers react weakly, so a lower price loses revenue.

LOG-LOG REGRESSION
    log(units) = article level + week level + elasticity * log(price)
    With logs on both sides, the slope is directly "% per %", i.e. the elasticity.
    - "article level": a bestseller sells more than a niche item at any price.
    - "week level":    season effects that hit every article in the same week.
    Without these two, we would mix up "cheap" with "popular" or "autumn".

Limit: the data contains only one price step (-10%), so do not use the number
to predict very different prices, such as -40%.

Run:  python -m src.elasticity
"""
import numpy as np
import pandas as pd

from src.generate_data import load


def estimate(df: pd.DataFrame) -> float:
    """Elasticity for the rows in df."""
    weekly = df.groupby(["article_id", "week"], as_index=False).agg(
        units=("units", "sum"), price=("price", "mean"))
    weekly = weekly[weekly["units"] > 0]                       # log(0) does not exist
    if (weekly.groupby("article_id")["price"].nunique() <= 1).all():
        raise ValueError("Prices never changed, so elasticity cannot be measured.")

    # Columns of the regression: log(price), one 0/1 column per article, one per week
    x = np.column_stack([
        np.log(weekly["price"]),
        pd.get_dummies(weekly["article_id"], dtype=float),
        pd.get_dummies(weekly["week"], dtype=float).iloc[:, 1:],   # drop one: week 1 is the baseline
    ])
    coefficients, *_ = np.linalg.lstsq(x, np.log(weekly["units"]), rcond=None)
    return float(coefficients[0])                              # first column = log(price)


def by_category(df: pd.DataFrame) -> dict[str, float]:
    return {category: estimate(part) for category, part in df.groupby("category")}


def explain(elasticity: float) -> str:
    """Turn the number into a sentence a brand partner understands."""
    change = f"a 1% lower price brings about {abs(elasticity):.1f}% more units"
    if elasticity >= 0:
        return "no sign that a lower price brings more units"
    if elasticity < -1:
        return f"{change}: shoppers react strongly to price"
    return f"{change}: shoppers react weakly to price"


if __name__ == "__main__":
    for name, value in by_category(load()).items():
        print(f"{name:9s} elasticity {value:.2f} -> {explain(value)}")
