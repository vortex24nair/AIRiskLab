"""Long-form explanations of every preset and every setting, shown in the app's Guide tab.

Each setting has four parts:
  what     - what the setting represents, in plain words
  how      - exactly how the simulation uses it
  range    - what low and high values mean in practice
  evidence - where the default comes from, and how much to trust it
"""

PRESET_DETAILS = {
    "Balanced baseline": dict(
        summary="The default world: every setting at its middle-of-the-road value.",
        detail="""Nothing is pushed toward optimism or pessimism. Verification is IAEA-strength (2 on the 0–3 treaty
scale), AI is treated as having nuclear-level strategic stakes, chip-level verification doubles the detection hazard once
deployed, regulation slows frontier work to 70% of race speed, and the leading country reaches dangerous AI in 8 years if
racing. Use it as the reference point: change one thing at a time from here and watch what moves.""",
        look_for="How far apart the three policies are, and which settings the Sensitivity tab says matter most.",
    ),
    "Weak ban (BWC-style, no verification)": dict(
        summary="A ban with no inspections, modelled on the Biological Weapons Convention.",
        detail="""The Biological Weapons Convention of 1972 had no verification mechanism, and the Soviet Union ran a vast
secret bioweapons program under it for about 15 years before a defector exposed it. This preset sets verification to 0
(none) and lowers the chance that a caught violation is actually shut down to 30%. It asks: what if the world agrees to
ban frontier AI but cannot or will not inspect anyone?""",
        look_for="Whether a ban without teeth still beats a race, and how often secret programs run undetected (Regimes tab).",
    ),
    "Strong ban (chip tracking + inspections)": dict(
        summary="A ban with the strongest verification history has seen, plus extra AI-specific detection.",
        detail="""Verification is set to 3, the level of the INF and START treaties (intrusive on-site inspections and data
exchange). AI detectability is doubled on top, reflecting chokepoints that weapons never had: a few chip factories, huge
electricity and cooling needs visible from satellites. Enforcement succeeds 70% of the time, and allowed research under
the ban is held to 8% of race speed. It asks: what is the best realistic case for a ban?""",
        look_for="Whether better detection actually lowers risk. Detection also triggers collapses when enforcement fails.",
    ),
    "Algorithmic efficiency undermines ban": dict(
        summary="Better algorithms make banned AI easier to build and harder to spot.",
        detail="""The compute needed to reach a given AI capability has halved roughly every 8 months (Epoch AI). If that
continues, a compute-based ban gets steadily easier to evade: smaller, harder-to-detect training runs reach the same
capability, and even legal small-scale research creeps toward the frontier. This preset halves AI detectability, lets
compliant countries progress at 35% of race speed under the ban, and lets covert programs run at 80% of race speed.""",
        look_for="Whether the ban still buys meaningful time when the thing it bans keeps getting cheaper.",
    ),
    "Defense-dominant race (AI counters AI)": dict(
        summary="The optimistic case for racing: defensive AI stops most catastrophes.",
        detail="""This is the strongest version of the argument that the answer to dangerous AI is more AI: if several
countries hold advanced systems, they can detect and counter each other's misuse or failures. Defensive AI prevents 80%
of catastrophes whenever more than one country has dangerous AI, conflict risk between AI powers is very low, and racing
only raises risk by half (not double). It asks: under what conditions is racing the safer path?""",
        look_for="Whether the race can beat the ban at all, and what the Race dynamics sweep shows about defensive AI.",
    ),
    "Offense-dominant race": dict(
        summary="The pessimistic case for racing: attackers beat defenders.",
        detail="""The mirror image of the previous preset. Defensive AI prevents nothing, racing triples the risk of each
system (safety corners cut under competition), and each pair of AI powers carries four times the default conflict risk.
It reflects the worry, seen in cybersecurity and in FAR.AI's finding that attackers outpace defenders when both double
their compute, that offense is easier than defense.""",
        look_for="How much worse the race gets, and whether regulation or the ban changes much.",
    ),
    "Verified regulation works (optimistic)": dict(
        summary="The best realistic case for licensing frontier AI with chip tracking.",
        detail="""Chip-level mechanisms triple the detection hazard and roll out within 3 years, 95% of frontier compute is
tracked (smuggling is mostly stopped), fixed compute thresholds erode slowly (2% a year, because regulators update them),
licensed AI is 60% less risky than normal (evaluations and audits work), and the legal path cuts the incentive to cheat to
40% of a ban's. It asks: if compute governance delivers what its advocates hope, how does regulation compare?""",
        look_for="The gap between regulation and the ban, and the 'price of safety' on the Trade-offs tab.",
    ),
    "Regulation skeptic (smuggling, erosion, capture)": dict(
        summary="The worst realistic case for licensing: the hardware doesn't deliver and regulators are captured.",
        detail="""Chip mechanisms add only 30% to detection and take 10 years to roll out; only 60% of frontier compute is
tracked (Epoch AI estimates roughly a third of China's AI compute was smuggled through 2025); thresholds erode 10% a year;
verifying licensed use is much harder than verifying a ban (0.6); and licensed AI is slightly *riskier* than normal
(1.1), because licences create false confidence or the regulator is captured by the companies it oversees.""",
        look_for="Whether regulation still beats the race, and whether it falls behind the ban.",
    ),
    "Data-driven timeline (METR long-run trend)": dict(
        summary="Replaces the manual 'years to dangerous AI' with METR's measured progress since 2019.",
        detail="""Instead of guessing when dangerous AI arrives, the timeline is fitted to METR's measurements of how long a
task (in human working time) frontier AI agents can complete on their own. Since 2019 that has doubled about every 6–7
months. The trend is extended until it reaches the dangerous-AI threshold (default: one work-year of autonomous work at
50% reliability). The threshold itself remains an assumption; see the Capability trend tab.""",
        look_for="How much shorter the timeline is than the 8-year manual default, and how every policy's risk rises.",
    ),
    "Fast timeline (METR recent trend)": dict(
        summary="Same as the data-driven timeline, but fitted only to 2025–2026 models, which improved faster.",
        detail="""METR's data shows progress speeding up: models from 2025 onward double their time horizon roughly every
4 months. Fitting only those models gives the shortest timeline in the app. It tests what happens if the recent
acceleration is the new normal rather than a temporary burst.""",
        look_for="Whether any policy can act in time when dangerous AI may be only 1–2 years away.",
    ),
    "AI benefits are large (Goldman-style)": dict(
        summary="AI raises world GDP by 7% at full deployment, mostly through frontier models.",
        detail="""Goldman Sachs Research estimated that generative AI could raise global GDP by about 7% over ten years of
adoption. This preset uses that figure and assumes 80% of the economic gains need frontier models (only 20% come from
narrow AI that would survive a ban). It makes the ban's economic cost as large as the published optimistic estimates
allow.""",
        look_for="The 'price of safety' on the Trade-offs tab: how much GDP each percentage point of avoided risk costs.",
    ),
    "AI benefits are modest (Acemoglu-style)": dict(
        summary="AI raises world GDP by only about 1%, following MIT economist Daron Acemoglu.",
        detail="""Acemoglu's analysis finds that AI is likely to raise total factor productivity by no more than about 0.7%
over ten years, roughly a 1% GDP boost, because only a modest share of tasks will be profitably automated soon. With
benefits this small, the economic cost of a ban or of regulation shrinks a lot.""",
        look_for="How cheap safety becomes when AI's benefits are modest.",
    ),
    "Low-risk world (AI less dangerous)": dict(
        summary="Advanced AI is far less dangerous and arrives later.",
        detail="""Base risk per dangerous-AI holder drops to a quarter of the default, conflict risk between AI powers to a
fifth, and the leader needs 15 years instead of 8. This is closer to the view of superforecasters, who in the Forecasting
Research Institute's tournament gave much lower odds of AI catastrophe than domain experts did.""",
        look_for="Whether the policies still differ meaningfully once risk is low, and whether benefits start to dominate.",
    ),
}


