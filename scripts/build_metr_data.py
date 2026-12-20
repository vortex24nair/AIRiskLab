"""Rebuild data/metr_horizons.csv and data/metr_horizon_boot.csv from METR's public run data.

Usage:
    git clone --depth 1 https://github.com/METR/eval-analysis-public.git
    pip install scikit-learn
    python scripts/build_metr_data.py eval-analysis-public          # Time Horizon 1.1 suite (2023-2026)
    python scripts/build_metr_data.py eval-analysis-public 1-0      # Time Horizon 1.0 suite (2019-2025)

Method (follows METR's time-horizon methodology):
  for each model, fit a logistic regression of task success on log2(human minutes), weighted by
  METR's diversity weights (invsqrt_task_weight), L2 regularization 0.1 (sklearn C = 10). The 50% time
  horizon is the task length where predicted success = 50%. Uncertainty: 200 bootstrap resamples of
  task families (METR's own bootstrap is hierarchical over families, tasks and runs; this is simpler).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.linear_model import LogisticRegression

N_BOOT = 200
REG = 0.1
OUT = Path(__file__).resolve().parent.parent / "data"


def horizon(df: pd.DataFrame) -> float:
    X = np.log2(df["human_minutes"].to_numpy())[:, None]
    y = df["score_binarized"].to_numpy()
    w = df["invsqrt_task_weight"].to_numpy()
    if y.min() == y.max():
        return np.nan
    m = LogisticRegression(C=1 / REG).fit(X, y, sample_weight=w / w.sum())
    b0, b1 = m.intercept_[0], m.coef_[0][0]
    if b1 >= 0:  # success should fall with task length
        return np.nan
    return float(2 ** (-b0 / b1))


def main(repo: str, version: str = "1-1"):
    repo = Path(repo)
    suffix = "" if version == "1-1" else "_v" + version.replace("-", "")
    runs = pd.read_json(repo / f"reports/time-horizon-{version}" / "data/raw/runs.jsonl", lines=True)
    runs = runs[(runs["alias"] != "human") & runs["human_minutes"].gt(0)]
    dates = yaml.safe_load(open(repo / "data/external/release_dates.yaml"))["date"]
    rng = np.random.default_rng(0)
    rows, boots = [], []
    for alias, g in runs.groupby("alias"):
        if alias not in dates or "human_minutes" not in g or g["invsqrt_task_weight"].isna().all():
            print("no release date, skipping:", alias)
            continue
        h = horizon(g)
        fams = g["task_family"].unique()
        by_fam = {f: d for f, d in g.groupby("task_family")}
        hb = []
        for b in range(N_BOOT):
            pick = rng.choice(fams, len(fams), replace=True)
            gb = pd.concat([by_fam[f] for f in pick], ignore_index=True)
            hb.append(horizon(gb))
            boots.append(dict(model=alias, boot=b, horizon_minutes=hb[-1]))
        hb = np.array(hb, float)
        rows.append(dict(model=alias.replace(" (Inspect)", ""), alias=alias, release_date=str(dates[alias]),
                         horizon_minutes=h, ci_low=np.nanpercentile(hb, 5), ci_high=np.nanpercentile(hb, 95),
                         n_runs=len(g)))
        print(f"{alias:38s} {str(dates[alias]):12s} {h:9.1f} min")
    df = pd.DataFrame(rows).sort_values("release_date")
    df["frontier"] = df["horizon_minutes"].cummax().eq(df["horizon_minutes"])
    df.to_csv(OUT / f"metr_horizons{suffix}.csv", index=False)
    bd = pd.DataFrame(boots)
    bd["model"] = bd["model"].str.replace(" (Inspect)", "", regex=False)
    bd.to_csv(OUT / f"metr_horizon_boot{suffix}.csv", index=False)
    print("wrote", OUT / f"metr_horizons{suffix}.csv")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "eval-analysis-public", sys.argv[2] if len(sys.argv) > 2 else "1-1")
