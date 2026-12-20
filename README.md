# AI Risk Lab: global ban, verified regulation, or open race?

An interactive Python model that asks a hard question as transparently as it can: **would a global ban on frontier
AI, a verified-regulation regime, or an open race give humanity the best odds, and what does each one cost in
economic, health and scientific benefits?**

The model combines four things:

1. **History.** How often 26 real arms-control and environmental treaties were cheated on, abandoned or kept, and how
   long violations stayed hidden (1919–2025).
2. **Measured AI progress.** METR's task-completion time horizons for frontier models (2019–Feb 2026).
3. **Game theory.** When cheating on an agreement is a rational choice.
4. **Explicit assumptions** for the parts no data can settle, each labelled and adjustable in the interface.

It is a Monte Carlo simulation: it plays out thousands of possible futures, year by year, and reports how often each
policy ends in catastrophe.

![Overview, light theme](docs/images/overview-light.png)

> **Read this first.** Extinction has no historical base rate, and no study measures how dangerous advanced AI is.
> The absolute percentages this model produces are driven by assumptions. What it is good for is the
> **comparison** between policies, and finding out **which assumptions the answer depends on**.

---

## Contents

- [Quick start](#quick-start)
- [What the app shows](#what-the-app-shows)
- [How the model works](#how-the-model-works)
  - [1. Treaty history](#1-treaty-history-modeldatapy)
  - [2. Verification technology](#2-verification-technology)
  - [3. Countries and capability](#3-countries-and-capability)
  - [4. Capability timeline](#4-capability-timeline-modelcapabilitypy)
  - [5. The three scenarios](#5-the-three-scenarios-modelsimulationpy)
  - [6. Cheating, detection and collapse](#6-cheating-detection-and-collapse)
  - [7. Catastrophe risk](#7-catastrophe-risk)
  - [8. Benefits and trade-offs](#8-benefits-and-trade-offs-modelbenefitspy)
  - [9. Uncertainty and sensitivity](#9-uncertainty-and-sensitivity)
- [Results at default settings](#results-at-default-settings)
- [Parameter reference](#parameter-reference)
- [Data](#data)
- [Assumptions and limitations](#assumptions-and-limitations)
- [Sources](#sources)
- [Repository layout](#repository-layout)
- [Development](#development)
- [License](#license)

---

## Quick start

Requires **Python 3.10 or newer**.

```bash
git clone https://github.com/<your-username>/ai-risk-lab.git
cd ai-risk-lab
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at <http://localhost:8501>. Everything, including the world map, works offline once the packages are
installed.

**Light or dark theme:** open the ⋮ menu (top right) → *Settings* → *Theme*. The default follows your operating system,
and all charts recolour to match.

**Deploying:** the repository is ready for [Streamlit Community Cloud](https://streamlit.io/cloud). Point it at
`app.py` on your main branch and it installs from `requirements.txt`.

---

## What the app shows

| Tab | What you get |
|---|---|
| **Overview** | Cumulative catastrophe probability for each policy over time, and a risk-vs-benefit chart |
| **Trade-offs** | Share of potential economic, health and science gains each policy realizes; discounted GDP; the "price of safety" |
| **World map** | Animated, year-by-year map of each country's progress toward dangerous AI, chance of holding it, chance of running a covert program, risk contributed, and chance a catastrophe starts there |
| **Countries** | Profile for each of 25 countries: published indicators, path to dangerous AI, risk contribution; editable table |
| **Regimes** | How long the ban and the regulation regime hold, why they collapse, how detection changes over time, and the evidence for and against verified regulation |
| **Capability trend** | METR time horizons, the fitted doubling time, the extrapolation to your dangerous-AI threshold |
| **Race dynamics** | Number of countries holding dangerous AI; the "AI to counter AI" sweep |
| **Game theory** | Phase diagram of when cheating pays |
| **Sensitivity** | Tornado chart of which assumptions change the answer, and a sweep of any parameter |
| **Treaty data** | The historical dataset and every fitted coefficient with bootstrap intervals |
| **Assumptions & sources** | Every parameter with its provenance, a JSON export of your settings, and references |

Every slider carries a provenance label:

- **Data**: fitted directly to historical records or measurements.
- **Mixed**: historically informed, but mapping it onto AI needs judgement.
- **Assumption**: no data can set it; you choose.

| Trade-offs | World map (dark theme) |
|---|---|
| ![Trade-offs](docs/images/trade-offs.png) | ![World map](docs/images/world-map-dark.png) |

| Capability trend | Sensitivity analysis |
|---|---|
| ![Capability trend](docs/images/capability-trend.png) | ![Sensitivity](docs/images/sensitivity.png) |

| Regimes & verification | Country profile |
|---|---|
| ![Regimes](docs/images/regimes.png) | ![Countries](docs/images/countries.png) |

| Game theory | Treaty data and fitted models |
|---|---|
| ![Game theory](docs/images/game-theory.png) | ![Treaty data](docs/images/treaty-data.png) |

| World map (light theme) | Overview (dark theme) |
|---|---|
| ![World map, light](docs/images/world-map.png) | ![Overview, dark](docs/images/overview-dark.png) |

---

## How the model works

```mermaid
flowchart LR
    T[Treaty dataset<br/>26 agreements, 1919-2025] --> H[Hazard models<br/>covert cheating, open exit,<br/>detection lag]
    M[METR run data<br/>2019-2026] --> C[Capability timeline<br/>doubling time, years to threshold]
    K[Country indicators<br/>Tortoise, AI Index] --> A[25 countries<br/>capability, stake]
    V[Verification research<br/>chips, smuggling, erosion] --> D[Detection over time]
    H --> S{Monte Carlo<br/>ban / regulation / race}
    C --> S
    A --> S
    D --> S
    S --> R[Catastrophe risk<br/>by year and country]
    S --> B[Benefits realized<br/>economy, health, science]
    R --> O[Comparison, map,<br/>sensitivity]
    B --> O
```

Each simulated future is stepped year by year for `horizon_years` (default 30). Notation: $t$ is the year, $i$
indexes countries, $R$ is the number of simulated futures.

### 1. Treaty history (`model/data.py`)

Each treaty $k$ in `data/treaties.csv` is coded for verification strength $v_k \in [0,3]$, strategic stakes
$s_k \in [0,3]$, and outcome: complied, **covert violation**, or **open defection** (withdrawal, suspension or open
violation).

- Verification scale: 0 = none (the Biological Weapons Convention), 1 = self-reporting or satellites,
  2 = IAEA-style safeguards, 3 = intrusive on-site inspections (INF, START).

Exposure $E_k$ is the number of treaty-years until the first event, or until expiry or 2026 if none happened.

**Hazard models.** Two Poisson regressions with an exposure offset give the yearly rate of each event type:

$$
\lambda_k = \exp(\beta_0 + \beta_1 v_k + \beta_2 s_k), \qquad y_k \sim \text{Poisson}(\lambda_k E_k)
$$

- They are fitted by maximum likelihood with a weak Gaussian prior on the slopes,
  $\beta_{1,2} \sim \mathcal N(0, 1^2)$, because there are only 26 data points.
- The annual probability of an event is $1 - e^{-\lambda}$.

**Detection lag.** For the 8 covert violations, a log-linear regression with a small ridge penalty describes how long
cheating stayed hidden, $L$ years:

$$
\log(L + 0.5) = \alpha_0 + \alpha_1 v
$$

The median lag converts to an annual detection probability:

$$
\tilde L(v) = \max(e^{\alpha_0 + \alpha_1 v} - 0.5,\; 0.5), \qquad
d_0(v) = 1 - \exp\!\left(-\frac{\ln 2}{\tilde L(v)} \cdot m_{\text{detect}}\right)
$$

Here $m_{\text{detect}}$ is the *AI detectability multiplier*. All three models are refitted on 400 bootstrap
resamples of the treaties.

**What the data says** (90% bootstrap intervals in brackets):

- Each step up in **stakes** multiplies the covert-cheating hazard by about **3.1** [1.2–7.2].
- Each step up in **verification** multiplies it by **0.78** [0.46–1.40], an effect too uncertain to be sure of.
- Open defection barely depends on either.

### 2. Verification technology

Hardware mechanisms such as location verification, usage reporting and chip licensing raise the detection hazard. The
yearly factor applied to the hazard is:

$$
f(t) = \underbrace{\big[c \cdot h(t) + (1-c)\big]}_{\text{chip tracking}} \cdot
\underbrace{e^{-\epsilon t}}_{\text{algorithmic erosion}} \cdot \underbrace{\rho}_{\text{regulation only}},
\qquad h(t) = 1 + (H-1)\min\!\left(1, \tfrac{t}{T_H}\right)
$$

where:

- $H$ is the full chip-level boost (`hem_multiplier`).
- $T_H$ is the number of years to deploy the mechanisms across the chip fleet (`hem_rampup_years`).
- $c$ is the share of frontier compute that is tracked (`chip_coverage`).
- $\epsilon$ is the yearly erosion of compute-threshold verification (`algorithmic_erosion`), because the compute needed
  for a given capability keeps falling.
- $\rho$ is the verification difficulty under regulation (`reg_detect_factor`). Proving how licensed compute is used
  is harder than proving no large run happened.

Probabilities are scaled through their hazards, $d(t) = 1 - (1 - d_0)^{f(t)}$. By default the ban uses the same
technology (`hem_for_ban`), so the two regimes are compared fairly.

### 3. Countries and capability

`data/countries.csv` lists 25 countries with their Tortoise Global AI Index 2024 score $g_i$ (0–100) and their 2024
private AI investment $I_i$ in billions of dollars (Stanford AI Index 2025). Capability, with the leader at 1, is a
blend:

$$
\kappa_i = \tfrac12 \cdot \frac{g_i}{100} + \tfrac12 \cdot
\frac{\log_{10}(I_i / 0.1)}{\log_{10}(I_{\max} / 0.1)}
$$

- Countries outside the AI Index top 15 get $I_i = 0.5$.
- Russia appears in neither source, so its $\kappa = 0.2$ is an estimate, flagged in the app.
- You can switch to either indicator alone.

The **stake weight** $w_i$ measures how much a country values an AI edge, which decides who is tempted to cheat. It
defaults to $0.5 + 0.5\kappa_i$ for every country, a deliberately neutral rule; edit it to encode rivalry.

### 4. Capability timeline (`model/capability.py`)

The years $Y$ until the *leading* country reaches dangerous AI in an open race come from one of two sources.

**Manual.** You set $Y$ directly (`years_to_dangerous`).

**Fitted to METR data.**

*Step 1: each model's time horizon.* For every model $j$, `scripts/build_metr_data.py` fits a logistic regression of
task success on $\log_2(\text{human minutes})$, weighted by METR's task-diversity weights, with L2 regularization
0.1, following METR's method:

$$
P(\text{success}) = \sigma(b_0 + b_1 \log_2 m), \qquad \text{horizon}_j = 2^{-b_0/b_1} \text{ minutes}
$$

Uncertainty comes from 200 bootstrap resamples of task families.

*Step 2: the trend.* On frontier models only (each beats every earlier one), fit

$$
\log_2 \text{horizon} = a + b \cdot \text{year}, \qquad \text{doubling time} = 12/b \text{ months}
$$

*Step 3: time to the threshold.* With threshold $\Theta$ in hours (`metr_threshold_hours`), the number of doublings
still needed from today is $D = \log_2(60\,\Theta) - (a + b\,t_{\text{now}})$. Then

$$
Y = \frac{D}{b} \quad \text{(trend continues)}, \qquad
Y = \frac{e^{D s / b} - 1}{s} \quad \text{(growth rate decays as } b/(1+s t)\text{)}
$$

where $s$ is `trend_slowdown`.

Followers lag by `follower_lag_years` $L$, scaled by capability, so country $i$'s progress per year in an open race is

$$
r_i = \frac{1}{Y + (1 - \kappa_i)\, L}
$$

Progress $P_i$ starts at 0 and dangerous AI is reached at $P_i \ge 1$.

### 5. The three scenarios (`model/simulation.py`)

| | Compliant signatories | Covert program | Holdouts / after collapse | Risk multiplier on compliant systems |
|---|---|---|---|---|
| **Global ban** | $\ell \cdot r_i$ (`legal_progress_rate`) | $c_v \cdot r_i$ (`covert_speed`) | $r_i$ | 1 |
| **Verified regulation** | $q \cdot r_i$ (`reg_progress_rate`) | $\max(c_v, q) \cdot r_i$ | $r_i$ | $\mu_{\text{reg}}$ (`reg_risk_mult`) |
| **Open race** | — | — | $r_i$ (everyone) | $\mu_{\text{race}}$ (`race_risk_mult`) |

- Under regulation, the incentive to cheat is scaled by `reg_temptation_factor`, because a legal path exists (like the
  NPT's peaceful-use bargain).
- Verification there is harder, through $\rho$ in section 2.
- While a regime holds, pairwise conflict risk is multiplied by `regime_conflict_mult`, reflecting transparency and
  confidence-building.

### 6. Cheating, detection and collapse

Each year, in each future where a regime still holds, four things can happen.

1. **A covert program starts.** There are two modes:
   - *Historical:* with probability $1 - (1 - h_{\text{cov}})^{\phi}$ a program starts, where $h_{\text{cov}}$ is the
     fitted hazard at the chosen verification and stakes, times the *AI temptation multiplier*, and $\phi$ is the
     regulation temptation factor (1 under a ban). The cheater is drawn among compliant countries with probability
     proportional to $w_i$. The hazard is per *treaty*, as in the data.
   - *Game-theoretic:* each compliant country decides on its own, with a quantal-response best reply:

$$
P(\text{cheat}_i) = p_{\max}\, \sigma\!\left(\frac{G\,\phi\, w_i - d(t)\,\Pi - F}{\tau}\right)
$$

   where $G$ is the gain from cheating, $\Pi$ the penalty if caught, $F$ the fear of catastrophe and $\tau$ the
   decision noise. Cheating is the rational best response when $G\phi w_i > d\,\Pi + F$; the phase diagram plots this
   boundary.
2. **Open defection.** The regime collapses with the fitted open-defection probability.
3. **Detection.** Each active covert program is caught with probability $d(t)$.
4. **Enforcement.** A detected program is shut down with probability `enforcement_success`, losing a fraction
   `rollback_fraction` of its progress. Otherwise the regime collapses into a race.

### 7. Catastrophe risk

Once country $i$ holds dangerous AI ($P_i \ge 1$), its annual catastrophe risk is

$$
\pi_i = \beta\, \kappa_i^{\gamma}\, \mu_i \,(1 - \delta\,\mathbb 1[n_{\text{dang}} \ge 2])
$$

where:

- $\beta$ is the base risk (`base_risk`), and $\gamma$ the capability exponent.
- $\mu_i$ is the multiplier for the setting the country is in: race, covert, licensed or compliant.
- $\delta$ is the *defensive AI effectiveness*. It applies when at least one other country also holds dangerous AI and
  can counter it, which is the "AI to counter AI" argument.

Each pair of holders adds conflict risk $\chi\,\kappa_i \kappa_j$, multiplied by the regime factor while a regime holds.
The annual probability of catastrophe in a future is

$$
p_{\text{cat}}(t) = 1 - \prod_i (1 - \pi_i) \prod_{i<j} (1 - \chi \kappa_i \kappa_j)
$$

A catastrophe ends that future. It is attributed to one country with probability proportional to that country's
contribution, $\pi_i$ plus half of its pairwise terms; this drives the map's "catastrophe starts here" metric.

### 8. Benefits and trade-offs (`model/benefits.py`)

For each domain $x \in$ {economy, health, science}, the share of potential benefit realized in year $t$ is

$$
B_x(t) = \nu_x \cdot \min\!\left(1, \tfrac{t}{T_n}\right) \cdot S(t) + (1 - \nu_x)\cdot \Phi(t)
$$

where:

- $\nu_x$ is the share of the domain's gains that come from narrow AI, below frontier thresholds. It survives every
  scenario.
- $T_n$ is the number of years for narrow AI to reach full use.
- $S(t)$ is the share of futures with no catastrophe yet.
- $\Phi(t) = \mathbb E[\mathbb 1_{\text{alive}} \sum_i \tilde\kappa_i \min(P_i, 1)]$ is the capability-weighted
  frontier level, with $\tilde\kappa_i = \kappa_i / \sum_j \kappa_j$. It is zero after a catastrophe.

Potentials:

- **Economy:** `gdp_uplift_pct` percent of world GDP per year (about $117T, IMF) at full deployment. The published range
  runs from about 1% over a decade (Acemoglu) to about 7% (Goldman Sachs); the default is 3%.
- **Health:** `health_savings_bn` per year, US-equivalent. Sahni et al. estimate $200–360bn using today's technologies.
- **Science:** an index, because no credible dollar estimate exists.

Totals are discounted at rate $r$: $\text{PV} = \sum_t B(t)\, V\, (1+r)^{-(t-1)}$.

**Price of safety.** For two policies $a$ and $b$, the cost of safety is

$$
\frac{\Delta \text{GDP}_{\text{PV}}}{\Delta p_{\text{cat}} \text{ (percentage points)}}
$$

This is the discounted GDP given up per percentage point of extinction risk avoided. Whether that is worth paying is a
value judgement, so the model reports the number and leaves the choice to you.

### 9. Uncertainty and sensitivity

- **Monte Carlo error** is shown as $\pm 1.96\sqrt{p(1-p)/R}$.
- **Data uncertainty.** With *Propagate data uncertainty* on, every simulated future draws its own bootstrap fit of the
  treaty models and of the METR trend, so the small samples widen the spread of outcomes.
- **Sensitivity analysis.** The tornado chart moves each parameter between a low and a high value, with common random
  numbers (800 futures each), and reports the change in the risk gap between two policies. It also flags any parameter
  whose range flips the verdict.

---

## Results at default settings

Catastrophe risk over 30 years, 3,000 futures, data uncertainty on:

| Policy | Manual timeline (leader: 8 years) | METR long-run fit (leader: about 4 years) | Discounted AI-driven GDP gains (manual) |
|---|---|---|---|
| Global ban | 7.5% | 11.8% | $29T |
| Verified regulation | 16.7% | 25.6% | $44T |
| Open race | 38.1% | 46.9% | $45T |

Findings that hold across most settings:

- **Regimes mostly fail through open withdrawal, not secret cheating.** History looks the same: INF, New START, the
  JCPOA and CFE ended through suspension or withdrawal.
- **Regulation keeps nearly all of the race's economic gains**, because catastrophes erase the race's gains in many
  futures.
- **The verdict is most sensitive to unknowables:** base risk per AI holder, how risk scales with capability, conflict
  risk, and how fast followers catch up. Verification parameters matter less than intuition suggests.

---

## Parameter reference

Generated from `model/params.py` with `python scripts/param_table.py`.

**Simulation**

| Name | Label | Default | Range | Provenance | Meaning and source |
|---|---|---|---|---|---|
| `horizon_years` | Horizon (years) | 30 | 10 – 60 | Assumption | How many years into the future to simulate. |
| `n_runs` | Monte Carlo runs | 3000 | 500 – 10000 | Assumption | More runs = smoother results, slower. |

**Ban & verification**

| Name | Label | Default | Range | Provenance | Meaning and source |
|---|---|---|---|---|---|
| `verification_level` | Verification strength (0-3) | 2.0 | 0 – 3 | Data-driven | Same scale as the treaty data. 0 = BWC-style (none), 1 = self-reporting / satellites, 2 = IAEA-style safeguards, 3 = INF/START-style intrusive inspections. Drives both the covert-cheating hazard and detection speed via the fitted models. |
| `stakes_level` | Strategic stakes of AI (0-3) | 3.0 | 0 – 3 | Mixed | How valuable cheating is, on the treaty scale. 3 = nuclear-weapons-level stakes. Historically, higher stakes predicted more violations. |
| `detect_multiplier` | AI detectability multiplier | 1.0 | 0.25 – 4 | Assumption | >1: AI is easier to detect than past weapons (chip chokepoints, power/heat signatures). <1: harder (algorithmic efficiency, distributed training, pre-ban chip stockpiles). |
| `temptation_multiplier` | AI temptation multiplier | 1.0 | 0.25 – 4 | Assumption | Scales the historical covert-cheating hazard. >1 if AI is seen as more decisive than past weapons. |
| `enforcement_success` | Enforcement success after detection | 0.5 | 0 – 1 | Mixed | Chance that a detected violation is shut down and the ban survives. Otherwise the ban collapses into a race. History: some violations were rolled back (Iraq 1991, Libya 2003), others ended treaties (INF). |
| `rollback_fraction` | Progress lost when a program is shut down | 0.5 | 0 – 1 | Assumption | Fraction of a cheater's capability progress destroyed by enforcement. |

**Verification technology**

| Name | Label | Default | Range | Provenance | Meaning and source |
|---|---|---|---|---|---|
| `hem_multiplier` | Chip-level verification boost | 2.0 | 1 – 5 | Mixed | How much hardware-enabled mechanisms (location verification, on-chip usage reporting, licensing keys) multiply the yearly detection hazard once fully deployed. Proposed by RAND and CNAS; CSET finds ping-based location verification feasible, but the mechanisms a treaty needs most are the least mature. |
| `hem_rampup_years` | Years to deploy chip mechanisms fleet-wide | 5.0 | 0 – 15 | Mixed | New chips carry the mechanisms; older chips don't. The boost ramps up linearly over this period. |
| `chip_coverage` | Share of frontier compute that is tracked | 0.8 | 0.3 – 1 | Mixed | Untracked compute (smuggled, pre-regime, or from domestic fabs) gets no chip-level boost. Epoch AI estimates roughly a third of China's AI compute was smuggled through 2025. |
| `algorithmic_erosion` | Yearly erosion of compute-threshold verification | 0.04 | 0 – 0.2 | Mixed | The compute needed for a given capability halves roughly every 8 months (Epoch AI), so fixed compute thresholds catch less each year unless updated. Applies to both ban and regulation. |
| `hem_for_ban` | Ban uses the same chip tracking | True | 0 – 1 | Assumption | Fair comparison: a ban could be verified with the same hardware mechanisms as regulation. |

**Verified regulation**

| Name | Label | Default | Range | Provenance | Meaning and source |
|---|---|---|---|---|---|
| `reg_progress_rate` | Licensed development speed (fraction of race) | 0.7 | 0.2 – 1 | Mixed | Frontier work continues under licences, safety evaluations and compute reporting, with compliance overhead. Evidence on regulation and innovation is mixed: one GDPR study found new app entry roughly halved (contested by other researchers). |
| `reg_risk_mult` | Risk multiplier for licensed dangerous AI | 0.6 | 0.2 – 1.5 | Assumption | Relative to normal safety culture (1.0). Below 1 if evaluations, audits and safety cases work; above 1 if licensing creates false assurance or regulatory capture. No empirical estimate exists. |
| `reg_temptation_factor` | Cheating incentive vs. a ban | 0.6 | 0.1 – 1.5 | Mixed | A legal path to frontier AI lowers the payoff from cheating (like the NPT's peaceful-use bargain), though the NPT still saw covert programs. 1 = same incentive as under a ban. |
| `reg_detect_factor` | Verification difficulty vs. a ban | 0.8 | 0.3 – 1.2 | Mixed | Proving how licensed compute is used (proof of training, authentic evaluations) is harder than proving no large training run happened at all. <1 = regulation is harder to verify. |
| `regime_conflict_mult` | Conflict-risk multiplier while a regime holds | 0.7 | 0.3 – 1 | Assumption | Transparency and inspections reduce miscalculation, like Cold War confidence-building measures. Applies to both the ban and regulation while they last. |

**Capabilities**

| Name | Label | Default | Range | Provenance | Meaning and source |
|---|---|---|---|---|---|
| `capability_source` | Capability timeline | manual | — | Data-driven | Manual: you set the years to dangerous AI. METR: fitted to METR's measured 50% task-completion time horizons of frontier models, extrapolated to the threshold you pick. |
| `metr_window` | METR data window | longrun | — | Data-driven | Which models the trend is fitted to. The long-run fit gives ~6-7 month doubling; recent models alone give ~4 months. |
| `metr_threshold_hours` | Dangerous-AI threshold (time horizon) | 2000.0 | 40 – 50000 | Assumption | How long a task (in human working hours) an AI must complete autonomously, at 50% reliability, to count as extinction-capable. No data can set this. |
| `trend_slowdown` | Trend slowdown per year | 0.0 | 0 – 0.5 | Assumption | 0 = the measured trend simply continues. 0.2 = the doubling time gets 20% longer each year (e.g. compute, energy or data limits). |
| `years_to_dangerous` | Years to dangerous AI (leader, open race) | 8.0 | 2 – 30 | Assumption | How long the most capable country needs to reach extinction-capable AI if racing openly. Used when the capability timeline is set to Manual. |
| `follower_lag_years` | Extra years for the weakest follower | 15.0 | 0 – 40 | Assumption | Followers lag the leader by (1 − capability) × this many years. Low = fast diffusion (everyone gets dangerous AI soon after the leader), high = the leaders stay far ahead. |
| `legal_progress_rate` | Progress under a ban (fraction of race speed) | 0.15 | 0 – 1 | Assumption | Even compliant actors creep forward (algorithmic efficiency, small allowed models). |
| `covert_speed` | Covert program speed (fraction of race speed) | 0.5 | 0.05 – 1 | Mixed | Hidden programs are slower: limited compute, secrecy overhead. |

**Catastrophe risk**

| Name | Label | Default | Range | Provenance | Meaning and source |
|---|---|---|---|---|---|
| `base_risk` | Annual catastrophe risk per dangerous-AI holder | 0.002 | 0 – 0.05 | Assumption | The core unknowable number: chance per year that one actor holding dangerous AI (normal safety culture) triggers an extinction-level catastrophe (misalignment or misuse). |
| `risk_capability_exponent` | Risk scales with capability (exponent) | 1.0 | 0 – 2 | Assumption | Country risk = base risk × capability^k. 0 = every country with dangerous AI is equally risky; 1 = risk proportional to capability (bigger programs, more deployment); 2 = leaders dominate risk. |
| `race_risk_mult` | Risk multiplier when racing | 2.0 | 1 – 5 | Assumption | Racing cuts safety corners. |
| `covert_risk_mult` | Risk multiplier for covert programs | 1.5 | 0.5 – 5 | Assumption | Secret programs have no outside oversight, but are also smaller and more cautious. |
| `defense_effectiveness` | Defensive AI effectiveness | 0.3 | 0 – 1 | Assumption | 'AI to counter AI': fraction of catastrophes prevented when at least one OTHER actor also has dangerous AI. 0 = offense dominates, 1 = defense always wins. |
| `conflict_risk_per_pair` | AI conflict risk per rival pair / year | 0.0005 | 0 – 0.01 | Mixed | Extra annual risk of catastrophic conflict between two countries holding dangerous AI, scaled by the product of their capabilities (analogous to nuclear near-miss rates). |

**Benefits & trade-offs**

| Name | Label | Default | Range | Provenance | Meaning and source |
|---|---|---|---|---|---|
| `gdp_uplift_pct` | World GDP uplift at full deployment (%/yr) | 3.0 | 0.5 – 15 | Mixed | Published range: Acemoglu (2025) about 1% over 10 years; Goldman Sachs about 7% after a decade of adoption. Applied to world GDP of about $117 trillion (IMF 2025). |
| `health_savings_bn` | Health savings at full deployment ($bn/yr, US-equivalent) | 280.0 | 50 – 800 | Data-driven | Sahni, Stein, Zemmel & Cutler (NBER): 5-10% of US healthcare spending, about $200-360bn a year, using today's technologies. |
| `narrow_share_econ` | Share of economic gains from narrow AI | 0.3 | 0 – 1 | Assumption | Narrow AI (below frontier thresholds) survives a ban. The rest needs frontier general-purpose models. |
| `narrow_share_health` | Share of health gains from narrow AI | 0.6 | 0 – 1 | Mixed | Most published health-savings estimates rely on existing, mostly narrow tools. |
| `narrow_share_science` | Share of science gains from narrow AI | 0.5 | 0 – 1 | Mixed | AlphaFold-style domain models are narrow; AI 'research assistants' need frontier models. |
| `narrow_maturity_years` | Years for narrow AI to reach full use | 8.0 | 1 – 20 | Assumption | Adoption ramp for narrow AI, identical in every scenario. |
| `discount_rate` | Discount rate | 0.03 | 0 – 0.1 | Assumption | How much less a benefit counts per year it is delayed. |

**Game theory**

| Name | Label | Default | Range | Provenance | Meaning and source |
|---|---|---|---|---|---|
| `gt_gain` | Gain from cheating (per stake weight) | 1.0 | 0 – 5 | Assumption | Annual strategic payoff from a covert program, multiplied by each actor's stake weight. |
| `gt_penalty` | Penalty if caught | 5.0 | 0 – 10 | Assumption | Sanctions, reputation, and loss of the cooperative regime. |
| `gt_fear` | Fear of catastrophe (deterrent) | 1.0 | 0 – 5 | Assumption | How much decision-makers internalize the extinction risk of their own program. |
| `gt_rationality` | Decision noise (temperature) | 0.5 | 0.05 – 3 | Assumption | Low = strictly rational best response, high = noisy/erratic decisions (quantal response). |
| `gt_max_annual` | Max annual defection propensity | 0.1 | 0.01 – 1 | Assumption | Upper bound on each actor's yearly chance of starting a covert program when cheating clearly pays. |

---

## Data

| File | Contents | Provenance |
|---|---|---|
| `data/treaties.csv` | 26 arms-control and environmental agreements signed 1919–2015, outcomes through 2025. Verification and stakes codes (0–3), outcome, start of violation, year detected, end year, notes | Compiled from public treaty histories. **Codings are judgement calls; please review them.** |
| `data/countries.csv` | 25 countries: Tortoise Global AI Index 2024 score and rank, 2024 private AI investment, notes | Tortoise Media; Stanford HAI AI Index 2025; Epoch AI |
| `data/metr_horizons.csv`, `data/metr_horizon_boot.csv` | 50% time horizons for 20 models on METR's 1.1 task suite (Mar 2023 – Feb 2026), with bootstrap replicates | Recomputed from METR's public run data |
| `data/metr_horizons_v10.csv`, `data/metr_horizon_boot_v10.csv` | The same for 33 models on METR's 1.0 suite (2019 – Nov 2025) | Recomputed from METR's public run data |
| `static/world_50m.json`, `static/world_110m.json` | World map boundaries, served locally so the map works offline | Plotly.js (Natural Earth) |

**Updating the METR data.** When METR publishes new models:

```bash
git clone --depth 1 https://github.com/METR/eval-analysis-public.git
pip install -r requirements-dev.txt
python scripts/build_metr_data.py eval-analysis-public        # suite 1.1
python scripts/build_metr_data.py eval-analysis-public 1-0    # suite 1.0
```

Editing either CSV in `data/` makes the app refit automatically on the next run.

---

## Assumptions and limitations

**Assumptions no data can settle.** These are labelled *Assumption* in the app:

- The annual catastrophe risk of a country holding dangerous AI, and how that risk scales with capability.
- How much racing, secrecy or licensing changes that risk. No study measures whether licensing makes AI safer, so the
  licensed-risk multiplier can be set above 1 (false assurance, regulatory capture).
- Whether defensive AI can counter offensive AI.
- Which METR time horizon counts as "dangerous AI", and whether the trend continues.
- Each country's temptation to cheat.

**Known simplifications.**

- **Alignment is not modelled separately.** It sits inside the base risk, together with misuse and accidents, so the
  model cannot show a ban "buying time for alignment research".
- **The historical hazard is per treaty, not per country**, so it does not grow with the number of signatories. The
  game-theoretic mode lets every country decide on its own.
- **Country capability is fixed at 2024 levels**; rankings do not shift over time.
- **METR's tasks are software, ML and reasoning work at 50% reliability**, and the fitted speed is treated as race speed.
- **The METR recomputation uses a simpler bootstrap** (task families only) than METR's hierarchical one, so horizons
  differ slightly from their published figures.
- **Benefits leave out** who gains, job displacement, non-catastrophic harms, defensive uses of AI and anything beyond
  the horizon.
- **The treaty sample is small** (26 agreements, 8 covert violations), and how well arms control transfers to AI is
  itself an assumption.

---

## Sources

**Treaty compliance and game theory**
- Alva Myrdal Centre, Uppsala University. [*How should we "inspect" artificial intelligence?*](https://www.uu.se/en/centre/alva-myrdal/collaboration-and-outreach/blog---amc-insights/archive/2026-06-16-how-should-we-inspect-artificial-intelligence) (2026) and [*What 80 years of arms control teaches us about military AI*](https://www.uu.se/en/centre/alva-myrdal/collaboration-and-outreach/blog---amc-insights/archive/2026-09-02-what-80-years-of-arms-control-teaches-us-about-military-ai) (2026).
- RAND. [*Can AGI Rivals Hold Back?*](https://www.rand.org/pubs/research_reports/RRA5163-1.html) (2026).
- RAND. [*A Prisoner's Dilemma in the Race to Artificial General Intelligence*](https://www.rand.org/content/dam/rand/pubs/research_reports/RRA4200/RRA4245-1/RAND_RRA4245-1.pdf).
- [Evolutionary game theory of AI development races with commitments and sanctions](https://arxiv.org/abs/2104.03741) (arXiv 2104.03741).

**Verification and compute governance**
- [*Verification for International AI Governance*](https://aigi.ox.ac.uk/wp-content/uploads/2025/07/Verification-for-International-AI-Governance.pdf), Oxford Martin AI Governance Initiative (2025).
- [Hardware-Level Governance of AI Compute](https://arxiv.org/html/2604.04712v1) (arXiv 2604.04712, 2026).
- RAND. *Hardware-Enabled Governance Mechanisms* (2024), as summarized by [ITIF](https://itif.org/publications/2024/03/21/us-policymakers-should-reject-kill-switches-for-ai).
- CSET. [*Tracking AI Chips*](https://cset.georgetown.edu/publication/tracking-ai-chips/) and [*Tracking AI chips: what does it cost?*](https://cset.georgetown.edu/article/tracking-ai-chips-what-does-it-cost/).
- Epoch AI. [*Estimating compute smuggling to China*](https://epoch.ai/publications/chip-smuggling) (2026).
- Ho et al. [*Algorithmic progress in language models*](https://epoch.ai/publications/algorithmic-progress-in-language-models), Epoch AI (2024).
- European Commission. [General-purpose AI obligations under the AI Act](https://digital-strategy.ec.europa.eu/en/factpages/general-purpose-ai-obligations-under-ai-act) (10^25 FLOP threshold).

**AI capability measurement**
- Kwa et al. (METR). [*Measuring AI Ability to Complete Long Tasks*](https://arxiv.org/abs/2503.14499) (2025); [METR time horizons](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/); run data at [github.com/METR/eval-analysis-public](https://github.com/METR/eval-analysis-public).
- Howe et al. (FAR.AI). [*Scaling Trends in Language Model Robustness*](https://arxiv.org/abs/2407.18213).

**Countries**
- Stanford HAI. [*AI Index Report 2025*](https://hai.stanford.edu/ai-index/2025-ai-index-report).
- Tortoise Media. *Global AI Index 2024*, rankings via [Lovemoney](https://www.lovemoney.com/gallerylist/387823/the-worlds-ai-superpowers-ranked).
- [Statista: private AI investment by country, 2024](https://www.statista.com/statistics/1472716/global-private-investment-in-ai-by-region).
- Epoch AI. [GPU cluster performance share by country](https://epoch.ai/data-insights/ai-supercomputers-performance-share-by-country).

**Benefits and costs**
- Goldman Sachs Research. [*Generative AI could raise global GDP by 7%*](https://www.goldmansachs.com/insights/pages/generative-ai-could-raise-global-gdp-by-7-percent.html) (2023).
- Acemoglu, D. "The Simple Macroeconomics of AI", *Economic Policy* (2025); NBER Working Paper 32487.
- Sahni, Stein, Zemmel & Cutler. "The Potential Impact of Artificial Intelligence on Healthcare Spending", NBER Working Paper 30857.
- Janßen, Kesler, Kummer & Waldfogel. "GDPR and the Lost Generation of Innovative Apps", NBER Working Paper 30028; critique by Kollnig & Binns (arXiv 2206.09734).
- Google DeepMind / EMBL-EBI. [AlphaFold Protein Structure Database](https://alphafold.ebi.ac.uk/).
- IMF. *World Economic Outlook*, October 2025 (world GDP).

**Expert judgement on risk** (context for the risk presets)
- Grace et al. [*Thousands of AI Authors on the Future of AI*](https://arxiv.org/abs/2401.02843), *JAIR* (2025).
- Forecasting Research Institute. *Existential Risk Persuasion Tournament*.
- Emerging Technology Observatory. [*The state of global AI safety research*](https://eto.tech/blog/state-of-global-ai-safety-research/).

---

## Repository layout

```
app.py                         Streamlit interface (all tabs)
model/
  params.py                    Every parameter: default, range, provenance, help text; presets; country loader
  data.py                      Treaty loading; Poisson and detection-lag fits; bootstrap
  capability.py                METR trend fit; years to dangerous AI
  game_theory.py               Quantal-response cheating rule; phase diagram
  simulation.py                Monte Carlo engine (ban / regulated / race); tornado; sweeps
  benefits.py                  Economy, health and science trade-offs
data/                          Treaty, country and METR datasets (CSV)
scripts/
  build_metr_data.py           Rebuild METR horizons from METR's public repo
  param_table.py               Regenerate the parameter table in this README
static/                        Bundled world map (offline)
tests/                         pytest suite (model checks and app smoke tests)
docs/images/                   Screenshots used in this README
.streamlit/config.toml         Light and dark themes
.github/workflows/tests.yml    CI: runs the tests on Python 3.10 and 3.12
```

---

## Development

```bash
pip install -r requirements-dev.txt
pytest -q
```

The tests check that the fits are finite, that every scenario returns valid probabilities, that zero risk gives zero
catastrophes, that every preset is valid, that the METR long-run fit reproduces METR's published doubling time, and
that the app starts without errors under several settings.

**To add a parameter**, declare it in `model/params.py` with its range, provenance and help text. It appears in the
sidebar, the assumptions table and the JSON export automatically. Then use it in `model/simulation.py` and add it to
`TORNADO_SPECS` if it belongs in the sensitivity analysis.

---

Model and UI was built using assistance from Claude Opus 5.5

## License

Code: MIT (see `LICENSE`). The data in `data/` is compiled or derived from the third-party sources listed above and
remains subject to their owners' terms. In particular, the METR-derived files come from METR's public repository;
credit METR when you reuse them.
