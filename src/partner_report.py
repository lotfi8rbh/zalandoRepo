"""Step 5 - turn the test result into a one-page report for the brand partner.

Run:  python -m src.partner_report                 (first brand in the data)
      python -m src.partner_report --brand "Name"  (another brand)

Writes reports/partner_report.html, reports/partner_report.pdf, docs/report.png
"""
import argparse
import base64
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                    # draw to a file, no window needed
import matplotlib.pyplot as plt
import pandas as pd
from jinja2 import Environment, FileSystemLoader

from src.ab_test import break_even_uplift, evaluate
from src.elasticity import by_category
from src.generate_data import load

ROOT = Path(__file__).resolve().parent.parent
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e3e3e3"

# We only say "up" or "down" when the whole range is at least 0.5 points away
# from zero. A range such as "0.0% to 7.9%" is too close to call.
CLEAR_MARGIN = 0.005


def verdict(result: dict) -> str:
    """'up', 'down' or 'unclear', based on the confidence interval, not the single number."""
    if result["low"] > CLEAR_MARGIN:
        return "up"
    if result["high"] < -CLEAR_MARGIN:
        return "down"
    return "unclear"


def pct(x: float) -> str:
    return f"{x:+.1%}"


def headline(units: str, margin: str) -> str:
    """One sentence for a busy reader. Margin decides, because margin pays the bills."""
    if margin == "up":
        return "The new price worked: you earned more margin."
    if margin == "down":
        extra = "You sold more, but" if units == "up" else "The new price did not work:"
        return f"{extra} you earned less margin."
    if units == "up":
        return "You sold clearly more, and we see no clear change in margin."
    return "The test shows no clear effect yet."


def why_text(df: pd.DataFrame, units: dict, margin: dict) -> str:
    """Plain-English reason why the recommendation worked or not."""
    test = df[df["group"] == "test"]
    prices = test.groupby(["article_id", "period"])["price"].mean().unstack()
    change = (prices["after"] / prices["before"] - 1).mean()
    if change >= 0:
        # A higher price earns more per item, so "extra units needed" does not apply.
        return (f"The tool suggested a {change:.0%} higher price. Each item then earns more, but fewer may be sold. "
                f"Units changed by {pct(units['uplift'])} and total margin by {pct(margin['uplift'])}.")
    needed = break_even_uplift(df)
    start = (f"The tool suggested a {abs(change):.0%} lower price. Each item then earns you less, so you need "
             f"about {needed:.0%} more units just to earn the same margin as before. ")
    got = f"The test brought {pct(units['uplift'])} units"
    endings = {
        "up": "more than enough to make up for the lower price.",
        "down": "not enough to make up for the lower price.",
        "unclear": "about what was needed, so the lower price roughly paid for itself.",
    }
    return start + f"{got}: {endings[verdict(margin)]}"


def kpi_rows(df: pd.DataFrame, effects: dict) -> list[dict]:
    """KPI table: before and after for both groups, plus the effect of the price."""
    t = df.groupby(["group", "period"])[["units", "returns", "revenue", "margin"]].sum()
    rows = []
    for name, label, money in [("units", "Units sold", ""), ("revenue", "Revenue", "€"), ("margin", "Margin", "€")]:
        e = effects[name]
        cells = [f"{money}{t.loc[(g, p), name]:,.0f}" for g in ("test", "control") for p in ("before", "after")]
        rows.append({"label": label, "cells": cells, "effect": pct(e["uplift"]),
                     "range": f"{pct(e['low'])} to {pct(e['high'])}"})
    rate = t["returns"] / t["units"]
    cells = [f"{rate[(g, p)]:.1%}" for g in ("test", "control") for p in ("before", "after")]
    diff = (rate["test", "after"] - rate["test", "before"]) - (rate["control", "after"] - rate["control", "before"])
    rows.append({"label": "Return rate", "cells": cells, "effect": f"{diff * 100:+.1f} points", "range": "not tested"})
    return rows


def category_rows(df: pd.DataFrame) -> list[dict]:
    """Advice per category, based on the margin range."""
    advice = {"up": "Keep the new price", "down": "Go back to the old price", "unclear": "Keep testing"}
    elasticity = by_category(df)
    rows = []
    for category, part in df.groupby("category"):
        units, margin = evaluate(part, "units"), evaluate(part, "margin")
        rows.append({
            "category": category,
            "units": pct(units["uplift"]),
            "margin": pct(margin["uplift"]),
            "range": f"{pct(margin['low'])} to {pct(margin['high'])}",
            "sensitivity": f"{abs(elasticity[category]):.1f}% more units" if elasticity[category] < 0 else "no extra units",
            "advice": advice[verdict(margin)],
            "order": margin["uplift"],
        })
    return sorted(rows, key=lambda r: -r["order"])          # best result first


