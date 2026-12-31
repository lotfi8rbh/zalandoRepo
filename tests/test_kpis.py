import pytest

from src.kpis import weekly_kpis


def test_sql_matches_pandas(raw, data):
    sql = weekly_kpis(*raw).set_index(["group", "week"])
    expected = data.groupby(["group", "week"])[["units", "returns", "revenue", "margin"]].sum()
    expected["return_rate"] = expected["returns"] / expected["units"]
    assert len(sql) == 2 * 8
    for column in expected:
        # small tolerance: pandas rounds each row to cents, SQL rounds the total
        assert sql[column].to_list() == pytest.approx(expected[column].to_list(), rel=1e-4, abs=1e-4), column
