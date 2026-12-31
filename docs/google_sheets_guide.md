# Google Sheets: pivot table and chart by hand

Takes about 10 minutes. All data is fictional.

## 1. Import
1. Open a blank sheet at [sheets.new](https://sheets.new).
2. **File > Settings > Locale: United States**. With a German locale, `59.99` is read as text because German uses a decimal comma.
3. **File > Import > Upload** `data/google_sheets_export.csv`, then choose **Replace current sheet**.

## 2. Pivot table
1. Click a cell in the data, then **Insert > Pivot table > New sheet**.
2. **Rows:** `week`. **Columns:** `group`. **Values:** `units`, summarised by **SUM**.
3. Check your result against these totals:

| week | control | test |
|---|---|---|
| 1 | 6,881 | 7,048 |
| 4 | 7,547 | 8,004 |
| 5 (new price starts) | 7,722 | 9,529 |
| 8 | 8,649 | 10,712 |
| **Total** | **61,553** | **70,858** |

## 3. Chart
1. Select the week, control and test columns **without** the Grand Total row and column.
2. **Insert > Chart > Line chart**. Title: `Units per week, test vs control (fictional data)`.

What you should see: both lines rise slowly, and the test line jumps in week 5.

## 4. Screenshot
Save it as `docs/google_sheets_pivot.png` and add this line to the README under "Result":

```
![Google Sheets pivot and chart](docs/google_sheets_pivot.png)
```
