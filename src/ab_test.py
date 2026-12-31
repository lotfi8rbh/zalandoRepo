"""Step 3 - evaluate the price test.

DIFFERENCE-IN-DIFFERENCES, in plain words
    Test articles:     sales before -> after the price change.
    Control articles:  sales before -> after, with NO price change.
    The control group shows what would have happened anyway (season, holidays).
    What the test group did on top of that is the effect of the price.

    uplift = (test after / test before) / (control after / control before) - 1

    We compare growth RATES, not absolute units, because the two groups do not
    sell exactly the same amount to begin with.

    This relies on one assumption: without the price change, both groups would
    have grown at the same rate. The random split makes that plausible.

BOOTSTRAP 95% CONFIDENCE INTERVAL, in plain words
    We only have one test. To see how much luck is in the result, we re-draw the
    articles at random (some appear twice, some not at all), compute the uplift
    again, and repeat this thousands of times. The middle 95% of those results
    is the confidence interval.
    We draw whole ARTICLES, not single days, because the days of one article are
    alike; treating them as independent would make us look too certain.

Run:  python -m src.ab_test
"""
import numpy as np
import pandas as pd
from scipy.stats import bootstrap

from src.generate_data import load

N_RESAMPLES = 5000


def _before_after(df: pd.DataFrame, group: str, metric: str) -> tuple[np.ndarray, np.ndarray]:
    """One total per article: (before, after)."""
    rows = df[df["group"] == group]
    totals = rows.pivot_table(index="article_id", columns="period", values=metric, aggfunc="sum")
    return totals["before"].to_numpy(float), totals["after"].to_numpy(float)


def evaluate(df: pd.DataFrame, metric: str = "units", seed: int = 42) -> dict:
    """Uplift of `metric` caused by the new price, with a 95% confidence interval."""
    test_before, test_after = _before_after(df, "test", metric)
    ctrl_before, ctrl_after = _before_after(df, "control", metric)

    def uplift(test_rows, ctrl_rows, axis=-1):
        # test_rows / ctrl_rows are article positions, e.g. [0, 3, 3, 7, ...]
        test_growth = test_after[test_rows].sum(axis) / test_before[test_rows].sum(axis)
        ctrl_growth = ctrl_after[ctrl_rows].sum(axis) / ctrl_before[ctrl_rows].sum(axis)
        return test_growth / ctrl_growth - 1

    test_rows, ctrl_rows = np.arange(len(test_before)), np.arange(len(ctrl_before))
    ci = bootstrap((test_rows, ctrl_rows), uplift, n_resamples=N_RESAMPLES, vectorized=True,
                   confidence_level=0.95, method="percentile",
                   rng=np.random.default_rng(seed)).confidence_interval
    return {"metric": metric, "uplift": float(uplift(test_rows, ctrl_rows)),
            "low": float(ci.low), "high": float(ci.high)}


def break_even_uplift(df: pd.DataFrame) -> float:
    """Extra units needed so that the new price earns the SAME margin as the old one.

    Example: price 100, cost 34. Margin per item goes from 66 to 56 when the
    price drops to 90. You then need 66 / 56 - 1 = +18% units to stand still.
    """
    test = df[df["group"] == "test"]
    kept_before = (test["units"] - test["returns"]).where(test["period"] == "before", 0)
    new_price = test["article_id"].map(test[test["period"] == "after"].groupby("article_id")["price"].mean())
    old_margin = ((test["price"] - test["cost"]) * kept_before).sum()
    new_margin = ((new_price - test["cost"]) * kept_before).sum()   # same items, new price
    if new_margin <= 0:
        return float("inf")                       # sold below cost: no volume can fix this
    return float(old_margin / new_margin - 1)


if __name__ == "__main__":
    data = load()
    for name in ["units", "revenue", "margin"]:
        r = evaluate(data, name)
        print(f"{name:8s} {r['uplift']:+.1%}  (95% CI {r['low']:+.1%} to {r['high']:+.1%})")
    print(f"break-even: {break_even_uplift(data):+.1%} units needed to keep the margin")
    for cat, part in data.groupby("category"):
        u, m = evaluate(part, "units"), evaluate(part, "margin")
        print(f"{cat:9s} units {u['uplift']:+.1%} ({u['low']:+.1%} to {u['high']:+.1%})   "
              f"margin {m['uplift']:+.1%} ({m['low']:+.1%} to {m['high']:+.1%})")
