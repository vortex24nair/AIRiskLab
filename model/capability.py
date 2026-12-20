"""Capability timeline fitted to METR's 50% task-completion time-horizon trend.

Fit:   log2(horizon_minutes) = a + b * year   on frontier models (each one beat every earlier model).
       Doubling time = 12 / b months.
Use:   years until the leader reaches the dangerous-AI threshold, counted from today:
       (log2(threshold_minutes) - (a + b * today)) / b
Uncertainty: each bootstrap draw takes one bootstrap replicate of every model's horizon (task-family
resampling, see scripts/build_metr_data.py), recomputes the frontier, resamples frontier models with
replacement and refits the line. With "Propagate data uncertainty" on, every simulated future uses a
different draw.
"""
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
TODAY = date(2026, 12, 20)
N_DRAWS = 1000
WINDOWS = {  # key: (label, start year, file suffix)
    "longrun": ("Long run: GPT-2 to Opus 4.5 (2019 – Nov 2025, METR suite 1.0)", 2019.0, "_v10"),
    "all": ("Current suite: GPT-4 to Opus 4.6 (2023 – Feb 2026, METR suite 1.1)", 2023.0, ""),
    "recent": ("Recent models only (2025 – Feb 2026, METR suite 1.1)", 2025.0, ""),
}
THRESHOLD_OPTIONS = [40.0, 167.0, 500.0, 2000.0, 10000.0, 50000.0]
THRESHOLD_LABELS = {40.0: "1 work-week (40 h)", 167.0: "1 work-month (167 h)", 500.0: "3 work-months (500 h)",
                    2000.0: "1 work-year (2,000 h)", 10000.0: "5 work-years (10,000 h)",
                    50000.0: "25 work-years (50,000 h)"}


def decimal_year(d) -> float:
    d = pd.Timestamp(d)
    start = pd.Timestamp(year=d.year, month=1, day=1)
    return d.year + (d - start).days / 365.25


T_NOW = decimal_year(TODAY)


def load_horizons(suffix: str = "") -> pd.DataFrame:
    df = pd.read_csv(DATA / f"metr_horizons{suffix}.csv")
    df["t"] = df["release_date"].map(decimal_year)
    return df.sort_values("t").reset_index(drop=True)


def _frontier_mask(t, h):
    order = np.argsort(t, kind="stable")
    m = np.zeros(len(t), bool)
    best = -np.inf
    for i in order:
        if np.isfinite(h[i]) and h[i] > best:
            m[i], best = True, h[i]
    return m


def _ols(x, y):
    X = np.column_stack([np.ones_like(x), x])
    return np.linalg.lstsq(X, y, rcond=None)[0]


@lru_cache(maxsize=4)
def fit_trend(window: str = "all"):
    """Returns (point (a, b), draws array (N_DRAWS, 2), horizons DataFrame)."""
    _, start, suffix = WINDOWS[window]
    df = load_horizons(suffix)
    boot = pd.read_csv(DATA / f"metr_horizon_boot{suffix}.csv")
    keep = (df["t"] >= start) & (df["horizon_minutes"] > 0)
    d = df[keep].reset_index(drop=True)
    t = d["t"].to_numpy()
    h = d["horizon_minutes"].to_numpy()
    fm = _frontier_mask(t, h)
    point = _ols(t[fm], np.log2(h[fm]))
    piv = boot.pivot(index="boot", columns="model", values="horizon_minutes")[d["model"]].to_numpy()
    rng = np.random.default_rng(3)
    draws = []
    while len(draws) < N_DRAWS:
        hb = piv[rng.integers(0, len(piv))]
        m = _frontier_mask(t, hb)
        idx = np.where(m)[0]
        if len(idx) < 3:
            continue
        pick = rng.choice(idx, len(idx), replace=True)
        if np.ptp(t[pick]) < 0.25:
            continue
        ab = _ols(t[pick], np.log2(hb[pick]))
        if ab[1] > 0.05:
            draws.append(ab)
    d["frontier"] = fm
    return point, np.array(draws), d


def years_to_threshold(ab, threshold_hours: float, slowdown: float = 0.0) -> np.ndarray:
    """Years from today until the trend line reaches the threshold. With slowdown s, the growth rate
    decays as b / (1 + s t), so the time needed is (exp(D s / b) - 1) / s for D doublings."""
    ab = np.atleast_2d(ab)
    a, b = ab[:, 0], ab[:, 1]
    D = np.log2(threshold_hours * 60) - (a + b * T_NOW)
    if slowdown > 0:
        y = np.expm1(np.clip(D * slowdown / b, None, 50)) / slowdown
        y = np.where(D > 0, y, D / b)
    else:
        y = D / b
    return np.clip(y, 0.25, 200.0)


def doubling_months(ab) -> np.ndarray:
    return 12.0 / np.atleast_2d(ab)[:, 1]


def leader_years(p, R: int, rng, uncertainty: bool) -> np.ndarray:
    """Per-run years until the leading country reaches dangerous AI in an open race."""
    if p.capability_source != "metr":
        return np.full(R, float(p.years_to_dangerous))
    point, draws, _ = fit_trend(p.metr_window)
    if uncertainty:
        ab = draws[rng.integers(0, len(draws), R)]
    else:
        ab = np.repeat(point[None], R, 0)
    return years_to_threshold(ab, p.metr_threshold_hours, p.trend_slowdown)


def trend_summary(window: str, threshold_hours: float, slowdown: float = 0.0) -> dict:
    point, draws, d = fit_trend(window)
    yrs = years_to_threshold(draws, threshold_hours, slowdown)
    dm = doubling_months(draws)
    return dict(
        doubling_point=float(doubling_months(point)[0]), doubling_ci=np.percentile(dm, [5, 95]),
        years_point=float(years_to_threshold(point, threshold_hours, slowdown)[0]), years_ci=np.percentile(yrs, [5, 95]),
        years_draws=yrs, horizon_now_h=float(2 ** (point[0] + point[1] * T_NOW) / 60),
        point=point, draws=draws, data=d,
    )
