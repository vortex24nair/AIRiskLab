"""AI Ban vs. Verified Regulation vs. AI Race — interactive risk & trade-off lab.

Run with:   streamlit run app.py
"""
import json
from pathlib import Path
from dataclasses import asdict

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from model.benefits import DOMAINS, benefit_summary
from model.capability import T_NOW, THRESHOLD_LABELS, THRESHOLD_OPTIONS, WINDOWS, trend_summary
from model.explanations import PARAM_DETAILS, PRESET_DETAILS
from model.data import (DATA_PATH, annual_prob_from_poisson, coef_table, fit_models, load_treaties,
                        median_detection_lag)
from model.game_theory import defect_prob, phase_grid, threshold_gain
from model.params import (CAPABILITY_BASES, DEFECTION_MODELS, GROUPS, PARAM_FIELDS, PRESETS, PROV_COLOR, PROV_NAME,
                          WORLD_GDP_TRILLION, Params, default_actors, load_countries, params_table)
from model.simulation import SCENARIOS, simulate, sweep, tornado

st.set_page_config(page_title="AI Ban vs Regulation vs Race · Risk Lab", layout="wide")

# ---------------------------------------------------------------------------
# Styling: follows Streamlit's Light / Dark / System setting (menu ⋮ → Settings)
# ---------------------------------------------------------------------------
MODE = "dark" if (st.context.theme.type or "light") == "dark" else "light"
PALETTES = {
    "light": dict(bg="#fbfaf7", panel="#ffffff", border="#e3e0d8", text="#1d1d1b", muted="#6b6a65", grid="#ebe8e1",
                  ban="#1f7a6d", regulated="#2f5f9e", race="#b5452f", accent="#5b4b8a", covert="#a87b12",
                  orange="#c8702a", neutral="#8a8780", land="#d9d6ce", ocean="#fbfaf7", borderline="#cfcabe",
                  seq=["#f6ecd9", "#e3c396", "#cc8b55", "#b5452f", "#6e1f14"], mid="#ece9e2", template="plotly_white"),
    "dark": dict(bg="#121316", panel="#1a1c20", border="#2c2f36", text="#e8e6e1", muted="#9b9a95", grid="#262930",
                 ban="#5cb8a8", regulated="#7aa3d9", race="#e2775f", accent="#a99be0", covert="#d9b24c",
                 orange="#e0955a", neutral="#7c7f88", land="#1f2228", ocean="#121316", borderline="#3a3e47",
                 seq=["#23262d", "#4b4237", "#8c6a45", "#d0795a", "#f3c9a8"], mid="#2a2d34", template="plotly_dark"),
}
PAL = PALETTES[MODE]
BAN_C, REG_C, RACE_C, ACC_C, MUTED, COV_C = (PAL["ban"], PAL["regulated"], PAL["race"], PAL["accent"], PAL["muted"],
                                             PAL["covert"])
SC_COLOR = {"ban": BAN_C, "regulated": REG_C, "race": RACE_C}


def rgba(hex_color, a):
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


SC_FILL = {sc: rgba(c, .10) for sc, c in SC_COLOR.items()}
SEQ_SCALE = [[i / (len(PAL["seq"]) - 1), c] for i, c in enumerate(PAL["seq"])]

st.markdown(f"""
<style>
.block-container {{ padding-top: 4.75rem; max-width: 1400px; }}
.masthead {{ border-bottom: 1px solid {PAL["border"]}; padding-bottom: .9rem; margin-bottom: 1.2rem; }}
.masthead .eyebrow {{ font-size: .78rem; letter-spacing: .08em; text-transform: uppercase; color: {PAL["muted"]}; }}
.masthead h1 {{ font-family: "Source Serif 4", "Source Serif Pro", Georgia, serif; font-weight: 600; font-size: 2.1rem;
               margin: .15rem 0 .35rem 0; padding: 0; color: {PAL["text"]}; }}
.masthead p {{ color: {PAL["muted"]}; margin: 0; max-width: 62rem; }}
.card {{ background: {PAL["panel"]}; border: 1px solid {PAL["border"]}; border-radius: 6px; padding: 14px 16px;
        height: 100%; }}
.card .k {{ color: {PAL["muted"]}; font-size: .78rem; letter-spacing: .03em; }}
.card .v {{ font-size: 1.75rem; font-weight: 600; margin-top: 2px; font-variant-numeric: tabular-nums; }}
.card .s {{ color: {PAL["muted"]}; font-size: .82rem; line-height: 1.45; margin-top: 2px; }}
.card .bar {{ height: 3px; width: 28px; border-radius: 2px; margin-bottom: 8px; }}
.verdict {{ border-left: 3px solid {PAL["accent"]}; background: {PAL["panel"]}; padding: 12px 16px; border-radius: 0 6px 6px 0;
           border-top: 1px solid {PAL["border"]}; border-right: 1px solid {PAL["border"]}; border-bottom: 1px solid {PAL["border"]}; }}
.pill {{ display:inline-block; padding: 1px 9px; border-radius: 4px; font-size: .76rem; margin: 0 6px 6px 0;
        border: 1px solid {PAL["border"]}; color: {PAL["muted"]}; background: {PAL["panel"]}; }}
.legend-dot {{ display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:5px; vertical-align: middle; }}
</style>
""", unsafe_allow_html=True)

PLOT = dict(template=PAL["template"], paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(size=13, color=PAL["text"]), margin=dict(l=10, r=10, t=48, b=10),
            legend=dict(orientation="h", y=-0.2, yanchor="top", x=0), title_font=dict(size=15))


def fig_layout(fig, title, **kw):
    fig.update_layout(title=title, **PLOT, **kw)
    fig.update_xaxes(gridcolor=PAL["grid"], zerolinecolor=PAL["grid"], linecolor=PAL["border"])
    fig.update_yaxes(gridcolor=PAL["grid"], zerolinecolor=PAL["grid"], linecolor=PAL["border"])
    return fig


def card(col, label, value, sub, color):
    col.markdown(f'<div class="card"><div class="bar" style="background:{color}"></div><div class="k">{label}</div>'
                 f'<div class="v">{value}</div><div class="s">{sub}</div></div>', unsafe_allow_html=True)


def prov_tag(name):
    """Markdown badge for a parameter's provenance (works in widget labels)."""
    prov = PARAM_FIELDS[name].metadata["prov"]
    return f':{PROV_COLOR[prov]}-badge[{PROV_NAME[prov]}]'


def prov_txt(name):
    return f'[{PROV_NAME[PARAM_FIELDS[name].metadata["prov"]]}]'


def sc_label(sc):
    return f'<span class="legend-dot" style="background:{SC_COLOR[sc]}"></span>{SCENARIOS[sc]}' 


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def lines(fig, sims, key, scale=1.0, names=None, **kw):
    for sc, sim in sims.items():
        fig.add_trace(go.Scatter(x=sim["years"], y=np.asarray(sim[key]) * scale,
                                 name=(names or SCENARIOS)[sc], line=dict(color=SC_COLOR[sc], width=3), **kw))
    return fig


# ---------------------------------------------------------------------------
# Data + fits (cached)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Fitting historical models…")
def get_fit(mtime: float):
    return fit_models(load_treaties())


fit = get_fit(DATA_PATH.stat().st_mtime)
countries_meta = load_countries()

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
defaults = asdict(Params())
for k, v in defaults.items():
    st.session_state.setdefault(k, v)
st.session_state.setdefault("actors", default_actors())


def reset_all():
    for k, v in defaults.items():
        st.session_state[k] = v
    st.session_state["actors"] = default_actors()
    st.session_state["preset"] = "Balanced baseline"


def load_preset(name):
    st.session_state["preset"] = name
    apply_preset()


def apply_preset():
    over = PRESETS[st.session_state["preset"]]
    for k, v in defaults.items():
        st.session_state[k] = over.get(k, v)