PARAM_DETAILS = {
    # ---------------------------------------------------------------- Simulation
    "horizon_years": dict(
        what="How many years into the future each simulated world is played out.",
        how="Every future is stepped one year at a time for this many years. Risk and benefits are added up over the whole period.",
        range="Short horizons (10–15 years) show near-term risk and favour faster policies, since slow-arriving dangers fall outside the window. Long horizons (40–60) let slow catastrophes and slow regime collapses show up.",
        evidence="A modelling choice. 30 years is long enough for most capability timelines in the model to play out, short enough that extrapolating today's data is not absurd.",
    ),
    "n_runs": dict(
        what="How many possible futures are simulated for each policy.",
        how="Results are averages over this many independent futures. The ± figures on the headline cards shrink with the square root of this number.",
        range="500 runs gives a rough answer in under a second (±2 percentage points). 10,000 gives smooth charts (±0.5 points) but is slower.",
        evidence="Pure computation, not an assumption about the world.",
    ),
    # ---------------------------------------------------------------- Ban & verification
    "verification_level": dict(
        what="How strong the inspection regime is, on the same 0–3 scale used to code the 26 historical treaties.",
        how="Plugged into the three models fitted to treaty history: the yearly chance of a covert violation, the yearly chance of open withdrawal, and the typical number of years before a violation is caught. Applies to both the ban and regulation.",
        range="0 = none (Biological Weapons Convention). 1 = self-reporting or satellites (Partial Test Ban Treaty). 2 = international safeguards with inspectors (NPT/IAEA). 3 = intrusive on-site inspections and data exchange (INF, START, Chemical Weapons Convention).",
        evidence="Data-driven. In the treaty data, stronger verification is linked to somewhat less cheating (each step multiplies the cheating hazard by about 0.78) and faster detection, but the effect is uncertain because only 8 treaties saw covert violations.",
    ),
    "stakes_level": dict(
        what="How much a country stands to gain by cheating, on the treaty 0–3 scale.",
        how="Plugged into the fitted cheating and withdrawal models alongside verification.",
        range="0 = little strategic value (environmental modification). 1 = modest (whaling, the Ozone treaty). 2 = significant military value (chemical weapons, conventional forces). 3 = decisive, nuclear-weapons-level stakes.",
        evidence="Mixed. The effect is measured: each step up multiplied the historical cheating hazard by about 3.1, the strongest pattern in the data. Whether AI belongs at 3 is a judgement; the default assumes governments see frontier AI as decisive.",
    ),
    "detect_multiplier": dict(
        what="Whether AI programs are easier or harder to detect than the weapons programs in the treaty data.",
        how="Multiplies the yearly detection hazard from the historical detection-lag model, in both regimes.",
        range="Above 1: AI is easier to spot (few chip factories, huge power and cooling footprints visible by satellite, thousands of specialist staff). Below 1: harder (algorithmic efficiency, training spread across many small sites, pre-ban chip stockpiles).",
        evidence="Assumption. Arguments exist both ways and no study measures it. Kept at 1 (same as historical weapons) by default.",
    ),
    "temptation_multiplier": dict(
        what="Whether countries are more or less tempted to cheat on an AI treaty than on past treaties with the same stakes.",
        how="Multiplies the fitted yearly covert-cheating rate. Only used when cheating is set to the historical model; the game-theoretic model has its own sliders.",
        range="Above 1: AI is seen as more decisive or more urgent than past weapons, so cheating is more likely. Below 1: less.",
        evidence="Assumption. Default 1 means 'treat AI like a historical treaty with the chosen stakes'.",
    ),
    "enforcement_success": dict(
        what="When a violation is caught, the chance the world actually shuts it down instead of the regime falling apart.",
        how="Each detected covert program is either shut down (the regime survives) or triggers a collapse into an open race.",
        range="Low: catching cheaters tends to end treaties (the INF Treaty ended after Russian violations were exposed). High: violators are forced to stop (Iraq after 1991, Libya in 2003).",
        evidence="Mixed. History has both outcomes; 50% reflects that split. A finding worth noticing: with low enforcement, better detection can raise risk, because each detection risks collapse.",
    ),
    "rollback_fraction": dict(
        what="How much of a cheater's progress is destroyed when its program is shut down.",
        how="A shut-down program loses this fraction of its progress toward dangerous AI. Knowledge and staff often survive, so the rest is kept.",
        range="0: shutting a program down costs it nothing (it restarts where it left off). 1: it starts again from zero.",
        evidence="Assumption. Default 50%. Iraq's program was largely dismantled after 1991; others resumed quickly.",
    ),
    # ---------------------------------------------------------------- Verification technology
    "hem_multiplier": dict(
        what="How much 'hardware-enabled mechanisms' on AI chips improve detection once fully rolled out.",
        how="Multiplies the detection hazard for the tracked share of compute, ramping up over the deployment period.",
        range="1: chip mechanisms add nothing. 2: they double the yearly detection hazard. 5: near-certain detection on tracked chips.",
        evidence="Mixed. RAND and CNAS have proposed chips that need renewable licences or report their use, and CSET found location verification feasible. But a 2026 review finds the mechanisms a treaty needs most (compute metering, proof of training) are the least mature. No field data on effectiveness exists yet.",
    ),
    "hem_rampup_years": dict(
        what="How long it takes before most frontier compute carries the chip mechanisms.",
        how="The chip boost rises in a straight line from nothing to full over this many years. Older chips without mechanisms age out gradually.",
        range="0: instantly in place. 5: typical hardware replacement cycle. 15: slow, contested rollout.",
        evidence="Mixed. AI accelerators are typically replaced every few years, which sets a natural pace; the mechanisms themselves still need to be designed and agreed.",
    ),
    "chip_coverage": dict(
        what="The share of the world's frontier AI compute that the tracking system actually covers.",
        how="Only this share gets the chip-level detection boost. The rest (smuggled chips, chips made before the regime, chips from domestic factories outside the system) is detected only at historical rates.",
        range="1.0: everything is tracked. 0.8: a fifth slips through. 0.5: half of compute is invisible to the system.",
        evidence="Mixed. Epoch AI estimates that 290,000–1.6 million top-end AI chips were smuggled into China through 2025, roughly a third of its AI compute, despite export controls. The default 80% assumes a treaty does somewhat better than export controls alone.",
    ),
    "algorithmic_erosion": dict(
        what="How fast verification based on compute thresholds loses its grip as algorithms improve.",
        how="Detection is multiplied by e^(−erosion × year), in both regimes. After 10 years at 4%, detection is about two-thirds as effective.",
        range="0: thresholds are updated perfectly, no erosion. 0.04: slow erosion (default). 0.2: rules are quickly obsolete.",
        evidence="Mixed. The compute needed for a given language-model performance has halved roughly every 8 months (Epoch AI). How much that weakens verification depends on whether regulators keep lowering thresholds, which is a judgement.",
    ),
    "hem_for_ban": dict(
        what="Whether the ban gets the same chip-tracking technology as the regulation regime.",
        how="On: both regimes use the chip boost, coverage and rollout settings above. Off: the ban relies on historical-style detection only.",
        range="On is the fair comparison: both policies would have the same tools. Turn it off to see how much the ban depends on new hardware.",
        evidence="A modelling choice, on by default for fairness.",
    ),
    # ---------------------------------------------------------------- Verified regulation
    "reg_progress_rate": dict(
        what="How fast licensed frontier AI development proceeds under regulation, compared with an open race.",
        how="Signatory countries progress at this fraction of race speed while the regime holds. Holdouts and post-collapse worlds race at full speed.",
        range="1.0: regulation costs no speed at all. 0.7: compliance (licences, safety evaluations, reporting) slows work by 30%. 0.3: heavy-handed regulation.",
        evidence="Mixed. Evidence on regulation and innovation is contested. One study found new app launches roughly halved after the EU's GDPR privacy law; other researchers dispute the method. 70% sits between 'no effect' and that drop.",
    ),
    "reg_risk_mult": dict(
        what="How risky a licensed, evaluated, audited dangerous-AI system is compared with one built with normal safety culture.",
        how="Multiplies the catastrophe risk of every country holding dangerous AI while it operates legally under regulation.",
        range="Below 1: evaluations, audits and safety cases make AI safer. 1: licensing changes nothing. Above 1: licences create false confidence, or the regulator is captured by the companies it oversees.",
        evidence="Assumption. No study measures this; it is one of the most important unknowns in the regulation scenario.",
    ),
    "reg_temptation_factor": dict(
        what="How tempted countries are to cheat under regulation, compared with under a ban.",
        how="Scales the cheating hazard (historical mode) or the gain from cheating (game-theoretic mode) under regulation.",
        range="Below 1: a legal path to frontier AI makes cheating less worthwhile. 1: same temptation as a ban. Above 1: regulation feels unfair and invites cheating.",
        evidence="Mixed. The Nuclear Non-Proliferation Treaty offered a similar bargain (peaceful nuclear energy in exchange for no weapons) and is widely credited with limiting proliferation, yet Iraq, North Korea, Iran, Libya and Syria still ran covert programs.",
    ),
    "reg_detect_factor": dict(
        what="How much harder it is to verify regulation than a ban.",
        how="Multiplies the detection hazard under regulation only.",
        range="Below 1: regulation is harder to verify. Proving how licensed compute is being used (proof of training, honest evaluation results) is harder than proving that no large training run happened at all. Above 1: easier.",
        evidence="Mixed. Verification research treats 'no large run happened' as an easier claim to check than 'this run followed the rules'. The size of the gap is a judgement.",
    ),
    "regime_conflict_mult": dict(
        what="How much a working treaty regime reduces the risk of catastrophic conflict between AI powers.",
        how="Multiplies the pairwise conflict risk while either the ban or the regulation regime is in force.",
        range="1: treaties don't reduce conflict risk. 0.7: inspections and transparency cut it by 30%. 0.3: a large reduction.",
        evidence="Assumption, informed by Cold War arms control, where inspections and hotlines are credited with reducing the risk of miscalculation.",
    ),
    # ---------------------------------------------------------------- Capabilities
    "capability_source": dict(
        what="Where the timeline for dangerous AI comes from.",
        how="Manual: you set the leader's years to dangerous AI directly. Fitted to METR data: the timeline is extrapolated from METR's measured AI time horizons, with data uncertainty carried into every simulated future.",
        range="Manual is useful for 'what if' questions. The METR option anchors the timeline in measurements, at the cost of assuming the trend continues.",
        evidence="The METR option is data-driven; see the Capability trend tab.",
    ),
    "metr_window": dict(
        what="Which AI models the capability trend is fitted to.",
        how="Selects the dataset and starting year for the trend fit.",
        range="Long run (2019–2025): about 6–7 month doubling, the slowest trend. Current suite (2023–2026): about 4 months. Recent models only (2025–2026): about 3.7 months, the fastest.",
        evidence="Data-driven. The long-run window reproduces METR's published ~7-month doubling time. The faster recent windows reflect the acceleration METR noted in 2024 onward.",
    ),
    "metr_threshold_hours": dict(
        what="How capable an AI must be to count as 'dangerous' (extinction-capable), measured as the length of task it can complete on its own.",
        how="The trend is extended until frontier AI completes tasks this long (in human working hours) at 50% reliability. That year is when the leader reaches dangerous AI.",
        range="1 work-week (40 h): a low bar, reached soon. 1 work-year (2,000 h, default): AI that can run a year-long project unaided. 25 work-years: a very high bar.",
        evidence="Assumption. METR measures software, machine-learning and reasoning tasks; nobody knows which horizon makes a system extinction-capable. This is the single most important assumption in the METR timeline.",
    ),
    "trend_slowdown": dict(
        what="Whether AI progress slows down over time instead of continuing at its measured pace.",
        how="The doubling time lengthens by this fraction each year (growth rate b becomes b / (1 + s·t)).",
        range="0: the trend simply continues. 0.1: doubling time grows 10% a year. 0.3+: progress stalls considerably (for example from compute, energy or data limits).",
        evidence="Assumption. Every exponential trend eventually slows; when this one will is unknown.",
    ),
    "years_to_dangerous": dict(
        what="How many years the most capable country needs to build dangerous AI if it races at full speed.",
        how="Sets the leader's progress rate (1 / years). Other countries are slower, depending on their capability and the follower lag. Only used when the capability timeline is Manual.",
        range="2–5 years: very short timelines. 8 (default): moderate. 20–30: dangerous AI is a distant prospect.",
        evidence="Assumption. Expert forecasts vary enormously. Switch to the METR timeline to anchor it in data.",
    ),
    "follower_lag_years": dict(
        what="How far behind the leader the weakest countries are.",
        how="Country i needs (leader's years) + (1 − capability_i) × this lag to reach dangerous AI in a race.",
        range="0: everyone gets dangerous AI at the same time as the leader (instant diffusion). 15 (default): the weakest countries arrive about 15 years later. 40: leaders stay far ahead.",
        evidence="Assumption. Technology usually spreads, through copying, open models, espionage and talent moving, but how fast is uncertain. This setting has a large effect on race risk because it decides how many countries end up holding dangerous AI.",
    ),
    "legal_progress_rate": dict(
        what="How much compliant countries still advance toward dangerous AI under a ban.",
        how="Under a ban, compliant countries progress at this fraction of race speed. They can eventually reach dangerous AI even without cheating.",
        range="0: a ban completely freezes frontier progress. 0.15 (default): slow creep from algorithmic advances and small allowed models. 0.35+: the ban leaks badly.",
        evidence="Assumption, informed by algorithmic efficiency (compute needed halves about every 8 months), which lets capability grow without large banned training runs.",
    ),
    "covert_speed": dict(
        what="How fast a secret program advances compared with open racing.",
        how="Covert programs progress at this fraction of race speed (under regulation, at least as fast as licensed development).",
        range="Low: secrecy, limited chips and no outside talent slow a hidden program a lot. 1.0: a covert program is as fast as an open one.",
        evidence="Mixed. Historical secret programs (Soviet bioweapons, Iraq's nuclear effort) made real progress but were constrained by secrecy. 50% is a judgement.",
    ),
    # ---------------------------------------------------------------- Catastrophe risk
    "base_risk": dict(
        what="The yearly chance that one country holding dangerous AI, with normal safety culture, causes an extinction-level catastrophe.",
        how="Every country past the dangerous-AI threshold adds this much yearly risk, scaled by its capability, its setting (race, covert, licensed) and defensive AI.",
        range="0.0005 (0.05%/yr): low-risk worldview. 0.002 (default, 0.2%/yr). 0.01+ (1%/yr): high-concern worldview. Small yearly numbers add up across many countries and decades.",
        evidence="Assumption, the most important one in the model. It bundles misalignment (AI pursuing goals nobody intended), misuse by people, and accidents. The 2023 AI Impacts survey of 2,788 AI researchers gave a median 5% chance of AI-caused extinction by 2100; superforecasters give much lower figures.",
    ),
    "risk_capability_exponent": dict(
        what="Whether more capable countries carry more risk.",
        how="Each country's risk is multiplied by capability^k.",
        range="0: every country with dangerous AI is equally risky, however small its program. 1 (default): risk proportional to capability (bigger programs, more deployment). 2: the leaders dominate the risk.",
        evidence="Assumption.",
    ),
    "race_risk_mult": dict(
        what="How much more dangerous AI becomes when built under race conditions.",
        how="Multiplies the risk of countries racing openly (in the race scenario, holdouts, and after a regime collapses).",
        range="1: racing costs no safety. 2 (default): racing doubles risk as safety corners are cut. 5: racing is extremely reckless.",
        evidence="Assumption. The general pattern that competition squeezes safety spending is well documented in other industries, but the size of the effect for AI is unknown.",
    ),
    "covert_risk_mult": dict(
        what="How risky a secret AI program is compared with normal development.",
        how="Multiplies the risk of countries running covert programs.",
        range="Below 1: secret programs are smaller and more cautious. Above 1: no outside oversight, rushed work, no external safety review.",
        evidence="Assumption. Default 1.5 assumes the lack of oversight outweighs the caution.",
    ),
    "defense_effectiveness": dict(
        what="The 'AI to counter AI' argument: how well other countries' AI can stop a catastrophe.",
        how="When at least two countries hold dangerous AI, each country's catastrophe risk is reduced by this fraction, because others can detect and counter it.",
        range="0: offense always wins. 0.3 (default): defensive AI stops 30% of catastrophes. 1: defense always wins (no catastrophe from single systems while rivals exist).",
        evidence="Assumption. In cybersecurity attackers often have the edge; FAR.AI found attackers outpace defenders when both double compute, though defenses improve on larger models. See the sweep on the Race dynamics tab.",
    ),
    "conflict_risk_per_pair": dict(
        what="The yearly risk of a catastrophic conflict between two countries that both hold dangerous AI.",
        how="Each pair of holders adds this risk, scaled by the product of their capabilities, and reduced while a treaty regime holds.",
        range="0: AI powers never fight catastrophically. 0.0005 (default) per pair of top-capability countries. 0.002+: AI rivalry is highly unstable. With many countries the number of pairs grows quickly.",
        evidence="Mixed, by analogy with nuclear near-misses: the Cold War had several close calls (Cuban Missile Crisis, Petrov incident) over a few decades.",
    ),
    # ---------------------------------------------------------------- Benefits & trade-offs
    "gdp_uplift_pct": dict(
        what="How much AI raises world GDP each year once fully deployed.",
        how="Economic benefit each year = this percentage × world GDP (about $117 trillion) × the share of AI's potential realized in that scenario.",
        range="1%: Acemoglu's modest estimate. 3% (default): middle of the published range. 7%: Goldman Sachs's optimistic estimate. 15%: transformative AI.",
        evidence="Mixed. Published estimates range from about 1% over a decade (Acemoglu, Economic Policy 2025) to about 7% (Goldman Sachs Research 2023).",
    ),
    "health_savings_bn": dict(
        what="Yearly healthcare savings from AI at full deployment, in US-equivalent billions of dollars.",
        how="Health benefit each year = this amount × the share of AI's health potential realized in that scenario.",
        range="$200–360 billion: the published range for the US using today's technology.",
        evidence="Data-driven. Sahni, Stein, Zemmel and Cutler (NBER) estimate AI could save 5–10% of US healthcare spending, about $200–360 billion a year, with existing tools.",
    ),
    "narrow_share_econ": dict(
        what="The share of AI's economic gains that comes from narrow AI rather than frontier models.",
        how="Narrow AI (specialized tools below frontier compute thresholds) keeps working under every policy, including the ban. The rest depends on how far frontier AI gets.",
        range="Low: most economic value needs frontier general-purpose models, so a ban is costly. High: narrow tools deliver most of it, so a ban is cheap.",
        evidence="Assumption. Default 30%, because most recent economic estimates are driven by general-purpose generative AI.",
    ),
    "narrow_share_health": dict(
        what="The share of AI's health gains that comes from narrow AI.",
        how="As above, for health benefits.",
        range="Same interpretation as for the economy.",
        evidence="Mixed. Default 60%, because published health-savings estimates rely on existing tools such as diagnostics, imaging and administrative automation, most of which are narrow.",
    ),
    "narrow_share_science": dict(
        what="The share of AI's scientific gains that comes from narrow AI.",
        how="As above, for science.",
        range="Same interpretation as for the economy.",
        evidence="Mixed. AlphaFold, a narrow model, has predicted over 200 million protein structures used by millions of researchers. AI 'research assistants' that design experiments would need frontier models. Default 50%.",
    ),
    "narrow_maturity_years": dict(
        what="How long narrow AI takes to be fully adopted.",
        how="Narrow AI benefits ramp up linearly to full over this many years, identically in every scenario.",
        range="Short: fast adoption. Long: slow diffusion through hospitals, firms and labs.",
        evidence="Assumption. Default 8 years, a typical diffusion period for general-purpose technologies.",
    ),
    "discount_rate": dict(
        what="How much less a benefit counts for each year it is delayed.",
        how="Benefits in year t are divided by (1 + rate)^(t−1) before being added up.",
        range="0: a dollar in 30 years counts the same as today. 3% (default): standard for public policy analysis. 7%+: strongly favours near-term benefits.",
        evidence="A value choice. 3% is common in government cost-benefit analysis.",
    ),
    # ---------------------------------------------------------------- Game theory
    "gt_gain": dict(
        what="The yearly strategic payoff a country expects from a secret AI program.",
        how="Gain × the country's stake weight is compared with the expected penalty and fear of catastrophe. Only used when cheating is set to game-theoretic.",
        range="Higher: cheating pays more, so more countries cheat.",
        evidence="Assumption, in arbitrary 'utility' units. Only its size relative to the penalty and fear matters.",
    ),
    "gt_penalty": dict(
        what="The cost to a country if its secret program is caught: sanctions, reputation, and losing the cooperative regime.",
        how="Multiplied by the yearly detection probability to give the expected penalty from cheating.",
        range="Higher: cheating is deterred, as long as detection is likely enough.",
        evidence="Assumption, same units as the gain.",
    ),
    "gt_fear": dict(
        what="How much leaders fear that their own program could cause a catastrophe.",
        how="Subtracted from the payoff of cheating, whether or not the program is caught.",
        range="0: leaders ignore the risk. High: fear alone deters cheating.",
        evidence="Assumption. RAND's game-theory work finds fear of catastrophe deters some cheating, but not all.",
    ),
    "gt_rationality": dict(
        what="How noisy or erratic decisions are.",
        how="The 'temperature' of a quantal-response choice: decisions follow a smooth S-curve around the rational threshold rather than a sharp switch.",
        range="Low: countries are strictly rational and cheat only when it clearly pays. High: decisions are erratic, so some countries cheat even when it doesn't pay and some don't when it does.",
        evidence="Assumption. Real governments are neither perfectly rational nor random.",
    ),
    "gt_max_annual": dict(
        what="The highest yearly chance that a country starts a secret program, even when cheating clearly pays.",
        how="Caps each country's yearly cheating probability. Starting a secret program takes time, money and political decisions, so even a strongly tempted country doesn't start one every year.",
        range="Low: programs start rarely even when tempting. High: tempted countries act quickly.",
        evidence="Assumption. Default 10% per year.",
    ),
}
