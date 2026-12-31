import pytest

from src.generate_data import add_metrics, generate


@pytest.fixture(scope="session")
def raw():
    """(articles, daily_sales) with the default seed."""
    return generate()


@pytest.fixture(scope="session")
def data(raw):
    return add_metrics(*raw)