with st.sidebar:
    st.markdown("### Model settings")
    st.selectbox("Scenario preset", list(PRESETS), key="preset", on_change=apply_preset,
                 help="Loads a coherent set of assumptions. You can tweak anything afterwards.")
    st.caption(PRESET_DETAILS[st.session_state["preset"]]["summary"] +
               " Full explanations of every preset and setting are in the **Guide** tab.")
    defection_model = st.radio("How do countries decide to cheat?", list(DEFECTION_MODELS),
                               format_func=DEFECTION_MODELS.get, key="defection_model")
    uncertainty = st.toggle("Propagate data uncertainty", value=True,
                            help="Each Monte Carlo run draws a different bootstrap fit of the historical data, "
                                 "so the small sample size shows up in the results.")
    st.markdown(":green-badge[Data] fitted to records  \n:orange-badge[Mixed] history plus judgement  \n:red-badge[Assumption] set by you")
    st.caption("Hover the ? next to a setting for a summary, or open the Guide tab for a full explanation. Light or dark theme: ⋮ menu → Settings.")
    for g in GROUPS:
        if g == "Game theory" and defection_model != "game":
            continue
        with st.expander(g, expanded=g == "Ban & verification"):
            for name, f in PARAM_FIELDS.items():
                m = f.metadata
                if m["group"] != g:
                    continue
                label = f'{m["label"]} {prov_tag(name)}'
                dv = defaults[name]
                metr_on = st.session_state.get("capability_source", "manual") == "metr"
                if name == "capability_source":
                    st.radio(label, ["manual", "metr"], key=name, help=m["help"], horizontal=True,
                             format_func={"manual": "Manual slider", "metr": "Fitted to METR data"}.get)
                    continue
                if name in ("metr_window", "metr_threshold_hours", "trend_slowdown") and not metr_on:
                    continue
                if name == "years_to_dangerous" and metr_on:
                    continue
                if name == "metr_window":
                    st.selectbox(label, list(WINDOWS), key=name, help=m["help"], format_func=lambda w: WINDOWS[w][0])
                    continue
                if name == "metr_threshold_hours":
                    st.select_slider(label, THRESHOLD_OPTIONS, key=name, help=m["help"], format_func=THRESHOLD_LABELS.get)
                    continue
                if isinstance(dv, bool):
                    st.toggle(label, key=name, help=m["help"])
                elif isinstance(dv, int):
                    st.slider(label, int(m["lo"]), int(m["hi"]), step=int(m["step"]), key=name, help=m["help"])
                else:
                    fmt = "%.4f" if m["step"] < 0.001 else ("%.3f" if m["step"] < 0.01 else "%.2f")
                    st.slider(label, float(m["lo"]), float(m["hi"]), step=float(m["step"]), key=name,
                              help=m["help"], format=fmt)
    st.button("Reset to defaults", width="stretch", on_click=reset_all)

p = Params(**{k: type(defaults[k])(st.session_state[k]) for k in defaults})
actors = st.session_state["actors"]


# ---------------------------------------------------------------------------
# Simulation (cached on all inputs)
# ---------------------------------------------------------------------------
def _key(df):
    return json.dumps(df.to_dict("records"), sort_keys=True, default=str)


@st.cache_data(show_spinner="Running Monte Carlo for three scenarios…", max_entries=64)
def run_all(params_json, actors_json, model, unc, mtime):
    q = Params(**json.loads(params_json))
    a = pd.DataFrame(json.loads(actors_json))
    return {sc: simulate(q, a, fit, sc, model, unc, seed=1) for sc in SCENARIOS}


@st.cache_data(show_spinner="Running sensitivity analysis (~80 simulations)…", max_entries=16)
def run_tornado(params_json, actors_json, model, unc, a_sc, b_sc, mtime):
    return tornado(Params(**json.loads(params_json)), pd.DataFrame(json.loads(actors_json)), fit, model, unc,
                   a_sc, b_sc)


@st.cache_data(show_spinner="Sweeping parameter…", max_entries=32)
def run_sweep(params_json, actors_json, model, unc, name, mtime):
    m = PARAM_FIELDS[name].metadata
    vals = np.linspace(m["lo"], m["hi"], 11)
    return sweep(Params(**json.loads(params_json)), pd.DataFrame(json.loads(actors_json)), fit, name, vals, model, unc)


mtime = DATA_PATH.stat().st_mtime
pj, aj = json.dumps(asdict(p)), _key(actors)
sims = run_all(pj, aj, defection_model, uncertainty, mtime)
ben = {sc: benefit_summary(sims[sc], p) for sc in SCENARIOS}
ban, reg, race = sims["ban"], sims["regulated"], sims["race"]
names, isos = actors["actor"].tolist(), actors["iso3"].tolist() if "iso3" in actors else [None] * len(actors)
H = p.horizon_years

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown('<div class="masthead"><div class="eyebrow">Policy simulation · Monte Carlo · historical data</div>'
            '<h1>Global AI ban, verified regulation, or open race?</h1>'
            '<p>Extinction-level AI risk and economic, health and science trade-offs under three policies, anchored to '
            'treaty-compliance history, METR capability measurements and published research. Every assumption is '
            'labelled and adjustable.</p></div>', unsafe_allow_html=True)

cols = st.columns(3)
for col, sc in zip(cols, SCENARIOS):
    s, b = sims[sc], ben[sc]
    regime = f' · regime intact {pct(s["ban_intact"][-1], 0)}' if sc != "race" else ""
    card(col, f"{SCENARIOS[sc]} · catastrophe risk", pct(s["p_cat"]),
         f'±{pct(1.96 * s["se"])} · {H} yrs{regime}<br>'
         f'Economic potential realized <b>{pct(b["economy_avg_share"], 0)}</b> · '
         f'health <b>{pct(b["health_avg_share"], 0)}</b> · science <b>{pct(b["science_avg_share"], 0)}</b>',
         SC_COLOR[sc])
st.write("")

tabs = st.tabs(["Overview", "Guide", "Trade-offs", "World map", "Countries", "Regimes", "Capability trend",
                "Race dynamics", "Game theory", "Sensitivity", "Treaty data", "Assumptions & sources"])
T_OVER, T_GUIDE, T_TRADE, T_MAP, T_COUNTRY, T_REGIME, T_CAP, T_RACE, T_GAME, T_SENS, T_HIST, T_ASSUME = tabs

# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------
with T_OVER:
    order = sorted(SCENARIOS, key=lambda sc: sims[sc]["p_cat"])
    gdp = {sc: ben[sc]["gdp_tn_cum_pv"] for sc in SCENARIOS}
    st.markdown(
        f'<div class="verdict"><b>Under the current assumptions</b>, ranked by catastrophe risk over {H} years: '
        + " &lt; ".join(f'<b style="color:{SC_COLOR[sc]}">{SCENARIOS[sc]} {pct(sims[sc]["p_cat"])}</b>' for sc in order)
        + f'. Discounted AI-driven GDP gains: ban <b>${gdp["ban"]:.0f}T</b>, regulation <b>${gdp["regulated"]:.0f}T</b>, '
          f'race <b>${gdp["race"]:.0f}T</b>. A catastrophe ends all benefits, so the race loses some of its speed '
          f'advantage to risk. <br><span style="color:{MUTED}">Absolute numbers are driven by assumptions. Trust the '
          f'<i>comparison</i>, the <i>Trade-offs</i> tab and the <i>Sensitivity</i> tab more than any single '
          f'figure.</span></div>', unsafe_allow_html=True)
    st.write("")
    a, b = st.columns([3, 2])
    with a:
        fig = go.Figure()
        for sc, s in sims.items():
            se = np.sqrt(np.maximum(s["cum_cat"] * (1 - s["cum_cat"]), 1e-12) / p.n_runs) * 1.96
            fig.add_trace(go.Scatter(x=np.r_[s["years"], s["years"][::-1]],
                                     y=np.r_[s["cum_cat"] + se, (s["cum_cat"] - se)[::-1]] * 100,
                                     fill="toself", fillcolor=SC_COLOR[sc], opacity=.15, line=dict(width=0),
                                     hoverinfo="skip", showlegend=False))
        lines(fig, sims, "cum_cat", 100)
        st.plotly_chart(fig_layout(fig, "Cumulative probability of catastrophe", xaxis_title="Years from now",
                                   yaxis_title="%"), width="stretch")
    with b:
        fig = go.Figure()
        for sc, s in sims.items():
            b_ = ben[sc]
            fig.add_trace(go.Scatter(x=[s["p_cat"] * 100], y=[b_["gdp_tn_cum_pv"]], mode="markers+text",
                                     text=[SCENARIOS[sc]], textposition="top center",
                                     marker=dict(size=22, color=SC_COLOR[sc], line=dict(width=1.5, color=PAL["bg"])),
                                     error_x=dict(type="data", array=[1.96 * s["se"] * 100], color=SC_COLOR[sc]),
                                     name=SCENARIOS[sc], showlegend=False))
        st.plotly_chart(fig_layout(fig, "Risk vs. benefit", xaxis_title="Catastrophe risk (%)",
                                   yaxis_title="Discounted GDP gains ($T)"), width="stretch")
    st.markdown(
        f'<span class="pill">Covert-cheating hazard: {pct(np.median(ban["h_cov"]), 2)}/yr (ban)</span>'
        f'<span class="pill">Open-defection hazard: {pct(np.median(ban["h_open"]), 2)}/yr</span>'
        f'<span class="pill">Detection, year 1 → {H}: ban {pct(ban["detect_curve"][0])} → {pct(ban["detect_curve"][-1])}, '
        f'regulation {pct(reg["detect_curve"][0])} → {pct(reg["detect_curve"][-1])}</span>'
        f'<span class="pill">Cheating model: {DEFECTION_MODELS[defection_model]}</span>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Guide: every preset and every setting explained
# ---------------------------------------------------------------------------
def _fmt_val(name, v):
    if name == "capability_source":
        return {"manual": "Manual", "metr": "Fitted to METR data"}.get(v, v)
    if name == "metr_window":
        return WINDOWS[v][0] if v in WINDOWS else v
    if name == "metr_threshold_hours":
        return THRESHOLD_LABELS.get(v, f"{v:g} h")
    if isinstance(v, bool):
        return "On" if v else "Off"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


with T_GUIDE:
    st.markdown("Plain-language explanations of every **scenario preset** and every **setting** in the sidebar: what it "
                "represents, how the simulation uses it, what low and high values mean, and where the default comes from. "
                "The full equations are in the README.")
    g1, g2 = st.tabs(["Scenario presets", "Settings, one by one"])
    with g1:
        st.markdown(f"The active preset is **{st.session_state['preset']}**. Loading a preset resets every setting to its "
                    "default and then applies the preset's changes.")
        for name, over in PRESETS.items():
            info = PRESET_DETAILS[name]
            active = " (active)" if name == st.session_state["preset"] else ""
            with st.expander(f"{name}{active}", expanded=bool(active)):
                st.markdown(f"**{info['summary']}**")
                st.markdown(" ".join(info["detail"].split()))
                st.markdown(f"*What to look for:* {info['look_for']}")
                if over:
                    st.dataframe(pd.DataFrame([{"Setting": PARAM_FIELDS[k].metadata["label"],
                                                "Default": _fmt_val(k, defaults[k]), "This preset": _fmt_val(k, v)}
                                               for k, v in over.items()]), width="stretch", hide_index=True)
                else:
                    st.caption("Changes nothing: every setting stays at its default.")
                st.button("Load this preset", key=f"load_{name}", on_click=load_preset, args=(name,),
                          disabled=bool(active))
    with g2:
        q = st.text_input("Search settings", placeholder="e.g. smuggling, defense, threshold", key="guide_search")
        st.markdown(":green-badge[Data] fitted to records · :orange-badge[Mixed] history plus judgement · "
                    ":red-badge[Assumption] set by you")
        for grp in GROUPS:
            pnames = [n for n, f in PARAM_FIELDS.items() if f.metadata["group"] == grp]
            if q:
                ql = q.lower()
                pnames = [n for n in pnames if ql in (PARAM_FIELDS[n].metadata["label"] + " " + n + " " +
                                                    " ".join(PARAM_DETAILS[n].values())).lower()]
            if not pnames:
                continue
            st.markdown(f"#### {grp}")
            for n in pnames:
                m, d = PARAM_FIELDS[n].metadata, PARAM_DETAILS[n]
                cur = getattr(p, n)
                changed = " · changed" if cur != defaults[n] else ""
                with st.expander(f'{m["label"]} — {_fmt_val(n, cur)}{changed}', expanded=bool(q)):
                    rng = "—" if m["lo"] is None else f'{_fmt_val(n, m["lo"])} to {_fmt_val(n, m["hi"])}'
                    st.markdown(f'{prov_tag(n)} &nbsp; Default **{_fmt_val(n, defaults[n])}** · range {rng} · '
                                f'current **{_fmt_val(n, cur)}** · code name `{n}`')
                    st.markdown(f"**What it is.** {d['what']}")
                    st.markdown(f"**How the model uses it.** {d['how']}")
                    st.markdown(f"**Low vs. high values.** {d['range']}")
                    st.markdown(f"**Evidence and default.** {d['evidence']}")

# ---------------------------------------------------------------------------
# Trade-offs
# ---------------------------------------------------------------------------
with T_TRADE:
    st.markdown("What each policy **gives up or gains**. Narrow AI (protein folding, diagnostics, logistics models below "
                "frontier compute thresholds) keeps working in every scenario; frontier gains depend on how far frontier "
                "AI gets; a catastrophe ends all benefits in that future.")
    cs = st.columns(3)
    for col, (dom, (label, _)) in zip(cs, DOMAINS.items()):
        fig = go.Figure()
        for sc in SCENARIOS:
            fig.add_trace(go.Scatter(x=sims[sc]["years"], y=ben[sc][f"{dom}_share"] * 100, name=SCENARIOS[sc],
                                     line=dict(color=SC_COLOR[sc], width=3)))
        fig_layout(fig, f"{label}: share of potential realized", xaxis_title="Year", yaxis_title="%", height=360,
                   yaxis_range=[0, 100])
        fig.update_layout(legend=dict(orientation="h", y=-0.3, yanchor="top", x=0), margin=dict(l=10, r=10, t=48, b=10))
        col.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    rows = []
    for sc in SCENARIOS:
        b_ = ben[sc]
        rows.append({"Scenario": SCENARIOS[sc], "Catastrophe risk": pct(sims[sc]["p_cat"]),
                     "GDP gains, discounted ($T)": round(b_["gdp_tn_cum_pv"], 1),
                     f"GDP gain in year {H} ($T/yr)": round(float(b_["gdp_tn_per_year"][-1]), 2),
                     "Health savings, discounted ($bn, US-equiv.)": round(b_["health_bn_cum_pv"]),
                     "Science potential realized (avg)": pct(b_["science_avg_share"], 0)})
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    st.markdown("##### The price of safety")
    pairs = [("ban", "regulated"), ("regulated", "race"), ("ban", "race")]
    cs = st.columns(3)
    for col, (x, y) in zip(cs, pairs):
        drisk = (sims[y]["p_cat"] - sims[x]["p_cat"]) * 100   # >0: x is safer
        dgdp = ben[y]["gdp_tn_cum_pv"] - ben[x]["gdp_tn_cum_pv"]  # >0: y is richer
        safer, other = (x, y) if drisk > 0 else (y, x)
        richer = y if dgdp > 0 else x
        if abs(drisk) < 0.05:
            txt, sub = "≈ same risk", f"GDP difference ${dgdp:+.1f}T"
        elif safer == richer or abs(dgdp) < 0.05:
            txt, sub = "No trade-off", f"{SCENARIOS[safer]} is safer and at least as prosperous"
        else:
            txt = f"${abs(dgdp) / abs(drisk):.1f}T per pp"
            sub = (f"{SCENARIOS[safer]} avoids {abs(drisk):.1f} pp of risk and gives up ${abs(dgdp):.1f}T "
                   f"of discounted GDP vs {SCENARIOS[other]}")
        card(col, f"{SCENARIOS[x]} vs {SCENARIOS[y]}", txt, sub, ACC_C)
    st.caption("“$T per pp” = discounted GDP given up for each percentage point of extinction-level risk avoided. "
               "Whether that is worth it is a value judgement, so the model doesn't make it for you. For scale, world GDP "
               f"is about ${WORLD_GDP_TRILLION:.0f}T per year (IMF).")

    with st.expander("Evidence behind the benefit numbers, and what is *not* modelled", expanded=False):
        st.markdown("""
**Economy: the published range is wide, so the default sits in the middle.**
- *Optimistic:* Goldman Sachs Research (2023) estimates generative AI could raise global GDP by about 7% (~$7T) over
  ten years of widespread adoption.
- *Skeptical:* Acemoglu (*Economic Policy*, 2025) finds no more than a 0.66% rise in total factor productivity over
  ten years, roughly a 1% GDP boost.
- Default 3%/yr at full deployment; presets "AI benefits are large" (7%) and "modest" (1%) bracket it.

**Health.** Sahni, Stein, Zemmel & Cutler (NBER) estimate 5–10% savings in US healthcare spending, about $200–360bn a
year, *using today's technologies*. That is why most health gains are assigned to narrow AI that a frontier ban would
not stop.

**Science.** AlphaFold, a narrow model, has predicted over 200 million protein structures and is used by over 2 million
researchers. There is no credible dollar estimate for science as a whole, so science is shown as an index.

**Cost of regulation.** Janßen et al. (NBER) found that after GDPR about a third of apps left the Google Play store and
new app entry fell by about half. Kollnig & Binns dispute this, pointing to the lack of a control group and to Google's
own store clean-up. The *licensed development speed* slider (default 70% of race speed) is where this uncertainty
lives.

**Not modelled (in either direction):** who gets the gains (Acemoglu expects AI to widen the gap between capital and
labour income); job displacement; non-catastrophic harms (misinformation, surveillance, accidents); defensive benefits of
AI such as cybersecurity and biosecurity; the political feasibility of each regime; benefits beyond the 30-year horizon
(which a catastrophe would also erase).
""")

# ---------------------------------------------------------------------------
# World map
# ---------------------------------------------------------------------------
METRICS = {
    "country_progress": ("Average progress toward dangerous AI", "% of threshold", 100),
    "country_dangerous": ("Chance the country holds dangerous AI", "%", 100),
    "country_covert": ("Chance the country runs a covert program", "%", 100),
    "country_risk": ("Annual catastrophe risk contributed", "% per year", 100),
    "country_source": ("Cumulative chance a catastrophe starts here", "%", 100),
}
MAP_VIEWS = {
    "Global ban": ("ban", None), "Verified regulation": ("regulated", None), "Open race": ("race", None),
    "Race − ban": ("race", "ban"), "Race − regulation": ("race", "regulated"), "Regulation − ban": ("regulated", "ban"),
}
GEO = dict(bgcolor="rgba(0,0,0,0)", showframe=False, showcoastlines=False, showland=True, landcolor=PAL["land"],
           showocean=True, oceancolor=PAL["ocean"], showcountries=True, countrycolor=PAL["borderline"],
           projection_type="natural earth", lataxis_range=[-58, 85], resolution=50, projection_scale=1.05)
MAP_CONFIG = {"topojsonURL": "app/static/"}  # bundled world map, works offline

with T_MAP:
    st.markdown("Watch how AI capability and risk spread across countries, year by year. Press play to animate from year 1. "
                "Countries in the flat base colour are not modelled.")
    m1, m2, m3 = st.columns([2, 3, 1])
    metric = m1.selectbox("Metric", list(METRICS), format_func=lambda k: METRICS[k][0], key="map_metric")
    view = m2.radio("Scenario", list(MAP_VIEWS), horizontal=True, key="map_view")
    step = m3.select_slider("Frame every", [1, 2, 3, 5], value=1, format_func=lambda x: f"{x} yr")
    label, unit, k = METRICS[metric]
    s1, s2 = MAP_VIEWS[view]
    mat = sims[s1][metric] - (sims[s2][metric] if s2 else 0)
    yrs = ban["years"]
    keep = [i for i in range(len(yrs)) if (i + 1) % step == 0 or i == len(yrs) - 1]
    long = pd.DataFrame([dict(year=int(yrs[i]), iso3=isos[j], country=names[j], value=float(mat[i, j]) * k)
                         for i in keep for j in range(len(names)) if isinstance(isos[j], str)])
    if s2:
        vmax = max(float(np.abs(long["value"]).max()), 1e-6)
        scale, rng_ = [[0, SC_COLOR[s2]], [0.5, PAL["mid"]], [1, SC_COLOR[s1]]], [-vmax, vmax]
    else:
        vmax = max(float(long["value"].max()), 1e-6)
        scale, rng_ = SEQ_SCALE, [0, vmax]
    fig = px.choropleth(long, locations="iso3", color="value", hover_name="country", animation_frame="year",
                        color_continuous_scale=scale, range_color=rng_, labels=dict(value=unit),
                        hover_data={"iso3": False, "value": ":.2f"})
    fig.update_geos(**GEO)
    fig.update_layout(height=600, template=PAL["template"], paper_bgcolor="rgba(0,0,0,0)", font=dict(color=PAL["text"]),
                      margin=dict(l=0, r=0, t=40, b=0), title=f"{label} · {view}",
                      coloraxis_colorbar=dict(title=unit, thickness=12))
    if fig.frames:  # open on the final year; ▶ replays the whole timeline from year 1
        fig.data[0].z = fig.frames[-1].data[0].z
        fig.layout.sliders[0].active = len(fig.frames) - 1
    if fig.layout.updatemenus:
        fig.layout.updatemenus[0].buttons[0].args[1]["frame"]["duration"] = 450
        fig.layout.updatemenus[0].buttons[0].args[1]["transition"]["duration"] = 200
    st.plotly_chart(fig, width="stretch", config=MAP_CONFIG)

    st.markdown("##### Leaderboard")
    yr_pick = st.slider("Year", 1, int(yrs[-1]), int(yrs[-1]), key="map_year")
    i = yr_pick - 1
    lb = pd.DataFrame({"country": names, **{sc: sims[sc][metric][i] * k for sc in SCENARIOS}})
    lb = lb.sort_values(s1, ascending=False).head(12)
    fig = go.Figure()
    for sc in SCENARIOS:
        fig.add_trace(go.Bar(y=lb["country"], x=lb[sc], name=SCENARIOS[sc], orientation="h", marker_color=SC_COLOR[sc]))
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_layout(fig, f"Top 12 · {label} · year {yr_pick}", barmode="group", height=560,
                               xaxis_title=unit), width="stretch")

