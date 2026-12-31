"""Step 7 - Excel file with a Summary tab made of live formulas.

Python only writes the raw rows and the formula TEXT. Excel does the maths, so
anyone can click a cell and see where a number comes from.

Run:  python -m src.excel_summary
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from src.generate_data import load

OUTPUT = Path(__file__).resolve().parent.parent / "reports" / "price_test_summary.xlsx"
COLUMNS = ["date", "week", "period", "group", "category", "article_id",
           "price", "cost", "units", "returns", "revenue", "margin"]
METRICS = {"Units": "units", "Returns": "returns", "Revenue (€)": "revenue", "Margin (€)": "margin"}
BOLD, HEADER = Font(bold=True), PatternFill("solid", fgColor="E8EEF6")


def build(df: pd.DataFrame, path: Path = OUTPUT) -> Path:
    wb = Workbook()
    ws, data = wb.active, wb.create_sheet("Data")
    ws.title = "Summary"

    data.append(COLUMNS)
    for row in df[COLUMNS].astype({"date": object}).itertuples(index=False):
        data.append(list(row))
    for cell in data["A"][1:]:
        cell.number_format = "yyyy-mm-dd"
    data.freeze_panes = "A2"
    last = len(df) + 1

    def col(name: str) -> str:
        """Data range of one column, e.g. Data!$I$2:$I$6721"""
        letter = chr(ord("A") + COLUMNS.index(name))
        return f"Data!${letter}$2:${letter}${last}"

    def header(row: int, labels: list[str]) -> None:
        for i, label in enumerate(labels, start=1):
            cell = ws.cell(row, i, label)
            cell.font, cell.fill = BOLD, HEADER

    ws["A1"] = "Price test summary"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "All data is fictional. Every number below is a formula on the Data tab."

    # Table 1: totals. Rows 5 and 6 hold the group and period names that SUMIFS looks up.
    header(4, ["Totals", "Test", "Test", "Control", "Control", "Effect of price"])
    header(5, ["", "before", "after", "before", "after", "(after/before test) / (after/before control) - 1"])
    for r, (label, metric) in enumerate(METRICS.items(), start=6):
        ws.cell(r, 1, label)
        for c, letter in enumerate("BCDE", start=2):
            ws.cell(r, c, f"=SUMIFS({col(metric)},{col('group')},{letter}$4,{col('period')},{letter}$5)").number_format = "#,##0"
        if metric != "returns":
            ws.cell(r, 6, f"=(C{r}/B{r})/(E{r}/D{r})-1").number_format = "+0.0%;-0.0%"
    ws["A10"] = "Return rate"
    for letter in "BCDE":
        ws[f"{letter}10"] = f"={letter}7/{letter}6"
        ws[f"{letter}10"].number_format = "0.0%"

    # Table 2: units and margin effect per category
    header(13, ["Units by category", "Test", "Test", "Control", "Control", "Effect of price"])
    header(20, ["Margin by category", "Test", "Test", "Control", "Control", "Effect of price"])
    for top, metric in [(13, "units"), (20, "margin")]:
        header(top + 1, ["", "before", "after", "before", "after", ""])
        for r, category in enumerate(sorted(df["category"].unique()), start=top + 2):
            ws.cell(r, 1, category)
            for c, letter in enumerate("BCDE", start=2):
                ws.cell(r, c, f"=SUMIFS({col(metric)},{col('category')},$A{r},{col('group')},{letter}${top},"
                              f"{col('period')},{letter}${top + 1})").number_format = "#,##0"
            ws.cell(r, 6, f"=(C{r}/B{r})/(E{r}/D{r})-1").number_format = "+0.0%;-0.0%"

    ws.column_dimensions["A"].width = 22
    for letter in "BCDE":
        ws.column_dimensions[letter].width = 13
    ws.column_dimensions["F"].width = 46
    data.column_dimensions["A"].width = 12
    path.parent.mkdir(exist_ok=True)
    wb.save(path)
    return path


if __name__ == "__main__":
    print(f"written: {build(load())}")