def next_steps(rows: list[dict]) -> list[str]:
    text = {
        "Keep the new price": "Keep the new price for {}. We check units and margin again in two weeks.",
        "Keep testing": "Keep testing {} for four more weeks. The range is still too wide to decide.",
        "Go back to the old price": "Go back to the old price for {}. The extra sales did not cover the lower price.",
    }
    steps = []
    for advice, sentence in text.items():
        names = [r["category"] for r in rows if r["advice"] == advice]
        if names:
            steps.append(sentence.format(" and ".join(names)))
    return steps + ["Book a 30-minute call with us to go through this page and agree on the changes."]


def chart(df: pd.DataFrame) -> str:
    """Weekly units, indexed so that the average week before the change = 100."""
    weekly = df.groupby(["week", "group"])["units"].sum().unstack()
    first_after = df.loc[df["period"] == "after", "week"].min()
    index = weekly / weekly.loc[: first_after - 1].mean() * 100

    fig, ax = plt.subplots(figsize=(7.2, 2.25), dpi=200)
    for group, color, label in [("test", BLUE, "New price"), ("control", ORANGE, "Old price")]:
        ax.plot(index.index, index[group], color=color, lw=2, solid_capstyle="round")
        ax.plot(index.index[-1], index[group].iloc[-1], "o", ms=8, color=color, mec="white", mew=1.5)
        ax.annotate(f"{label}: {index[group].iloc[-1]:.0f}", (index.index[-1], index[group].iloc[-1]),
                    xytext=(9, 0), textcoords="offset points", va="center", fontsize=8.5, color=INK)
    ax.axvline(first_after - 0.5, color=MUTED, lw=1.2, ls=(0, (5, 3)))
    ax.text(first_after - 0.58, index.max().max(), "Price change", ha="right", va="top", fontsize=8.5, color=MUTED)
    ax.set_xticks(index.index, [f"Week {w}" for w in index.index])
    ax.set_xlim(index.index[0] - 0.2, index.index[-1] + 0.12)    # end labels sit right of the plot
    ax.grid(axis="y", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelsize=8.5, labelcolor=MUTED)
    ax.spines[:].set_visible(False)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode()     # image is stored inside the HTML


def build_html(df: pd.DataFrame) -> str:
    """df = joined sales data of ONE brand."""
    effects = {m: evaluate(df, m) for m in ("units", "revenue", "margin")}
    categories = category_rows(df)
    dates = df.groupby("period")["date"].agg(["min", "max"])
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    return env.get_template("partner_report.html").render(
        brand=df["brand"].iloc[0],
        before=f"{dates.loc['before', 'min']:%d %b} to {dates.loc['before', 'max']:%d %b %Y}",
        after=f"{dates.loc['after', 'min']:%d %b} to {dates.loc['after', 'max']:%d %b %Y}",
        n_test=df.loc[df["group"] == "test", "article_id"].nunique(),
        n_control=df.loc[df["group"] == "control", "article_id"].nunique(),
        headline=headline(verdict(effects["units"]), verdict(effects["margin"])),
        effects={k: {"value": pct(e["uplift"]), "low": pct(e["low"]), "high": pct(e["high"])} for k, e in effects.items()},
        why=why_text(df, effects["units"], effects["margin"]),
        kpis=kpi_rows(df, effects),
        chart=chart(df),
        categories=categories,
        steps=next_steps(categories),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the one-page partner report.")
    parser.add_argument("--brand", help="brand name as written in articles.csv")
    brand = parser.parse_args().brand

    data = load()
    brands = sorted(data["brand"].unique())
    brand = brand or brands[0]
    if brand not in brands:
        parser.error(f"unknown brand {brand!r}. Available: {', '.join(brands)}")

    html = build_html(data[data["brand"] == brand])
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "partner_report.html").write_text(html, encoding="utf-8")
    print("written: reports/partner_report.html")

    # PDF needs WeasyPrint, which uses system libraries. Without them the HTML still works.
    try:
        import pypdfium2
        from weasyprint import HTML
    except (ImportError, OSError) as error:
        print(f"PDF skipped ({error}). Open the HTML in a browser and use Print > Save as PDF.")
        return
    pdf_path = ROOT / "reports" / "partner_report.pdf"
    HTML(string=html).write_pdf(pdf_path)
    pdf = pypdfium2.PdfDocument(pdf_path)
    pdf[0].render(scale=2).to_pil().save(ROOT / "docs" / "report.png")
    print(f"written: reports/partner_report.pdf ({len(pdf)} page), docs/report.png")


if __name__ == "__main__":
    main()