# ---------------------------------------------------------------------------
# Countries
# ---------------------------------------------------------------------------
with T_COUNTRY:
    left, right = st.columns([1, 2])
    with left:
        st.markdown("#### Country profile")
        who = st.selectbox("Country", names, key="profile_country")
        j = names.index(who)
        row = actors.iloc[j]
        meta = countries_meta[countries_meta["country"] == who]
        meta = meta.iloc[0] if len(meta) else None

        def _fmt(v, f):
            return f.format(v) if meta is not None and pd.notna(v) else "—"

        cA, cB = st.columns(2)
        card(cA, "Tortoise AI Index 2024", _fmt(meta["tortoise_score_2024"], "{:.0f}") if meta is not None else "—",
             f'rank {_fmt(meta["tortoise_rank_2024"], "{:.0f}")} of 83' if meta is not None else "", ACC_C)
        card(cB, "Private AI investment 2024",
             _fmt(meta["private_ai_investment_2024_bn"], "${:.1f}B") if meta is not None else "—",
             "Stanford AI Index 2025" if meta is not None and pd.notna(meta["private_ai_investment_2024_bn"])
             else "not in AI Index top 15", COV_C)
        st.write("")
        cC, cD = st.columns(2)
        card(cC, "Capability index (model)", f'{row["capability"]:.2f}',
             "estimated" if bool(row.get("estimated", False)) else "leader = 1.00", BAN_C)
        card(cD, "Stake weight · signs", f'{row["stake_weight"]:.2f}', "signs" if row["signs_ban"] else "holdout",
             RACE_C)
        if meta is not None and isinstance(meta.get("notes"), str):
            st.caption(meta["notes"])
        st.write("")
        hz = H - 1
        st.markdown(
            f'<div class="verdict">By year {H}, <b>{who}</b> holds dangerous AI in '
            + ", ".join(f'<b style="color:{SC_COLOR[sc]}">{pct(sims[sc]["country_dangerous"][hz, j])}</b> of '
                        f'{SCENARIOS[sc].lower()} futures' for sc in SCENARIOS)
            + f'. It runs a covert program at some point in {pct(ban["cheat_share"][j])} of ban futures and '
              f'{pct(reg["cheat_share"][j])} of regulation futures.</div>', unsafe_allow_html=True)
    with right:
        fig = go.Figure()
        for sc in SCENARIOS:
            fig.add_trace(go.Scatter(x=sims[sc]["years"], y=sims[sc]["country_progress"][:, j] * 100,
                                     name=f"Progress · {SCENARIOS[sc]}", line=dict(color=SC_COLOR[sc], width=3)))
        for sc in ("ban", "regulated"):
            fig.add_trace(go.Scatter(x=sims[sc]["years"], y=sims[sc]["country_covert"][:, j] * 100,
                                     name=f"Covert program · {SCENARIOS[sc]}",
                                     line=dict(color=SC_COLOR[sc], width=2, dash="dot")))
        st.plotly_chart(fig_layout(fig, f"{who}: road to dangerous AI", xaxis_title="Year",
                                   yaxis_title="% (100 = dangerous-AI threshold)", height=340), width="stretch")
        fig = go.Figure()
        for sc in SCENARIOS:
            fig.add_trace(go.Scatter(x=sims[sc]["years"], y=sims[sc]["country_risk"][:, j] * 100, name=SCENARIOS[sc],
                                     line=dict(color=SC_COLOR[sc], width=3), fill="tozeroy", fillcolor=SC_FILL[sc]))
        st.plotly_chart(fig_layout(fig, f"{who}: annual catastrophe risk it contributes", xaxis_title="Year",
                                   yaxis_title="% per year", height=320), width="stretch")

    st.divider()
    st.markdown("#### Edit countries")
    st.markdown("*Capability* (:orange-badge[Mixed]) is computed from published indicators (choose the basis below). *Stake weight* (:red-badge[Assumption]) (how "
                "much a country values an AI edge, which drives who is tempted to cheat) defaults to the neutral rule "
                "0.5 + 0.5 × capability for everyone; change it if you want to encode rivalry. Untick *signs_ban* to make "
                "a country a holdout that races in both the ban and regulation scenarios.")
    b1, b2 = st.columns([3, 1])
    basis = b1.radio("Capability basis", list(CAPABILITY_BASES), format_func=CAPABILITY_BASES.get, horizontal=True,
                     key="cap_basis")
    if b2.button("Rebuild from data", width="stretch"):
        st.session_state["actors"] = default_actors(basis)
        st.rerun()
    edited = st.data_editor(actors, num_rows="dynamic", width="stretch", hide_index=True, disabled=["estimated"],
                            column_config={
                                "iso3": st.column_config.TextColumn(help="ISO 3166 alpha-3 code, used for the map"),
                                "capability": st.column_config.NumberColumn(min_value=0.01, max_value=1.0, step=0.01),
                                "stake_weight": st.column_config.NumberColumn(min_value=0.0, max_value=3.0, step=0.05),
                                "signs_ban": st.column_config.CheckboxColumn(label="signs (ban/regime)")})
    if st.button("Apply country changes", type="primary"):
        st.session_state["actors"] = edited.dropna(subset=["actor"]).reset_index(drop=True)
        st.rerun()
    st.caption("Sources: Tortoise Media Global AI Index 2024; Stanford HAI AI Index 2025 (private AI investment by "
               "country, 2024); Epoch AI GPU cluster data (notes column).")

