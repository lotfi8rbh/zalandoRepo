import pandas as pd

from src.generate_data import DATA_DIR, generate


def test_shape_and_columns(raw):
    articles, sales = raw
    assert list(articles.columns) == ["article_id", "brand", "category", "base_price", "cost"]
    assert list(sales.columns) == ["date", "article_id", "price", "units", "returns", "group"]
    assert len(articles) == 120
    assert len(sales) == 120 * 56                         # 8 weeks x 7 days
    assert not sales.duplicated(["date", "article_id"]).any()
    assert (sales["returns"] <= sales["units"]).all()


def test_groups_are_balanced_and_fixed(data):
    per_article = data.groupby("article_id")["group"].nunique()
    assert (per_article == 1).all()                       # no article switches group
    counts = data.drop_duplicates("article_id").groupby(["category", "group"]).size()
    assert (counts == 20).all()


def test_only_test_articles_get_the_new_price(data):
    treated = (data["group"] == "test") & (data["period"] == "after")
    ratio = data["price"] / data["base_price"]
    assert ratio[treated].between(0.899, 0.901).all()
    assert (ratio[~treated] == 1).all()


def test_known_effect_is_in_the_data(data):
    t = data.groupby(["group", "period"])["units"].sum()
    effect = (t["test", "after"] / t["test", "before"]) / (t["control", "after"] / t["control", "before"]) - 1
    assert abs(effect - 0.18) < 0.05


def test_same_seed_same_data(raw):
    pd.testing.assert_frame_equal(generate()[1], raw[1])


def test_committed_csv_matches_the_code(raw):
    saved = pd.read_csv(DATA_DIR / "daily_sales.csv")
    assert (saved["units"] == raw[1]["units"]).all()
    assert "fictional" in pd.read_csv(DATA_DIR / "articles.csv")["brand"].iloc[0]
