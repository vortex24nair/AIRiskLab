"""Game-theoretic defection rule (quantal-response best reply).

Each year, a compliant actor i weighs a covert program:
    net_i = gain * stake_i  -  p_detect * penalty  -  fear
    P(defect_i) = max_annual * sigmoid(net_i / temperature)
Cheating is a strict best response when  gain * stake_i > p_detect * penalty + fear.
"""
import numpy as np


def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x, -50, 50)))


def defect_prob(gain, stake, p_detect, penalty, fear, temperature, max_annual):
    net = gain * np.asarray(stake) - np.asarray(p_detect) * penalty - fear
    return max_annual * sigmoid(net / temperature)


def threshold_gain(p_detect, penalty, fear):
    """Gain (per unit stake) above which cheating is the rational best response."""
    return np.asarray(p_detect) * penalty + fear


def phase_grid(penalty, fear, temperature, max_annual, n=120, gain_max=5.0):
    d = np.linspace(0, 1, n)
    g = np.linspace(0, gain_max, n)
    D, G = np.meshgrid(d, g)
    Z = defect_prob(G, 1.0, D, penalty, fear, temperature, max_annual)
    return d, g, Z