# ---------------------------------------------------------------------------
# Regimes & verification
# ---------------------------------------------------------------------------
with T_REGIME:
    st.markdown("Both regimes rely on the same verification technology (unless you switch it off for the ban). "
                "**The ban** prohibits frontier training; **verified regulation** licenses it, with compute reporting, "
                "chip tracking and proof-of-training.")
    regs = {sc: sims[sc] for sc in ("ban", "regulated")}
    a, b = st.columns(2)
    with a:
        fig = go.Figure()
        lines(fig, regs, "ban_intact", 100, names={"ban": "Ban intact", "regulated": "Regulation regime intact"})
        for sc, s in regs.items():
            fig.add_trace(go.Scatter(x=s["years"], y=s["covert_frac"] * 100, name=f"Covert program active · {SCENARIOS[sc]}",
                                     line=dict(color=SC_COLOR[sc], width=2, dash="dot")))
        st.plotly_chart(fig_layout(fig, "Does the regime hold?", xaxis_title="Year", yaxis_title="% of futures"),
                        width="stretch")
    with b:
        fig = go.Figure()
        lines(fig, regs, "detect_curve", 100)
        st.plotly_chart(fig_layout(fig, "Yearly chance a covert program is caught",
                                   xaxis_title="Year", yaxis_title="%"), width="stretch")
        st.caption("Rises as chip mechanisms roll out, then falls as algorithmic progress erodes fixed compute thresholds.")
    a, b = st.columns(2)
    for col, sc in zip((a, b), regs):
        s = regs[sc]
        cy, cc = s["collapse_year"], s["collapse_cause"]
        fig = go.Figure()
        for cause, colr in [("Open withdrawal / defection", PAL["orange"]), ("Detected violation, enforcement failed", RACE_C)]:
            fig.add_trace(go.Histogram(x=cy[cc == cause], name=cause, marker_color=colr,
                                       xbins=dict(start=.5, end=H + .5, size=1)))
        col.plotly_chart(fig_layout(fig, f"{SCENARIOS[sc]}: why and when it collapses", barmode="stack",
                                    xaxis_title="Year", yaxis_title="Futures", height=330), width="stretch")
    cs = st.columns(4)
    for i, sc in enumerate(regs):
        s = regs[sc]
        fc = s["first_covert"]
        card(cs[2 * i], f"{SCENARIOS[sc]}: covert program ever started", pct(np.mean(~np.isnan(fc))),
             f'median first year {np.nanmedian(fc):.0f}' if np.any(~np.isnan(fc)) else "never", SC_COLOR[sc])
        card(cs[2 * i + 1], f"{SCENARIOS[sc]}: violations caught / future", f'{s["n_detected"].mean():.2f}',
             f'{s["n_enforced"].mean():.2f} shut down by enforcement', SC_COLOR[sc])
    st.write("")
    share = pd.DataFrame(dict(actor=names, ban=ban["cheat_share"] * 100, regulated=reg["cheat_share"] * 100))
    share = share.sort_values("ban")
    fig = go.Figure()
    for sc in ("ban", "regulated"):
        fig.add_trace(go.Bar(x=share[sc], y=share["actor"], orientation="h", name=SCENARIOS[sc],
                             marker_color=SC_COLOR[sc]))
    st.plotly_chart(fig_layout(fig, "Chance each country runs a covert program at some point", barmode="group",
                               xaxis_title="% of futures", height=max(420, 26 * len(share))), width="stretch")

    with st.expander("How verified regulation would work, with the evidence for and against", expanded=True):
        st.markdown("""
**What the regime does.** Frontier training runs above a compute threshold need a licence, safety evaluations and
reporting; AI chips carry hardware mechanisms; cryptographic proof-of-training lets inspectors check what was trained.
A real-world anchor: the EU AI Act already presumes general-purpose models trained with more than 10^25 FLOP pose
systemic risk.

**Reasons it could work**
- *Chip-level mechanisms are being designed.* RAND has proposed "hardware-enabled governance mechanisms" such as offline
  licensing, where chips need periodically renewed keys. CNAS proposes similar operating licences.
- *Location tracking is feasible.* CSET assessed location-verification methods and found ping-based location
  verification plus physical inspections the best-suited options.
- *Verification looks possible without breakthroughs.* Oxford's AI Governance Initiative report concludes many
  international AI agreements could be verified without speculative technical advances.
- *A legal path lowers the incentive to cheat*, the same bargain the NPT struck on peaceful nuclear energy.

**Reasons it could fail**
- *Smuggling already happens at scale.* Epoch AI estimates 290,000–1.6 million H100-equivalents were smuggled to China
  through 2025, a median of roughly a third of China's compute. → *Share of frontier compute tracked* slider.
- *Thresholds erode.* The compute needed for a given language-model performance halves roughly every 8 months
  (95% CI 5–14), so fixed compute rules capture less each year. → *Algorithmic erosion* slider.
- *The key mechanisms are immature.* A 2026 hardware-governance taxonomy finds that the mechanisms treaty verification
  needs most (on-chip compute metering, cryptographic proof-of-training) are also the least mature. → *Years to deploy*
  slider.
- *Location isn't use.* CSET notes location verification cannot detect diversion to an unauthorized user when the chip
  doesn't move.
- *Regulatory capture or false assurance* could make licensed AI no safer. → *Risk multiplier for licensed AI* can go
  above 1.
- *History:* the NPT allowed peaceful use and still saw covert weapons programs (Iraq, North Korea, Iran, Libya, Syria).
""")

