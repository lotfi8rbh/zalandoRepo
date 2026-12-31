import numpy as np
import pytest

from src.elasticity import by_category, estimate, explain
from src.generate_data import CATEGORIES


def test_close_to_true_elasticity(data):
    for category, value in by_category(data).items():
        true = np.log(1 + CATEGORIES[category]["true_uplift"]) / np.log(0.9)
        assert abs(value - true) < 0.8, category            # one category = noisy, so a wide tolerance


def test_exact_when_there_is_no_noise(data):
    clean = data.copy()
    clean["units"] = 100 * clean["price"] ** -1.8
    assert estimate(clean) == pytest.approx(-1.8)


def test_refuses_data_without_price_changes(data):
    with pytest.raises(ValueError):
        estimate(data[data["group"] == "control"])


def test_explanation():
    assert "1.8% more units" in explain(-1.8) and "strongly" in explain(-1.8)
    assert "weakly" in explain(-0.5)
    assert "no sign" in explain(0.3)
