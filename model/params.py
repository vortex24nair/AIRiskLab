"""All model parameters, with provenance labels, ranges and presets.

Provenance:
  data       - estimated directly from the historical treaty dataset
  mixed      - historically informed, but needs a judgement to map onto AI
  assumption - not estimable from history; set by you
"""
from dataclasses import dataclass, field, fields, asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd


def P(default, label, lo, hi, step, prov, group, help_text):
    return field(default=default, metadata=dict(
        label=label, lo=lo, hi=hi, step=step, prov=prov, group=group, help=help_text))


GROUPS = ["Simulation", "Ban & verification", "Verification technology", "Verified regulation", "Capabilities",
          "Catastrophe risk", "Benefits & trade-offs", "Game theory"]

PROV_BADGE = {"data": "[D]", "mixed": "[M]", "assumption": "[A]"}
PROV_COLOR = {"data": "green", "mixed": "orange", "assumption": "red"}
PROV_NAME = {"data": "Data-driven", "mixed": "Mixed", "assumption": "Assumption"}


@dataclass(frozen=True)
class Params:
    # --- Simulation -------------------------------------------------------
    horizon_years: int = P(30, "Horizon (years)", 10, 60, 1, "assumption", "Simulation",
                           "How many years into the future to simulate.")
    n_runs: int = P(3000, "Monte Carlo runs", 500, 10000, 500, "assumption", "Simulation",
                    "More runs = smoother results, slower.")

    # --- Ban & verification ----------------------------------------------
    verification_level: float = P(2.0, "Verification strength (0-3)", 0.0, 3.0, 0.1, "data", "Ban & verification",
                                  "Same scale as the treaty data. 0 = BWC-style (none), 1 = self-reporting / satellites, "
                                  "2 = IAEA-style safeguards, 3 = INF/START-style intrusive inspections. "
                                  "Drives both the covert-cheating hazard and detection speed via the fitted models.")
    stakes_level: float = P(3.0, "Strategic stakes of AI (0-3)", 0.0, 3.0, 0.1, "mixed", "Ban & verification",
                            "How valuable cheating is, on the treaty scale. 3 = nuclear-weapons-level stakes. "
                            "Historically, higher stakes predicted more violations.")
    detect_multiplier: float = P(1.0, "AI detectability multiplier", 0.25, 4.0, 0.05, "assumption", "Ban & verification",
                                 ">1: AI is easier to detect than past weapons (chip chokepoints, power/heat signatures). "
                                 "<1: harder (algorithmic efficiency, distributed training, pre-ban chip stockpiles).")
    temptation_multiplier: float = P(1.0, "AI temptation multiplier", 0.25, 4.0, 0.05, "assumption", "Ban & verification",
                                     "Scales the historical covert-cheating hazard. >1 if AI is seen as more decisive than past weapons.")
    enforcement_success: float = P(0.5, "Enforcement success after detection", 0.0, 1.0, 0.05, "mixed", "Ban & verification",
                                   "Chance that a detected violation is shut down and the ban survives. Otherwise the ban collapses into a race. "
                                   "History: some violations were rolled back (Iraq 1991, Libya 2003), others ended treaties (INF).")
    rollback_fraction: float = P(0.5, "Progress lost when a program is shut down", 0.0, 1.0, 0.05, "assumption", "Ban & verification",
                                 "Fraction of a cheater's capability progress destroyed by enforcement.")

    # --- Verification technology (shared by ban and regulation) ------------
    hem_multiplier: float = P(2.0, "Chip-level verification boost", 1.0, 5.0, 0.1, "mixed", "Verification technology",
                              "How much hardware-enabled mechanisms (location verification, on-chip usage reporting, licensing keys) "
                              "multiply the yearly detection hazard once fully deployed. Proposed by RAND and CNAS; CSET finds "
                              "ping-based location verification feasible, but the mechanisms a treaty needs most are the least mature.")
    hem_rampup_years: float = P(5.0, "Years to deploy chip mechanisms fleet-wide", 0.0, 15.0, 0.5, "mixed", "Verification technology",
                                "New chips carry the mechanisms; older chips don't. The boost ramps up linearly over this period.")
    chip_coverage: float = P(0.8, "Share of frontier compute that is tracked", 0.3, 1.0, 0.05, "mixed", "Verification technology",
                             "Untracked compute (smuggled, pre-regime, or from domestic fabs) gets no chip-level boost. "
                             "Epoch AI estimates roughly a third of China's AI compute was smuggled through 2025.")
    algorithmic_erosion: float = P(0.04, "Yearly erosion of compute-threshold verification", 0.0, 0.2, 0.01, "mixed",
                                   "Verification technology",
                                   "The compute needed for a given capability halves roughly every 8 months (Epoch AI), so fixed "
                                   "compute thresholds catch less each year unless updated. Applies to both ban and regulation.")
    hem_for_ban: bool = P(True, "Ban uses the same chip tracking", 0, 1, 1, "assumption", "Verification technology",
                          "Fair comparison: a ban could be verified with the same hardware mechanisms as regulation.")

    # --- Verified regulation --------------------------------------------------
    reg_progress_rate: float = P(0.7, "Licensed development speed (fraction of race)", 0.2, 1.0, 0.05, "mixed", "Verified regulation",
                                 "Frontier work continues under licences, safety evaluations and compute reporting, with compliance "
                                 "overhead. Evidence on regulation and innovation is mixed: one GDPR study found new app entry roughly "
                                 "halved (contested by other researchers).")
    reg_risk_mult: float = P(0.6, "Risk multiplier for licensed dangerous AI", 0.2, 1.5, 0.05, "assumption", "Verified regulation",
                             "Relative to normal safety culture (1.0). Below 1 if evaluations, audits and safety cases work; "
                             "above 1 if licensing creates false assurance or regulatory capture. No empirical estimate exists.")
    reg_temptation_factor: float = P(0.6, "Cheating incentive vs. a ban", 0.1, 1.5, 0.05, "mixed", "Verified regulation",
                                     "A legal path to frontier AI lowers the payoff from cheating (like the NPT's peaceful-use bargain), "
                                     "though the NPT still saw covert programs. 1 = same incentive as under a ban.")
    reg_detect_factor: float = P(0.8, "Verification difficulty vs. a ban", 0.3, 1.2, 0.05, "mixed", "Verified regulation",
                                 "Proving how licensed compute is used (proof of training, authentic evaluations) is harder than proving "
                                 "no large training run happened at all. <1 = regulation is harder to verify.")
    regime_conflict_mult: float = P(0.7, "Conflict-risk multiplier while a regime holds", 0.3, 1.0, 0.05, "assumption",
                                    "Verified regulation",
                                    "Transparency and inspections reduce miscalculation, like Cold War confidence-building measures. "
                                    "Applies to both the ban and regulation while they last.")

    # --- Capabilities -----------------------------------------------------
    capability_source: str = P("manual", "Capability timeline", None, None, None, "data", "Capabilities",
                               "Manual: you set the years to dangerous AI. METR: fitted to METR's measured 50% task-completion "
                               "time horizons of frontier models, extrapolated to the threshold you pick.")
    metr_window: str = P("longrun", "METR data window", None, None, None, "data", "Capabilities",
                         "Which models the trend is fitted to. The long-run fit gives ~6-7 month doubling; recent models "
                         "alone give ~4 months.")
    metr_threshold_hours: float = P(2000.0, "Dangerous-AI threshold (time horizon)", 40.0, 50000.0, None, "assumption",
                                    "Capabilities",
                                    "How long a task (in human working hours) an AI must complete autonomously, at 50% "
                                    "reliability, to count as extinction-capable. No data can set this.")
    trend_slowdown: float = P(0.0, "Trend slowdown per year", 0.0, 0.5, 0.01, "assumption", "Capabilities",
                              "0 = the measured trend simply continues. 0.2 = the doubling time gets 20% longer each year "
                              "(e.g. compute, energy or data limits).")
    years_to_dangerous: float = P(8.0, "Years to dangerous AI (leader, open race)", 2.0, 30.0, 0.5, "assumption", "Capabilities",
                                  "How long the most capable country needs to reach extinction-capable AI if racing openly. "
                                  "Used when the capability timeline is set to Manual.")
    follower_lag_years: float = P(15.0, "Extra years for the weakest follower", 0.0, 40.0, 0.5, "assumption", "Capabilities",
                                  "Followers lag the leader by (1 − capability) × this many years. Low = fast diffusion "
                                  "(everyone gets dangerous AI soon after the leader), high = the leaders stay far ahead.")
    legal_progress_rate: float = P(0.15, "Progress under a ban (fraction of race speed)", 0.0, 1.0, 0.01, "assumption", "Capabilities",
                                   "Even compliant actors creep forward (algorithmic efficiency, small allowed models).")
    covert_speed: float = P(0.5, "Covert program speed (fraction of race speed)", 0.05, 1.0, 0.05, "mixed", "Capabilities",
                            "Hidden programs are slower: limited compute, secrecy overhead.")

    # --- Catastrophe risk -------------------------------------------------
    base_risk: float = P(0.002, "Annual catastrophe risk per dangerous-AI holder", 0.0, 0.05, 0.0005, "assumption", "Catastrophe risk",
                         "The core unknowable number: chance per year that one actor holding dangerous AI (normal safety culture) "
                         "triggers an extinction-level catastrophe (misalignment or misuse).")
    risk_capability_exponent: float = P(1.0, "Risk scales with capability (exponent)", 0.0, 2.0, 0.1, "assumption", "Catastrophe risk",
                                        "Country risk = base risk × capability^k. 0 = every country with dangerous AI is equally risky; "
                                        "1 = risk proportional to capability (bigger programs, more deployment); 2 = leaders dominate risk.")
    race_risk_mult: float = P(2.0, "Risk multiplier when racing", 1.0, 5.0, 0.05, "assumption", "Catastrophe risk",
                              "Racing cuts safety corners.")
    covert_risk_mult: float = P(1.5, "Risk multiplier for covert programs", 0.5, 5.0, 0.05, "assumption", "Catastrophe risk",
                                "Secret programs have no outside oversight, but are also smaller and more cautious.")
    defense_effectiveness: float = P(0.3, "Defensive AI effectiveness", 0.0, 1.0, 0.05, "assumption", "Catastrophe risk",
                                     "'AI to counter AI': fraction of catastrophes prevented when at least one OTHER actor also has "
                                     "dangerous AI. 0 = offense dominates, 1 = defense always wins.")
    conflict_risk_per_pair: float = P(0.0005, "AI conflict risk per rival pair / year", 0.0, 0.01, 0.0001, "mixed", "Catastrophe risk",
                                      "Extra annual risk of catastrophic conflict between two countries holding dangerous AI, "
                                      "scaled by the product of their capabilities (analogous to nuclear near-miss rates).")

    # --- Benefits & trade-offs ---------------------------------------------
    gdp_uplift_pct: float = P(3.0, "World GDP uplift at full deployment (%/yr)", 0.5, 15.0, 0.5, "mixed", "Benefits & trade-offs",
                              "Published range: Acemoglu (2025) about 1% over 10 years; Goldman Sachs about 7% after a decade of "
                              "adoption. Applied to world GDP of about $117 trillion (IMF 2025).")
    health_savings_bn: float = P(280.0, "Health savings at full deployment ($bn/yr, US-equivalent)", 50.0, 800.0, 10.0, "data",
                                 "Benefits & trade-offs",
                                 "Sahni, Stein, Zemmel & Cutler (NBER): 5-10% of US healthcare spending, about $200-360bn a year, "
                                 "using today's technologies.")
    narrow_share_econ: float = P(0.3, "Share of economic gains from narrow AI", 0.0, 1.0, 0.05, "assumption", "Benefits & trade-offs",
                                 "Narrow AI (below frontier thresholds) survives a ban. The rest needs frontier general-purpose models.")
    narrow_share_health: float = P(0.6, "Share of health gains from narrow AI", 0.0, 1.0, 0.05, "mixed", "Benefits & trade-offs",
                                   "Most published health-savings estimates rely on existing, mostly narrow tools.")
    narrow_share_science: float = P(0.5, "Share of science gains from narrow AI", 0.0, 1.0, 0.05, "mixed", "Benefits & trade-offs",
                                    "AlphaFold-style domain models are narrow; AI 'research assistants' need frontier models.")
    narrow_maturity_years: float = P(8.0, "Years for narrow AI to reach full use", 1.0, 20.0, 0.5, "assumption", "Benefits & trade-offs",
                                     "Adoption ramp for narrow AI, identical in every scenario.")
    discount_rate: float = P(0.03, "Discount rate", 0.0, 0.1, 0.005, "assumption", "Benefits & trade-offs",
                             "How much less a benefit counts per year it is delayed.")

    # --- Game theory ------------------------------------------------------
    gt_gain: float = P(1.0, "Gain from cheating (per stake weight)", 0.0, 5.0, 0.1, "assumption", "Game theory",
                       "Annual strategic payoff from a covert program, multiplied by each actor's stake weight.")
    gt_penalty: float = P(5.0, "Penalty if caught", 0.0, 10.0, 0.1, "assumption", "Game theory",
                          "Sanctions, reputation, and loss of the cooperative regime.")
    gt_fear: float = P(1.0, "Fear of catastrophe (deterrent)", 0.0, 5.0, 0.1, "assumption", "Game theory",
                       "How much decision-makers internalize the extinction risk of their own program.")
    gt_rationality: float = P(0.5, "Decision noise (temperature)", 0.05, 3.0, 0.05, "assumption", "Game theory",
                              "Low = strictly rational best response, high = noisy/erratic decisions (quantal response).")
    gt_max_annual: float = P(0.1, "Max annual defection propensity", 0.01, 1.0, 0.01, "assumption", "Game theory",
                             "Upper bound on each actor's yearly chance of starting a covert program when cheating clearly pays.")