# ---------------------------------------------------------------------------
# Capability trend (METR)
# ---------------------------------------------------------------------------
def _dt(t):
    t = np.atleast_1d(t)
    return pd.to_datetime([f"{int(x)}-01-01" for x in t]) + pd.to_timedelta((t % 1) * 365.25, unit="D")


with T_CAP:
    win = p.metr_window
    thr = p.metr_threshold_hours
    ts = trend_summary(win, thr, p.trend_slowdown)
    if p.capability_source != "metr":
        st.info("The simulation is currently using the **manual** timeline "
                f"({p.years_to_dangerous:g} years for the leader). Switch *Capability timeline* to "
                "**Fitted to METR data** in the sidebar's *Capabilities* section to drive it from this trend. "
                "The chart below shows the fit either way.")
    st.markdown("METR measures the **50% time horizon**: the length of task, in human working time, that an AI agent "
                "completes on its own half the time. Horizons here are recomputed from METR's public run data "
                "(diversity-weighted logistic fit per model) and fitted on *frontier* models, those that beat every earlier one.")
    c = st.columns(4)
    card(c[0], "Doubling time", f'{ts["doubling_point"]:.1f} months',
         f'90% CI {ts["doubling_ci"][0]:.1f}–{ts["doubling_ci"][1]:.1f}', ACC_C)
    card(c[1], "Trend horizon today", f'{ts["horizon_now_h"]:.0f} h',
         "extrapolated past the last measurement", REG_C)
    card(c[2], "Leader reaches threshold in", f'{ts["years_point"]:.1f} yrs',
         f'90% CI {ts["years_ci"][0]:.1f}–{ts["years_ci"][1]:.1f} · slowdown {p.trend_slowdown:.0%}/yr', RACE_C)
    card(c[3], "Threshold (assumption)", THRESHOLD_LABELS.get(thr, f"{thr:g} h"), "at 50% reliability", COV_C)
    st.write("")

    d = ts["data"]
    end_t = T_NOW + max(ts["years_ci"][1], ts["years_point"]) + 0.5
    tt = np.linspace(d["t"].min(), end_t, 160)
    a_, b_ = ts["point"]
    dr = ts["draws"]
    band = np.array([2 ** (dr[:, 0] + dr[:, 1] * x) / 60 for x in tt])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=np.r_[_dt(tt), _dt(tt)[::-1]],
                             y=np.r_[np.percentile(band, 95, 1), np.percentile(band, 5, 1)[::-1]],
                             fill="toself", fillcolor=ACC_C, opacity=.15, line=dict(width=0), hoverinfo="skip",
                             showlegend=False))
    fig.add_trace(go.Scatter(x=_dt(tt), y=2 ** (a_ + b_ * tt) / 60, name="Fitted trend (no slowdown)",
                             line=dict(color=ACC_C, width=3)))
    for fr, col, nm in [(True, RACE_C, "Frontier model"), (False, PAL["neutral"], "Not frontier")]:
        q = d[d["frontier"] == fr]
        fig.add_trace(go.Scatter(x=pd.to_datetime(q["release_date"]), y=q["horizon_minutes"] / 60, mode="markers",
                                 name=nm, text=q["model"],
                                 error_y=dict(type="data", symmetric=False, array=(q["ci_high"] - q["horizon_minutes"]) / 60,
                                              arrayminus=(q["horizon_minutes"] - q["ci_low"]) / 60, color=col, thickness=1),
                                 marker=dict(size=9, color=col, line=dict(width=1, color=PAL["bg"])),
                                 hovertemplate="%{text}<br>%{y:.2f} h<extra></extra>"))
    fig.add_hline(y=thr, line_dash="dash", line_color=COV_C)
    fig.add_annotation(x=_dt(d["t"].min())[0], y=np.log10(thr), text=f"Dangerous-AI threshold: {THRESHOLD_LABELS.get(thr)}",
                       showarrow=False, yshift=12, xanchor="left", font=dict(color=COV_C))
    fig.add_vline(x=_dt(T_NOW)[0].timestamp() * 1000, line_dash="dot", line_color=MUTED)
    fig.add_annotation(x=_dt(T_NOW)[0], y=1, yref="paper", text="today", showarrow=False, font=dict(color=MUTED))
    ticks = {1 / 3600: "1 sec", 1 / 60: "1 min", 0.25: "15 min", 1: "1 hour", 8: "1 work-day", 40: "1 work-week",
             167: "1 work-month", 2000: "1 work-year", 10000: "5 work-years", 50000: "25 work-years"}
    fig.update_yaxes(type="log", title="50% time horizon", tickvals=list(ticks), ticktext=list(ticks.values()))
    fig_layout(fig, f"METR time horizons · {WINDOWS[win][0]}", height=560)
    fig.update_layout(legend=dict(orientation="h", y=-0.1, yanchor="top", x=0))
    st.plotly_chart(fig, width="stretch")

    a, b = st.columns(2)
    with a:
        fig = go.Figure(go.Histogram(x=ts["years_draws"], marker_color=RACE_C, nbinsx=40))
        st.plotly_chart(fig_layout(fig, "Years until the leader reaches the threshold (bootstrap draws)",
                                   xaxis_title="Years from today", yaxis_title="Draws", height=340), width="stretch")
    with b:
        rows = []
        for w in WINDOWS:
            t2 = trend_summary(w, thr, p.trend_slowdown)
            rows.append({"Data window": WINDOWS[w][0], "Doubling (months)": f'{t2["doubling_point"]:.1f} '
                         f'({t2["doubling_ci"][0]:.1f}–{t2["doubling_ci"][1]:.1f})',
                         "Years to threshold": f'{t2["years_point"]:.1f} ({t2["years_ci"][0]:.1f}–{t2["years_ci"][1]:.1f})'})
        st.markdown("##### Comparing data windows")
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    with st.expander("What this trend can and can't tell you", expanded=True):
        st.markdown("""
- **Data:** the doubling time and today's horizon are fitted to METR's measurements. METR's own paper reports a
  doubling time of about 7 months since 2019, which the long-run window reproduces.
- **Assumption:** which time horizon counts as "dangerous AI". METR measures software, ML and reasoning tasks at 50%
  reliability; nobody knows what horizon makes a system extinction-capable.
- **Assumption:** that the trend continues. *Trend slowdown* lets you lengthen the doubling time each year (compute,
  energy or data limits). Extrapolating any exponential is risky.
- **Measured under today's competitive conditions**, so the fitted speed is used as the *race* speed; the ban and
  regulation scenarios scale it down with their own sliders.
- **Simplified recomputation:** horizons use METR's weighting and regularization, but a simpler bootstrap (task
  families only), so values differ slightly from METR's published ones.
- **Data ends** at METR's last public release (February 2026). To update, rerun `scripts/build_metr_data.py` on a fresh
  clone of METR's `eval-analysis-public` repository.
""")

