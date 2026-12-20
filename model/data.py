"""Load the treaty dataset and fit the historical models.

Three models are fitted, each with bootstrap uncertainty:
  1. Covert-violation hazard  (Poisson regression, events per treaty-year)
  2. Open-defection hazard    (withdrawal / suspension / open violation)
  3. Detection lag            (log-linear regression of years-until-caught on verification)
All use verification strength and strategic stakes as predictors.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "treaties.csv"
CURRENT_YEAR = 2026
N_BOOT = 400
PRIOR_SD = 1.0  # weak Gaussian prior on slopes; data are few (n≈26)


def load_treaties(path=DATA_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    end = df["end_year"].fillna(CURRENT_YEAR)
    first_event = np.where(df["outcome"] == "covert", df["defect_start"],
                           np.where(df["outcome"] == "open", df["end_year"], end))
    df["exposure_years"] = np.maximum(first_event - df["year_signed"], 1).astype(float)
    df["covert_event"] = (df["outcome"] == "covert").astype(int)
    df["open_event"] = (df["outcome"] == "open").astype(int)
    df["detection_lag"] = df["detected_year"] - df["defect_start"]
    return df


def _fit_poisson(X, y, exposure):
    X1 = np.column_stack([np.ones(len(X)), X])
    off = np.log(exposure)

    def nll(b):
        eta = X1 @ b + off
        return -(y * eta - np.exp(eta)).sum() + 0.5 * np.sum((b[1:] / PRIOR_SD) ** 2)

    b0 = np.zeros(X1.shape[1])
    b0[0] = np.log(max(y.sum(), 0.5) / exposure.sum())
    return minimize(nll, b0, method="BFGS").x


def _fit_lag(v, lag, ridge=0.1):
    X1 = np.column_stack([np.ones(len(v)), v])
    yv = np.log(lag + 0.5)
    A = X1.T @ X1 + np.diag([0.0, ridge])
    return np.linalg.solve(A, X1.T @ yv)


@dataclass
class FitResult:
    df: pd.DataFrame
    cov_coef: np.ndarray
    cov_boot: np.ndarray
    open_coef: np.ndarray
    open_boot: np.ndarray
    det_coef: np.ndarray
    det_boot: np.ndarray


def fit_models(df: pd.DataFrame, seed: int = 7) -> FitResult:
    rng = np.random.default_rng(seed)
    X = df[["verification", "stakes"]].to_numpy(float)
    expo = df["exposure_years"].to_numpy(float)
    yc = df["covert_event"].to_numpy(float)
    yo = df["open_event"].to_numpy(float)
    cv = df.loc[df.covert_event == 1, "verification"].to_numpy(float)
    cl = df.loc[df.covert_event == 1, "detection_lag"].to_numpy(float)

    cov = _fit_poisson(X, yc, expo)
    opn = _fit_poisson(X, yo, expo)
    det = _fit_lag(cv, cl)

    n, m = len(df), len(cv)
    cb, ob, db = [], [], []
    for _ in range(N_BOOT):
        i = rng.integers(0, n, n)
        cb.append(_fit_poisson(X[i], yc[i], expo[i]))
        ob.append(_fit_poisson(X[i], yo[i], expo[i]))
        j = rng.integers(0, m, m)
        db.append(_fit_lag(cv[j], cl[j]))
    return FitResult(df, cov, np.array(cb), opn, np.array(ob), det, np.array(db))


# ---- model evaluators (vectorised over coefficient rows) -----------------

def annual_prob_from_poisson(coef, v, s, mult=1.0):
    coef = np.atleast_2d(coef)
    lam = np.exp(coef[:, 0] + coef[:, 1] * v + coef[:, 2] * s) * mult
    return 1 - np.exp(-lam)


def median_detection_lag(coef, v):
    coef = np.atleast_2d(coef)
    return np.maximum(np.exp(coef[:, 0] + coef[:, 1] * v) - 0.5, 0.5)


def annual_detection_prob(coef, v, mult=1.0):
    hazard = np.log(2) / median_detection_lag(coef, v) * mult
    return 1 - np.exp(-hazard)


def coef_table(fit: FitResult) -> pd.DataFrame:
    def row(name, point, boot, j, kind):
        lo, hi = np.percentile(boot[:, j], [5, 95])
        if kind == "poisson":
            return dict(model=name, term=["intercept", "verification", "stakes"][j], estimate=point[j],
                        ci90_low=lo, ci90_high=hi, interpretation=(
                            "baseline log-hazard" if j == 0 else
                            f"×{np.exp(point[j]):.2f} hazard per +1 level"))
        return dict(model=name, term=["intercept", "verification"][j], estimate=point[j], ci90_low=lo, ci90_high=hi,
                    interpretation="baseline log-lag" if j == 0 else f"×{np.exp(point[j]):.2f} detection lag per +1 level")
    rows = [row("Covert-violation hazard", fit.cov_coef, fit.cov_boot, j, "poisson") for j in range(3)]
    rows += [row("Open-defection hazard", fit.open_coef, fit.open_boot, j, "poisson") for j in range(3)]
    rows += [row("Detection lag", fit.det_coef, fit.det_boot, j, "lag") for j in range(2)]
    return pd.DataFrame(rows)
