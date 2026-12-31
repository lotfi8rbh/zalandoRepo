# Partner Pricing Test Report

A small tool that checks whether a new price worked for a fashion brand, and explains the result on one page in plain English.

> **All data is fictional.** The brand, articles and sales are made up by a script. This is a personal project and is not connected to any company.

![One-page partner report](docs/report.png)

## Problem

A pricing tool suggests a lower price. The brand asks: "Did I sell more because of the price, or because of the season? And did I earn more or less?" Comparing sales before and after cannot answer this, because sales also change for other reasons.

## Approach

1. **Fictional data with a known answer.** 120 articles, 8 weeks. Half of the articles (chosen at random) get a 10% lower price from week 5. I built in an effect of **+18% units**, so I can check whether the analysis finds it.
2. **Weekly KPIs in SQL** (DuckDB): units, revenue, margin and return rate.
3. **Test evaluation:** growth of the test group compared with growth of the control group (difference-in-differences), with a 95% confidence interval from a bootstrap.
4. **Price elasticity per category:** how strongly shoppers react to price (log-log regression).
5. **One-page report** for the partner, in HTML and PDF, plus an [FAQ](docs/partner_faq.md).
6. **Spreadsheets:** an [Excel summary](reports/price_test_summary.xlsx) made of live formulas and a CSV for a [Google Sheets pivot](docs/google_sheets_guide.md).

## Result

| | Effect of the new price | 95% confidence interval |
|---|---|---|
| Units | **+19.8%** (built in: +18%) | +15.9% to +23.9% |
| Revenue | +10.3% | +6.2% to +14.5% |
| Margin | +3.9% | +0.0% to +7.9% |

- **Why it roughly paid for itself:** with a 10% lower price, each item earns less, so the brand needs about 18% more units to earn the same margin. It got about that.
- **Margin is reported as "no clear change".** The range touches zero, so calling it a win would oversell it.
- **The average hides the decision.** Sneakers gained margin (+7.2%), T-shirts lost margin (-8.6%), and Dresses are still unclear. The advice is therefore different for each category.

## How to run

Needs Python 3.11.

```bash
python3.11 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m src.generate_data          # 1. fictional CSV files in data/
python -m src.kpis                   # 2. weekly KPIs from SQL
python -m src.ab_test                # 3. effect with confidence interval
python -m src.elasticity             # 4. elasticity per category, explained
python -m src.partner_report         # 5. HTML, PDF and docs/report.png
python -m src.excel_summary          # 6. Excel file

pytest                               # all checks
```

The PDF step uses WeasyPrint, which needs [system libraries](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) on macOS and Windows. Without them the HTML report is still created, and you can save it as PDF from the browser.

## Files

| Path | What it does |
|---|---|
| `src/generate_data.py` | creates the fictional data; the known effect is at the top |
| `sql/kpis.sql` | weekly KPIs per group |
| `src/ab_test.py` | test vs control, confidence interval, break-even |
| `src/elasticity.py` | price elasticity and its explanation in words |
| `src/partner_report.py`, `templates/` | one-page report |
| `src/excel_summary.py` | Excel summary with formulas |
| `tests/` | includes: the known effect is found, SQL equals pandas, the report is one page |

## Choices and limits

- **Margin roughly flat:** cost is set to 34.4% of the price, because then +18% units exactly balance a 10% price cut: (100 - 34.4) / (90 - 34.4) = 1.18.
- **The effect differs by category** (built in: Sneakers +25%, Dresses +18%, T-shirts +11%, average +18%), so the report has a real decision to support.
- **Not one lucky seed:** a test repeats the analysis on 20 different random data sets and checks that the average is close to +18%.
- **Margin is simplified:** returned items earn nothing, but shipping, VAT and return handling are left out.
- **Only one price step was tested.** The elasticity should not be used to predict much larger discounts.
- **Categories have only 20 articles per group,** so their ranges are wide. They guide the next step and are not final proof.
- **Not covered:** customers may switch from a control article to a cheaper test article. That would make the effect look bigger than it is.