# ---------------------------------------------------------------------------
# Race dynamics
# ---------------------------------------------------------------------------
with T_RACE:
    a, b = st.columns(2)
    with a:
        fig = go.Figure()
        lines(fig, sims, "n_dangerous")
        st.plotly_chart(fig_layout(fig, "Average number of countries holding dangerous AI", xaxis_title="Year",
                                   yaxis_title="Countries"), width="stretch")
    with b:
        fig = go.Figure()
        lines(fig, sims, "annual_hazard", 100)
        st.plotly_chart(fig_layout(fig, "Annual catastrophe hazard", xaxis_title="Year", yaxis_title="% per year"),
                        width="stretch")
    st.info("**The 'AI to counter AI' argument** lives in *Defensive AI effectiveness*: when several countries hold "
            "dangerous AI they can counter each other, but every extra holder adds its own risk and pairwise conflict "
            "risk. The sweep below shows when proliferation-for-defense beats restraint.")
    sw = run_sweep(pj, aj, defection_model, uncertainty, "defense_effectiveness", mtime)
    fig = go.Figure()
    for sc in SCENARIOS:
        fig.add_trace(go.Scatter(x=sw["value"], y=sw[sc] * 100, name=SCENARIOS[sc], line=dict(color=SC_COLOR[sc], width=3)))
    st.plotly_chart(fig_layout(fig, "Catastrophe risk vs. defensive AI effectiveness",
                               xaxis_title="Fraction of catastrophes defensive AI prevents", yaxis_title="%"),
                    width="stretch")