# Non-slider options
DEFECTION_MODELS = {
    "historical": "Historical hazard (fitted to treaty data)",
    "game": "Game-theoretic (incentive-based)",
}

PARAM_FIELDS = {f.name: f for f in fields(Params)}


def default_params() -> Params:
    return Params()


PRESETS = {
    "Balanced baseline": {},
    "Weak ban (BWC-style, no verification)": dict(verification_level=0.0, enforcement_success=0.3),
    "Strong ban (chip tracking + inspections)": dict(verification_level=3.0, detect_multiplier=2.0,
                                                     enforcement_success=0.7, legal_progress_rate=0.08),
    "Algorithmic efficiency undermines ban": dict(detect_multiplier=0.5, legal_progress_rate=0.35, covert_speed=0.8),
    "Defense-dominant race (AI counters AI)": dict(defense_effectiveness=0.8, conflict_risk_per_pair=0.0001,
                                                   race_risk_mult=1.5),
    "Offense-dominant race": dict(defense_effectiveness=0.0, conflict_risk_per_pair=0.002, race_risk_mult=3.0),
    "Verified regulation works (optimistic)": dict(hem_multiplier=3.0, hem_rampup_years=3.0, chip_coverage=0.95,
                                                   algorithmic_erosion=0.02, reg_risk_mult=0.4, reg_temptation_factor=0.4),
    "Regulation skeptic (smuggling, erosion, capture)": dict(hem_multiplier=1.3, hem_rampup_years=10.0, chip_coverage=0.6,
                                                             algorithmic_erosion=0.1, reg_risk_mult=1.1, reg_detect_factor=0.6),
    "Data-driven timeline (METR long-run trend)": dict(capability_source="metr", metr_window="longrun"),
    "Fast timeline (METR recent trend)": dict(capability_source="metr", metr_window="recent"),
    "AI benefits are large (Goldman-style)": dict(gdp_uplift_pct=7.0, narrow_share_econ=0.2),
    "AI benefits are modest (Acemoglu-style)": dict(gdp_uplift_pct=1.0),
    "Low-risk world (AI less dangerous)": dict(base_risk=0.0005, conflict_risk_per_pair=0.0001, years_to_dangerous=15.0),
}


