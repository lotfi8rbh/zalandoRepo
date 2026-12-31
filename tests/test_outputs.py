"""Report, FAQ and Excel file."""
import re
from pathlib import Path

import pytest
from openpyxl import load_workbook

from src import partner_report as pr
from src.excel_summary import build

FAQ = Path(__file__).resolve().parent.parent / "docs" / "partner_faq.md"


@pytest.fixture(scope="module")
def html(data):
    return pr.build_html(data)


def test_report_shows_uplift_range_and_reason(data, html):
    for metric in ("units", "margin"):
        r = pr.evaluate(data, metric)
        for key in ("uplift", "low", "high"):
            assert pr.pct(r[key]) in html
    assert "Why this happened" in html and "All data is fictional" in html


def test_report_fits_on_one_page(html):
    weasyprint = pytest.importorskip("weasyprint", exc_type=(ImportError, OSError))
    assert len(weasyprint.HTML(string=html).render().pages) == 1


def test_report_has_no_unexplained_jargon(html):
    text = re.sub(r"<style.*?</style>|<[^>]+>", " ", html, flags=re.S).lower()
    for word in ["bootstrap", "elasticity", "confidence interval", "regression", "difference-in-differences",
                 "significant", "kpi", "uplift"]:
        assert word not in text, word


@pytest.mark.parametrize("low, high, expected", [
    (0.02, 0.08, "up"), (-0.08, -0.02, "down"), (-0.02, 0.05, "unclear"),
    (0.0001, 0.08, "unclear"),                              # touches zero: do not oversell it
])
def test_verdict(low, high, expected):
    assert pr.verdict({"low": low, "high": high}) == expected


def test_report_says_so_when_the_price_did_not_work(data):
    """Remove 20% of the sales of the test group after the change: now the brand loses margin."""
    bad = data.copy()
    treated = (bad["group"] == "test") & (bad["period"] == "after")
    for column in ("units", "returns", "revenue", "margin"):
        bad[column] = bad[column].where(~treated, bad[column] * 0.8)
    html = pr.build_html(bad)
    assert "you earned less margin" in html
    assert "not enough to make up for the lower price" in html
    assert "Keep the new price for" not in html


def test_faq_has_8_short_answers():
    parts = re.split(r"^## ", FAQ.read_text(encoding="utf-8"), flags=re.M)[1:]
    assert len(parts) == 8
    for part in parts:
        question, answer = part.split("\n", 1)
        assert question.strip().endswith("?")
        assert 1 <= len(re.findall(r"[.!?](?=\s|$)", answer)) <= 3, question


def test_excel_summary_uses_formulas(data, tmp_path):
    wb = load_workbook(build(data, tmp_path / "test.xlsx"))
    assert wb["Data"].max_row == len(data) + 1
    summary = wb["Summary"]
    for cell in ("B6", "E9", "F6", "B10", "B15", "F24"):
        assert str(summary[cell].value).startswith("="), cell