# ---------------------------------------------------------------------------
# Game theory
# ---------------------------------------------------------------------------
with T_GAME:
    st.markdown("Each year a compliant state compares **gain from cheating × stake** with **detection probability × "
                "penalty + fear of catastrophe**. Cheating is the rational best response above the white line; noise "
                "(temperature) blurs the boundary. Under verified regulation the gain is scaled by the *cheating "
                "incentive vs. a ban* slider, because a legal path exists.")
    if defection_model != "game":
        st.caption("Switch the sidebar to *Game-theoretic* to drive the simulation with this rule and show its sliders.")
    d_now = float(ban["detect_curve"].mean())
    dd, gg, Z = phase_grid(p.gt_penalty, p.gt_fear, p.gt_rationality, p.gt_max_annual)
    gscale = SEQ_SCALE
    fig = go.Figure(go.Heatmap(x=dd * 100, y=gg, z=Z * 100, colorscale=gscale, zmin=0, zmax=p.gt_max_annual * 100,
                               colorbar=dict(title="P(cheat)<br>%/yr")))
    fig.add_trace(go.Scatter(x=dd * 100, y=threshold_gain(dd, p.gt_penalty, p.gt_fear), mode="lines",
                             line=dict(color=PAL["text"], width=2, dash="dash"), name="Indifference line"))
    stakes = actors["stake_weight"].astype(float).to_numpy()
    gdf = pd.DataFrame(dict(n=names, y=np.round(p.gt_gain * stakes, 2)))
    top = set(gdf.sort_values("y", ascending=False)["n"].head(6))
    gdf["n"] = np.where(gdf["n"].isin(top), gdf["n"], "")
    groups = gdf.groupby("y")["n"].apply(lambda x: " · ".join(v for v in x if v)).reset_index()
    fig.add_trace(go.Scatter(x=[d_now * 100] * len(groups), y=groups["y"], mode="markers+text", text=groups["n"],
                             textposition=["middle right" if i % 2 == 0 else "middle left" for i in range(len(groups))],
                             textfont=dict(color=PAL["text"]), marker=dict(size=11, color=BAN_C, line=dict(width=1.5, color=PAL["bg"])),
                             name="Countries (ban, avg detection)"))
    fig.update_yaxes(range=[0, 5])
    st.plotly_chart(fig_layout(fig, "Phase diagram: when does cheating pay?", height=520,
                               xaxis_title="Annual detection probability (%)", yaxis_title="Effective gain from cheating"),
                    width="stretch")
    need = (p.gt_gain * stakes.max() - p.gt_fear) / p.gt_penalty if p.gt_penalty > 0 else np.inf
    a, b = st.columns(2)
    card(a, "Detection probability needed to deter the most tempted country",
         "0% — fear alone deters" if need <= 0 else ("> 100% — can't be deterred" if need > 1 else pct(need)),
         "rational threshold; noise still causes some cheating", ACC_C)
    card(b, "Average detection probability (ban)", pct(d_now), "historical lag model × verification technology", BAN_C)
    st.write("")
    probs = defect_prob(p.gt_gain, stakes, d_now, p.gt_penalty, p.gt_fear, p.gt_rationality, p.gt_max_annual)
    st.dataframe(pd.DataFrame(dict(country=names, stake_weight=stakes, annual_cheat_prob_pct=np.round(probs * 100, 2))),
                 width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# Sensitivity
# ---------------------------------------------------------------------------
PAIRS = {"Ban vs. race": ("ban", "race"), "Regulation vs. race": ("regulated", "race"),
         "Ban vs. regulation": ("ban", "regulated")}
with T_SENS:
    st.markdown("Which assumptions actually decide the answer? Each bar shows the **risk gap** between two scenarios "
                "(percentage points; positive = the first one is safer) when one parameter moves from low to high.")
    c1, c2 = st.columns([2, 1])
    pair = c1.radio("Compare", list(PAIRS), horizontal=True, key="sens_pair")
    if c2.button("Run sensitivity analysis", type="primary", width="stretch"):
        st.session_state["run_tornado"] = True
    if st.session_state.get("run_tornado"):
        a_sc, b_sc = PAIRS[pair]
        base, tdf = run_tornado(pj, aj, defection_model, uncertainty, a_sc, b_sc, mtime)
        labels = [f'{PARAM_FIELDS[n].metadata["label"]} {prov_txt(n)}' for n in tdf["param"]]
        fig = go.Figure()
        fig.add_trace(go.Bar(y=labels, x=(tdf["at_low"] - base) * 100, base=base * 100, orientation="h",
                             name="Parameter at LOW", marker_color=REG_C, customdata=tdf["low"],
                             hovertemplate="low=%{customdata}<br>%{x:.1f} pp<extra></extra>"))
        fig.add_trace(go.Bar(y=labels, x=(tdf["at_high"] - base) * 100, base=base * 100, orientation="h",
                             name="Parameter at HIGH", marker_color=PAL["orange"], customdata=tdf["high"],
                             hovertemplate="high=%{customdata}<br>%{x:.1f} pp<extra></extra>"))
        fig.add_vline(x=base * 100, line_color=PAL["text"], line_dash="dash")
        fig.add_vline(x=0, line_color=RACE_C, line_width=1)
        st.plotly_chart(fig_layout(fig, f"{pair} · baseline gap {base * 100:+.1f} pp", barmode="overlay", height=720,
                                   xaxis_title=f"Risk gap (pp); right of red line = {SCENARIOS[a_sc]} is safer"),
                        width="stretch")
        crosses = tdf[np.sign(tdf["at_low"]) != np.sign(tdf["at_high"])]
        if len(crosses):
            st.warning("**Verdict flips** across the tested range of: " +
                       ", ".join(PARAM_FIELDS[n].metadata["label"] for n in crosses["param"]))
        else:
            st.success("No single parameter flips the verdict across its tested range.")
    st.divider()
    st.markdown("#### Sweep any parameter")
    hidden = {"metr_threshold_hours"} | ({"years_to_dangerous"} if p.capability_source == "metr" else
                                         {"trend_slowdown"})
    choice = st.selectbox("Parameter", [n for n in PARAM_FIELDS if not isinstance(defaults[n], (bool, int, str))
                                        and PARAM_FIELDS[n].metadata["group"] != "Benefits & trade-offs"
                                        and n not in hidden],
                          format_func=lambda n: f'{PARAM_FIELDS[n].metadata["label"]} {prov_txt(n)}')
    sw = run_sweep(pj, aj, defection_model, uncertainty, choice, mtime)
    fig = go.Figure()
    for sc in SCENARIOS:
        fig.add_trace(go.Scatter(x=sw["value"], y=sw[sc] * 100, name=SCENARIOS[sc], line=dict(color=SC_COLOR[sc], width=3)))
    fig.add_vline(x=getattr(p, choice), line_dash="dot", line_color=MUTED)
    st.plotly_chart(fig_layout(fig, f'Catastrophe risk vs. {PARAM_FIELDS[choice].metadata["label"]}',
                               xaxis_title=PARAM_FIELDS[choice].metadata["label"], yaxis_title="%"), width="stretch")

# ---------------------------------------------------------------------------
# Historical data
# ---------------------------------------------------------------------------
with T_HIST:
    df = fit.df
    st.markdown(f"**{len(df)} treaties, {int(df.covert_event.sum())} covert violations, "
                f"{int(df.open_event.sum())} open defections, {df.exposure_years.sum():.0f} treaty-years of exposure.** "
                f"Edit `data/treaties.csv` and the app refits automatically. Codings of verification (0-3) and "
                f"stakes (0-3) are judgement calls — check them.")
    a, b = st.columns(2)
    with a:
        colors = {"complied": BAN_C, "covert": RACE_C, "open": PAL["orange"]}
        jitter = np.random.default_rng(0).uniform(-.12, .12, (2, len(df)))
        fig = go.Figure()
        for o, c in colors.items():
            m = (df.outcome == o).to_numpy()
            fig.add_trace(go.Scatter(x=df.verification[m] + jitter[0][m], y=df.stakes[m] + jitter[1][m],
                                     mode="markers", name=o, text=df.treaty[m],
                                     marker=dict(size=12, color=c, line=dict(width=1, color=PAL["bg"])),
                                     hovertemplate="%{text}<extra></extra>"))
        st.plotly_chart(fig_layout(fig, "Treaty outcomes by verification and stakes",
                                   xaxis_title="Verification (0-3)", yaxis_title="Stakes (0-3)"), width="stretch")
    vs = np.linspace(0, 3, 31)
    with b:
        fig = go.Figure()
        for coef, boot, n, c in [(fit.cov_coef, fit.cov_boot, "Covert cheating", RACE_C),
                                 (fit.open_coef, fit.open_boot, "Open defection", PAL["orange"])]:
            band = np.array([annual_prob_from_poisson(boot, v, p.stakes_level) for v in vs]) * 100
            lo, hi = np.percentile(band, 5, 1), np.percentile(band, 95, 1)
            fig.add_trace(go.Scatter(x=np.r_[vs, vs[::-1]], y=np.r_[hi, lo[::-1]], fill="toself", fillcolor=c,
                                     opacity=.15, line=dict(width=0), showlegend=False, hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=vs, y=[annual_prob_from_poisson(coef, v, p.stakes_level)[0] * 100 for v in vs],
                                     name=n, line=dict(color=c, width=3)))
        st.plotly_chart(fig_layout(fig, f"Fitted annual hazard (stakes = {p.stakes_level:.1f}) · 90% bootstrap band",
                                   xaxis_title="Verification", yaxis_title="% per year"), width="stretch")
    a, b = st.columns(2)
    with a:
        cv = df[df.covert_event == 1]
        band = np.array([median_detection_lag(fit.det_boot, v) for v in vs])
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=np.r_[vs, vs[::-1]],
                                 y=np.r_[np.percentile(band, 95, 1), np.percentile(band, 5, 1)[::-1]],
                                 fill="toself", fillcolor=ACC_C, opacity=.15, line=dict(width=0), showlegend=False))
        fig.add_trace(go.Scatter(x=vs, y=[median_detection_lag(fit.det_coef, v)[0] for v in vs],
                                 name="Fitted median lag", line=dict(color=ACC_C, width=3)))
        fig.add_trace(go.Scatter(x=cv.verification, y=cv.detection_lag, mode="markers", text=cv.treaty,
                                 name="Observed violations", marker=dict(size=11, color=RACE_C),
                                 hovertemplate="%{text}<br>%{y} years<extra></extra>"))
        st.plotly_chart(fig_layout(fig, "Years until a violation was caught", xaxis_title="Verification",
                                   yaxis_title="Years", yaxis_type="log"), width="stretch")
    with b:
        st.markdown("##### Fitted coefficients (90% bootstrap intervals)")
        st.dataframe(coef_table(fit).round(3), width="stretch", hide_index=True)
        st.caption("Wide intervals are the honest result of ~26 data points. Turn on *Propagate data uncertainty* "
                   "so the simulation reflects them.")
    st.dataframe(df.drop(columns=["covert_event", "open_event"]), width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# Assumptions & sources
# ---------------------------------------------------------------------------
with T_ASSUME:
    st.markdown("Every number the model uses, and where it comes from.")
    tbl = params_table(p)
    counts = tbl["provenance"].value_counts()
    a, b, c = st.columns(3)
    for col, key, color in [(a, "data", BAN_C), (b, "mixed", COV_C), (c, "assumption", RACE_C)]:
        card(col, PROV_NAME[key], int(counts.get(PROV_NAME[key], 0)), "parameters", color)
    st.write("")
    st.dataframe(tbl, width="stretch", hide_index=True)
    st.download_button("Download current settings (JSON)",
                       json.dumps(dict(params=asdict(p), actors=actors.to_dict("records"),
                                       defection_model=defection_model, uncertainty=uncertainty), indent=2),
                       "scenario.json", "application/json")
    readme = (Path(__file__).resolve().parent / "README.md").read_text(encoding="utf-8")
    with st.expander("How the model works"):
        st.markdown("The full method, with every equation, is in **README.md** (section *How the model works*). "
                    "In short: treaty-compliance hazards fitted to 26 agreements, a capability timeline (manual or fitted "
                    "to METR time horizons), verification that ramps up with chip mechanisms and erodes with algorithmic "
                    "progress, per-country catastrophe risk with defensive AI and pairwise conflict, and benefits that "
                    "accrue from narrow and frontier AI until a catastrophe ends them.")
    with st.expander("Sources", expanded=True):
        st.markdown(readme.split("## Sources", 1)[-1].split("\n---", 1)[0])