COUNTRIES_PATH = Path(__file__).resolve().parent.parent / "data" / "countries.csv"
CAPABILITY_BASES = {
    "blend": "Blend: 50% Tortoise index + 50% log private investment",
    "tortoise": "Tortoise Global AI Index 2024 only",
    "investment": "Private AI investment 2024 only (log scale)",
}
ESTIMATED_CAPABILITY = {"RUS": 0.20}  # countries absent from both sources (judgement, flagged)


def load_countries(path=COUNTRIES_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def compute_capability(df: pd.DataFrame, basis: str = "blend") -> pd.Series:
    """Relative frontier capability, leader = 1.
    Tortoise score is already 0-100 (US = 100). Investment is log-scaled between $0.1bn and the leader;
    countries outside the AI Index top 15 (< $0.86bn) are assumed to have $0.5bn."""
    t = df["tortoise_score_2024"] / 100
    inv = df["private_ai_investment_2024_bn"].fillna(0.5).clip(lower=0.1)
    inv_n = np.log10(inv / 0.1) / np.log10(inv.max() / 0.1)
    if basis == "tortoise":
        cap = t
    elif basis == "investment":
        cap = inv_n
    else:
        cap = 0.5 * t + 0.5 * inv_n
    est = df["iso3"].map(ESTIMATED_CAPABILITY)
    return cap.fillna(est).fillna(0.1).round(3)


def default_actors(basis: str = "blend") -> pd.DataFrame:
    """One row per country. Capability comes from published indicators (mixed: data, but the
    mapping to 'frontier capability' is a choice). Stake weight defaults to 0.5 + 0.5 × capability for
    every country — a deliberately neutral rule; edit it to encode rivalry or strategic culture (assumption)."""
    c = load_countries()
    cap = compute_capability(c, basis)
    return pd.DataFrame(dict(
        actor=c["country"], iso3=c["iso3"], region=c["region"],
        capability=cap, stake_weight=(0.5 + 0.5 * cap).round(2), signs_ban=True,
        estimated=c["tortoise_score_2024"].isna(),
    ))


WORLD_GDP_TRILLION = 117.0  # IMF WEO Oct 2025 projection for 2025, nominal


def params_table(p: Params) -> pd.DataFrame:
    rows = []
    d = asdict(p)
    for name, f in PARAM_FIELDS.items():
        m = f.metadata
        rows.append(dict(group=m["group"], parameter=m["label"], value=str(d[name]),
                         provenance=PROV_NAME[m["prov"]], description=m["help"]))
    return pd.DataFrame(rows)


__all__ = ["Params", "PARAM_FIELDS", "GROUPS", "PROV_BADGE", "PROV_COLOR", "PROV_NAME", "PRESETS", "DEFECTION_MODELS",
           "default_params", "default_actors", "params_table", "replace", "asdict",
           "load_countries", "compute_capability", "CAPABILITY_BASES", "WORLD_GDP_TRILLION"]
