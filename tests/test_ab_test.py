import numpy as np
import pytest

from src.ab_test import break_even_uplift, evaluate
from src.generate_data import add_metrics, generate

TRUE_UPLIFT = 0.18


def test_recovers_built_in_effect(data):
    r = evaluate(data, "units")
    assert abs(r["uplift"] - TRUE_UPLIFT) < 0.05
    assert r["low"] < TRUE_UPLIFT < r["high"]
    assert r["low"] > 0


def test_margin_is_roughly_flat(data):
    assert abs(evaluate(data, "margin")["uplift"]) < 0.05


def test_right_on_average_not_only_for_one_lucky_seed():
    effects = []
    for seed in range(20):
        t = add_metrics(*generate(seed)).groupby(["group", "period"])["units"].sum()
        effects.append((t["test", "after"] / t["test", "before"])
                       / (t["control", "after"] / t["control", "before"]) - 1)
    assert abs(np.mean(effects) - TRUE_UPLIFT) < 0.015


def test_no_effect_is_not_reported_as_effect(data):
    """Fake test: split the control articles in two. The price did nothing, so 0% must be in the range."""
    control = data[data["group"] == "control"].copy()
    even = control["article_id"].str[-1].astype(int) % 2 == 0
    control["group"] = np.where(even, "test", "control")
    r = evaluate(control, "units")
    assert r["low"] < 0 < r["high"]


def test_break_even(data):
    # price 100 -> 90, cost 34.4: 65.6 / 55.6 - 1 = 18%
    assert break_even_uplift(data) == pytest.approx(0.18, abs=0.002)
