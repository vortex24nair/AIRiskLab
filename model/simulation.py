"""Monte Carlo simulation: global AI ban vs. verified regulation vs. open AI race.

Each run steps year by year.
  BAN        Frontier training is prohibited. Compliant countries creep forward slowly (algorithmic
             progress, small allowed models).
  REGULATED  Frontier development continues under licences, compute reporting, chip tracking and
             proof-of-training, at reduced speed and (by assumption) lower risk per system.
  RACE       Every country builds openly at full speed.

In both regimes (ban, regulated):
  1. Covert programs may start (fitted historical hazard, or game-theoretic choice per country).
     Under regulation the incentive is scaled by `reg_temptation_factor`, because a legal path exists.
  2. Open defection may collapse the regime (fitted historical hazard).
  3. Covert programs may be detected. Detection = historical lag model x AI detectability x chip-level
     verification (ramping up, partial coverage) x algorithmic erosion (x verification difficulty under
     regulation). Detection leads to enforcement (program shut down) or collapse into a race.
Catastrophe: countries past the dangerous-AI threshold add annual risk, scaled by capability and by the
setting they operate in (race / covert / licensed / compliant), reduced by defensive AI when another
country also holds dangerous AI, plus pairwise conflict risk (reduced while a regime holds).
"""
from dataclasses import replace

import numpy as np
import pandas as pd

from .capability import leader_years
from .data import FitResult, annual_prob_from_poisson, annual_detection_prob
from .game_theory import defect_prob
from .params import Params

SCENARIOS = {"ban": "Global ban", "regulated": "Verified regulation", "race": "Open race"}


def _actor_arrays(actors: pd.DataFrame):
    a = actors.dropna(subset=["actor"]).copy()
    cap = a["capability"].astype(float).clip(lower=0.01, upper=1.0).to_numpy()
    w = a["stake_weight"].astype(float).clip(lower=0.0).to_numpy()
    signs = a["signs_ban"].astype(bool).to_numpy()
    return a["actor"].tolist(), cap, w, signs


def run_hazards(p: Params, fit: FitResult, R: int, rng, uncertainty: bool):
    """Per-run annual hazards; with uncertainty, each run draws a bootstrap coefficient set."""
    if uncertainty:
        i = rng.integers(0, len(fit.cov_boot), R)
        cb, ob, db = fit.cov_boot[i], fit.open_boot[i], fit.det_boot[i]
    else:
        cb = np.repeat(fit.cov_coef[None], R, 0)
        ob = np.repeat(fit.open_coef[None], R, 0)
        db = np.repeat(fit.det_coef[None], R, 0)
    v, s = p.verification_level, p.stakes_level
    h_cov = annual_prob_from_poisson(cb, v, s, p.temptation_multiplier)
    h_open = annual_prob_from_poisson(ob, v, s)
    d = annual_detection_prob(db, v, p.detect_multiplier)
    return h_cov, h_open, d


def detection_factor(p: Params, year: int, regulated: bool) -> float:
    """Multiplier on the yearly detection hazard from verification technology."""
    use_hem = regulated or p.hem_for_ban
    ramp = 1.0 if p.hem_rampup_years <= 0 else min(1.0, year / p.hem_rampup_years)
    hem = 1 + (p.hem_multiplier - 1) * ramp if use_hem else 1.0
    tech = p.chip_coverage * hem + (1 - p.chip_coverage) if use_hem else 1.0
    f = tech * np.exp(-p.algorithmic_erosion * year)
    return f * (p.reg_detect_factor if regulated else 1.0)


def _scale_prob(prob, factor):
    """Scale an annual probability through its hazard: 1-(1-p)^f."""
    return 1 - np.power(1 - np.clip(prob, 0, 1 - 1e-12), factor)


