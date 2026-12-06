"""Comparison with similar households (CBS). Inputs SYNTHETIC; the CBS table as published."""

import json
import pathlib
import re

import pytest
from heating_core.analytics.benchmark import (
    CBS_GAS_M3,
    COMPARISON_PROFILES,
    compare_with_households,
    normal_year_degree_days,
    normal_year_gas,
)

ROOT = pathlib.Path(__file__).parents[2] / "custom_components" / "heating_optimizer"


def test_normal_year_degree_days_match_the_configured_18_degree_total():
    assert normal_year_degree_days(18.0, 2900) == pytest.approx(2900)
    assert normal_year_degree_days(18.0, 3100) == pytest.approx(3100)
    # a lower heating limit gives fewer degree days, in a plausible range for NL
    dd13 = normal_year_degree_days(13.0, 2900)
    assert 1300 < dd13 < 1700
    assert normal_year_degree_days(12.0) < dd13 < normal_year_degree_days(14.0)


def test_normal_year_gas_is_fixed_use_plus_use_per_degree_day():
    dd = normal_year_degree_days(13.0)
    assert normal_year_gas(0.5, 0.2, 13.0) == pytest.approx(0.5 * 365 + 0.2 * dd)


def test_comparison_with_the_chosen_profile():
    model = {"base": 0.49, "slope": 0.219, "limit": 13.0}
    out = compare_with_households("single_new_small_apartment", now_model=model, before_model=model)
    assert out["status"] == "ok" and out["cbs_year"] == 2024 and out["cbs_m3"] == 550 and out["cbs_provisional"]
    expected = round(0.49 * 365 + 0.219 * normal_year_degree_days(13.0))
    assert out["home_now_m3"] == expected == out["home_before_m3"]
    assert out["difference_pct"] == round(100 * (expected / 550 - 1))


def test_missing_profile_or_model_says_what_is_missing():
    assert compare_with_households(None, now_model={"base": 1, "slope": 1, "limit": 13})["status"] == "no_profile"
    assert compare_with_households("single_new_small_apartment", now_model=None)["status"] == "no_model"
    assert compare_with_households("nonsense", now_model=None)["status"] == "no_profile"


def test_table_is_complete_and_every_profile_is_translated():
    assert all(set(v) == {2019, 2020, 2021, 2022, 2023, 2024} for v in CBS_GAS_M3.values())
    for f in ("strings.json", "translations/en.json", "translations/nl.json"):
        opts = json.loads((ROOT / f).read_text())["selector"]["comparison_profile"]["options"]
        assert set(opts) == set(COMPARISON_PROFILES), f
    panel = (ROOT / "frontend" / "heating-optimizer-panel.js").read_text()
    js = json.loads(re.search(r"const BM_PROFILES = (\{.*?\});\n", panel).group(1))
    assert set(js["nl"]) == set(js["en"]) == set(COMPARISON_PROFILES)
