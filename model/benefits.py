"""What each scenario gives up or gains in economy, health and science.

For each domain, the yearly benefit realized (as a share of its full potential) is
    narrow_share x narrow_adoption(t) x survival(t)  +  (1 - narrow_share) x frontier_level(t)
where
  narrow_adoption(t)  ramps from 0 to 1 over `narrow_maturity_years`, identical in every scenario
                      (narrow AI is not covered by a frontier ban or licensing);
  survival(t)         share of simulated futures with no catastrophe by year t;
  frontier_level(t)   capability-weighted progress of frontier AI, averaged over futures and set to
                      zero after a catastrophe (a catastrophe ends all benefits).
Potentials:
  economy  `gdp_uplift_pct` % of world GDP per year (Acemoglu ~1%/decade ... Goldman ~7%)
  health   `health_savings_bn` $bn per year, US-equivalent (Sahni et al.: $200-360bn)
  science  index, 100 = full potential (no credible dollar estimate exists)
"""
import numpy as np

from .params import WORLD_GDP_TRILLION, Params

DOMAINS = {
    "economy": ("Economy", "narrow_share_econ"),
    "health": ("Health", "narrow_share_health"),
    "science": ("Science", "narrow_share_science"),
}


def realized_share(sim: dict, p: Params, domain: str) -> np.ndarray:
    t = sim["years"].astype(float)
    narrow = np.minimum(1.0, t / max(p.narrow_maturity_years, 1e-9))
    ns = getattr(p, DOMAINS[domain][1])
    return ns * narrow * sim["survival"] + (1 - ns) * sim["frontier_level"]


def benefit_summary(sim: dict, p: Params) -> dict:
    t = sim["years"].astype(float)
    disc = (1 + p.discount_rate) ** -(t - 1)
    out = {}
    for dom in DOMAINS:
        share = realized_share(sim, p, dom)
        out[f"{dom}_share"] = share
        out[f"{dom}_avg_share"] = float((share * disc).sum() / disc.sum())
    gdp_tn = share_to_gdp = out["economy_share"] * p.gdp_uplift_pct / 100 * WORLD_GDP_TRILLION
    out["gdp_tn_per_year"] = gdp_tn
    out["gdp_tn_cum_pv"] = float((share_to_gdp * disc).sum())
    out["health_bn_per_year"] = out["health_share"] * p.health_savings_bn
    out["health_bn_cum_pv"] = float((out["health_bn_per_year"] * disc).sum())
    out["science_index"] = out["science_share"] * 100
    return out
