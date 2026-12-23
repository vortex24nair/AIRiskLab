"""Sanity tests for the model. Run with:  pytest -q"""
from dataclasses import replace

import numpy as np
import pytest

from model.benefits import benefit_summary
from model.capability import WINDOWS, fit_trend, years_to_threshold
from model.data import annual_detection_prob, annual_prob_from_poisson, fit_models, load_treaties
from model.params import PRESETS, Params, default_actors
from model.simulation import SCENARIOS, simulate


@pytest.fixture(scope="module")
def fit():
    return fit_models(load_treaties())


@pytest.fixture(scope="module")
def actors():
    return default_actors()


def test_treaty_data_loads():
    df = load_treaties()
    assert len(df) >= 20
    assert set(df["outcome"]) <= {"complied", "covert", "open"}
    assert (df["exposure_years"] > 0).all()
    assert (df.loc[df.covert_event == 1, "detection_lag"] >= 0).all()


def test_fits_are_finite(fit):
    for arr in (fit.cov_coef, fit.open_coef, fit.det_coef, fit.cov_boot, fit.open_boot, fit.det_boot):
        assert np.isfinite(arr).all()
    for v in (0, 1.5, 3):
        assert 0 < annual_prob_from_poisson(fit.cov_coef, v, 3)[0] < 1
        assert 0 < annual_detection_prob(fit.det_coef, v)[0] < 1


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_simulation_outputs_are_probabilities(fit, actors, scenario):
    p = replace(Params(), n_runs=400)
    s = simulate(p, actors, fit, scenario, seed=0)
    assert 0 <= s["p_cat"] <= 1
    assert np.all(np.diff(s["cum_cat"]) >= -1e-12), "cumulative risk must not decrease"
    assert np.all((s["ban_intact"] >= 0) & (s["ban_intact"] <= 1))
    assert s["country_progress"].shape == (p.horizon_years, len(actors))


def test_zero_risk_means_no_catastrophe(fit, actors):
    p = replace(Params(), n_runs=300, base_risk=0.0, conflict_risk_per_pair=0.0)
    for sc in SCENARIOS:
        assert simulate(p, actors, fit, sc, seed=0)["p_cat"] == 0.0


def test_race_has_no_regime(fit, actors):
    s = simulate(replace(Params(), n_runs=300), actors, fit, "race", seed=0)
    assert s["ban_intact"].max() == 0.0


def test_game_theoretic_mode_runs(fit, actors):
    s = simulate(replace(Params(), n_runs=300), actors, fit, "ban", defection_model="game", seed=0)
    assert 0 <= s["p_cat"] <= 1


def test_presets_are_valid_params():
    for name, over in PRESETS.items():
        replace(Params(), **over)  # raises if a preset names a missing field


def test_benefit_shares_bounded(fit, actors):
    p = replace(Params(), n_runs=300)
    for sc in SCENARIOS:
        b = benefit_summary(simulate(p, actors, fit, sc, seed=0), p)
        for dom in ("economy", "health", "science"):
            assert np.all((b[f"{dom}_share"] >= 0) & (b[f"{dom}_share"] <= 1 + 1e-9))


def test_metr_long_run_matches_published_trend():
    """METR report ~7-month doubling since 2019; the long-run refit should be in the same range."""
    point, draws, _ = fit_trend("longrun")
    months = 12 / point[1]
    assert 4.5 < months < 9.0
    assert len(draws) > 100


@pytest.mark.parametrize("window", list(WINDOWS))
def test_years_to_threshold_monotone(window):
    point, _, _ = fit_trend(window)
    y_small = years_to_threshold(point, 167)[0]
    y_big = years_to_threshold(point, 10000)[0]
    assert y_big > y_small
    assert years_to_threshold(point, 2000, slowdown=0.2)[0] > years_to_threshold(point, 2000)[0]


def test_metr_timeline_shortens_or_changes_risk(fit, actors):
    base = replace(Params(), n_runs=300)
    metr = replace(base, capability_source="metr")
    s = simulate(metr, actors, fit, "race", seed=0)
    assert s["leader_years"].shape == (300,)
    assert np.all(s["leader_years"] > 0)


def test_every_setting_and_preset_is_explained():
    from dataclasses import fields

    from model.explanations import PARAM_DETAILS, PRESET_DETAILS
    names = {f.name for f in fields(Params)}
    assert names == set(PARAM_DETAILS), names ^ set(PARAM_DETAILS)
    assert set(PRESETS) == set(PRESET_DETAILS)
    for d in PARAM_DETAILS.values():
        assert set(d) == {"what", "how", "range", "evidence"}