def simulate(p: Params, actors: pd.DataFrame, fit: FitResult, scenario: str,
             defection_model: str = "historical", uncertainty: bool = True, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    R, T = int(p.n_runs), int(p.horizon_years)
    names, cap, w, signs = _actor_arrays(actors)
    A = len(cap)
    holdout = ~signs
    M = np.log1p(-np.clip(p.conflict_risk_per_pair * np.outer(cap, cap), 0, 0.999))
    np.fill_diagonal(M, 0.0)
    wcap = cap / cap.sum()

    h_cov, h_open, d0 = run_hazards(p, fit, R, rng, uncertainty)
    leader_ytd = leader_years(p, R, rng, uncertainty)                       # (R,)
    rate = 1.0 / (leader_ytd[:, None] + (1 - cap)[None, :] * p.follower_lag_years)  # (R, A) progress/yr
    is_reg = scenario == "regulated"
    is_regime = scenario in ("ban", "regulated")
    if is_reg:
        h_cov = _scale_prob(h_cov, p.reg_temptation_factor)
    compliant_speed = p.reg_progress_rate if is_reg else p.legal_progress_rate
    covert_speed = max(p.covert_speed, p.reg_progress_rate) if is_reg else p.covert_speed
    compliant_risk = p.reg_risk_mult if is_reg else 1.0
    gt_gain = p.gt_gain * (p.reg_temptation_factor if is_reg else 1.0)

    ban = np.full(R, is_regime)
    progress = np.zeros((R, A))
    covert = np.zeros((R, A), bool)
    alive = np.ones(R, bool)
    cat_year = np.full(R, np.nan)
    first_covert = np.full(R, np.nan)
    collapse_year = np.full(R, np.nan)
    collapse_cause = np.full(R, "", dtype=object)
    n_detected = np.zeros(R, int)
    n_enforced = np.zeros(R, int)
    ever_covert_by_actor = np.zeros((R, A), bool)
    src_counts = np.zeros(A)

    cum_cat, ban_intact, covert_frac, n_dangerous, annual_hazard = [], [], [], [], []
    c_dang, c_cov, c_prog, c_risk, c_src = [], [], [], [], []
    frontier_level, survival, detect_curve = [], [], []

    for t in range(T):
        year = t + 1
        d = _scale_prob(d0, detection_factor(p, year, is_reg)) if is_regime else d0
        detect_curve.append(float(np.median(d)))
        if is_regime:
            compliant = ban[:, None] & ~covert & ~holdout[None, :]
            if defection_model == "game":
                pd_ = defect_prob(gt_gain, w[None, :], d[:, None], p.gt_penalty, p.gt_fear,
                                  p.gt_rationality, p.gt_max_annual)
                new = compliant & (rng.random((R, A)) < pd_)
            else:
                ev = ban & compliant.any(1) & (rng.random(R) < h_cov)
                weights = compliant * w[None, :]
                tot = weights.sum(1, keepdims=True)
                probs = np.divide(weights, tot, out=np.zeros_like(weights), where=tot > 0)
                pick = np.minimum((rng.random((R, 1)) > probs.cumsum(1)).sum(1), A - 1)
                new = np.zeros((R, A), bool)
                rows = np.where(ev & (tot[:, 0] > 0))[0]
                new[rows, pick[rows]] = True
                new &= compliant
            covert |= new
            ever_covert_by_actor |= new
            started = covert.any(1) & np.isnan(first_covert)
            first_covert[started] = year

            exit_ = ban & (rng.random(R) < h_open)
            det = covert & ban[:, None] & (rng.random((R, A)) < d[:, None])
            any_det = det.any(1)
            enforce = rng.random(R) < p.enforcement_success
            shut = det & enforce[:, None]
            progress[shut] *= (1 - p.rollback_fraction)
            covert[shut] = False
            n_detected += det.sum(1)
            n_enforced += shut.sum(1)
            collapse_det = any_det & ~enforce
            collapse = ban & (exit_ | collapse_det)
            collapse_year[collapse] = year
            collapse_cause[collapse & collapse_det] = "Detected violation, enforcement failed"
            collapse_cause[collapse & ~collapse_det] = "Open withdrawal / defection"
            ban &= ~collapse
            covert[~ban] = False

        racing = ~ban
        speed = np.where(racing[:, None], rate, compliant_speed * rate)
        speed = np.where(holdout[None, :], rate, speed)
        speed = np.where(covert, covert_speed * rate, speed)
        progress += speed

        dangerous = progress >= 1.0
        mult = np.where(racing[:, None] | holdout[None, :], p.race_risk_mult, compliant_risk)
        mult = np.where(covert, p.covert_risk_mult, mult)
        nd = dangerous.sum(1)
        defended = (nd >= 2)[:, None]
        r = np.clip(p.base_risk * cap[None, :] ** p.risk_capability_exponent * mult * dangerous
                    * (1 - p.defense_effectiveness * defended), 0, 1)
        Df = dangerous.astype(float)
        conf_i = -0.5 * (Df @ M) * Df
        conf_i *= np.where(ban, p.regime_conflict_mult, 1.0)[:, None]
        p_cat = 1 - np.exp(np.log1p(-r).sum(1) - conf_i.sum(1))
        hit = alive & (rng.random(R) < p_cat)
        contrib = r + conf_i
        if hit.any():
            ch = contrib[hit]
            tot = ch.sum(1, keepdims=True)
            pr = np.divide(ch, tot, out=np.full_like(ch, 1.0 / A), where=tot > 0)
            pick = np.minimum((rng.random((len(ch), 1)) > pr.cumsum(1)).sum(1), A - 1)
            np.add.at(src_counts, pick, 1)
        cat_year[hit] = year
        alive_before = alive.copy()
        alive &= ~hit

        cum_cat.append(1 - alive.mean())
        ban_intact.append(ban.mean())
        covert_frac.append(covert.any(1).mean())
        n_dangerous.append(nd.mean())
        annual_hazard.append(p_cat[alive_before].mean() if alive_before.any() else 0.0)
        c_dang.append(dangerous.mean(0))
        c_cov.append(covert.mean(0))
        c_prog.append(np.minimum(progress, 1.0).mean(0))
        c_risk.append(contrib[alive_before].mean(0) if alive_before.any() else np.zeros(A))
        c_src.append(src_counts / R)
        frontier_level.append(float(((np.minimum(progress, 1.0) @ wcap) * alive).mean()))
        survival.append(float(alive.mean()))

    final = 1 - alive.mean()
    return dict(
        scenario=scenario, years=np.arange(1, T + 1), actors=names,
        cum_cat=np.array(cum_cat), ban_intact=np.array(ban_intact), covert_frac=np.array(covert_frac),
        n_dangerous=np.array(n_dangerous), annual_hazard=np.array(annual_hazard),
        p_cat=final, se=np.sqrt(max(final * (1 - final), 1e-12) / R),
        cat_year=cat_year, first_covert=first_covert, collapse_year=collapse_year,
        collapse_cause=collapse_cause, n_detected=n_detected, n_enforced=n_enforced,
        cheat_share=ever_covert_by_actor.mean(0),
        country_dangerous=np.array(c_dang), country_covert=np.array(c_cov), country_progress=np.array(c_prog),
        country_risk=np.array(c_risk), country_source=np.array(c_src),
        frontier_level=np.array(frontier_level), survival=np.array(survival), detect_curve=np.array(detect_curve),
        h_cov=h_cov, h_open=h_open, d=d0, leader_years=leader_ytd,
    )


TORNADO_SPECS = [
    ("verification_level", 0.0, 3.0),
    ("detect_multiplier", 0.5, 2.0),
    ("temptation_multiplier", 0.5, 2.0),
    ("enforcement_success", 0.2, 0.8),
    ("hem_multiplier", 1.0, 4.0),
    ("chip_coverage", 0.5, 1.0),
    ("algorithmic_erosion", 0.0, 0.12),
    ("reg_progress_rate", 0.4, 1.0),
    ("reg_risk_mult", 0.3, 1.2),
    ("reg_temptation_factor", 0.3, 1.0),
    ("legal_progress_rate", 0.05, 0.35),
    ("covert_speed", 0.25, 0.8),
    ("years_to_dangerous", 5.0, 15.0),
    ("follower_lag_years", 5.0, 30.0),
    ("base_risk", 0.0005, 0.006),
    ("risk_capability_exponent", 0.0, 2.0),
    ("race_risk_mult", 1.25, 3.0),
    ("covert_risk_mult", 1.0, 3.0),
    ("defense_effectiveness", 0.0, 0.7),
    ("conflict_risk_per_pair", 0.0, 0.002),
]


def risk_gap(p, actors, fit, defection_model, uncertainty, seed, a="ban", b="race"):
    """Catastrophe probability of scenario b minus scenario a (positive = a is safer)."""
    pa = simulate(p, actors, fit, a, defection_model, uncertainty, seed)["p_cat"]
    pb = simulate(p, actors, fit, b, defection_model, uncertainty, seed)["p_cat"]
    return pb - pa


METR_TORNADO = [("metr_threshold_hours", 500.0, 10000.0), ("trend_slowdown", 0.0, 0.3)]


def tornado(p: Params, actors, fit, defection_model, uncertainty, a="ban", b="race", runs=800, seed=11):
    base_p = replace(p, n_runs=runs)
    base = risk_gap(base_p, actors, fit, defection_model, uncertainty, seed, a, b)
    rows = []
    specs = TORNADO_SPECS
    if p.capability_source == "metr":
        specs = [s for s in TORNADO_SPECS if s[0] != "years_to_dangerous"] + METR_TORNADO
    for name, lo, hi in specs:
        vlo = risk_gap(replace(base_p, **{name: lo}), actors, fit, defection_model, uncertainty, seed, a, b)
        vhi = risk_gap(replace(base_p, **{name: hi}), actors, fit, defection_model, uncertainty, seed, a, b)
        rows.append(dict(param=name, low=lo, high=hi, at_low=vlo, at_high=vhi, swing=abs(vhi - vlo)))
    return base, pd.DataFrame(rows).sort_values("swing")


def sweep(p: Params, actors, fit, name, values, defection_model, uncertainty, runs=800, seed=5):
    out = []
    for v in values:
        q = replace(p, n_runs=runs, **{name: type(getattr(p, name))(v)})
        row = dict(value=v)
        for sc in SCENARIOS:
            row[sc] = simulate(q, actors, fit, sc, defection_model, uncertainty, seed)["p_cat"]
        out.append(row)
    return pd.DataFrame(out)
