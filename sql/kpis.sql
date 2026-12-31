-- Step 2 - weekly KPIs for test and control (DuckDB).
-- All data is fictional. Input tables: daily_sales, articles.
-- "group" is in double quotes because GROUP is a reserved word in SQL.

WITH sales AS (
    SELECT
        s."group",
        -- Week 1 starts on the first day in the data; every 7 days is a new week
        date_diff('day', MIN(CAST(s.date AS DATE)) OVER (), CAST(s.date AS DATE)) // 7 + 1 AS week,
        s.units,
        s.returns,
        s.price,
        a.cost,
        s.units - s.returns AS kept_units          -- returned items earn nothing
    FROM daily_sales AS s
    JOIN articles    AS a ON a.article_id = s.article_id
)
SELECT
    "group",
    week,
    SUM(units)                                        AS units,
    SUM(returns)                                      AS returns,
    ROUND(SUM(price * kept_units), 2)                 AS revenue,
    ROUND(SUM((price - cost) * kept_units), 2)        AS margin,
    ROUND(SUM(returns) * 1.0 / NULLIF(SUM(units), 0), 4) AS return_rate
FROM sales
GROUP BY "group", week
ORDER BY "group", week;
