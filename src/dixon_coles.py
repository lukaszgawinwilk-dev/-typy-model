"""Model Dixon-Coles z wagą czasową (świeże mecze ważą więcej).

fit(matches, as_of) -> DCModel; DCModel.predict(home, away) -> macierz wyników,
markets(matrix) -> słownik prawdopodobieństw rynków.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

MAX_GOALS = 10


def _tau(x, y, lh, la, rho):
    t = np.ones_like(lh)
    m00 = (x == 0) & (y == 0)
    m01 = (x == 0) & (y == 1)
    m10 = (x == 1) & (y == 0)
    m11 = (x == 1) & (y == 1)
    t[m00] = 1 - lh[m00] * la[m00] * rho
    t[m01] = 1 + lh[m01] * rho
    t[m10] = 1 + la[m10] * rho
    t[m11] = 1 - rho
    return t


@dataclass
class DCModel:
    teams: list[str]
    attack: np.ndarray
    defence: np.ndarray
    home_adv: float
    rho: float
    n_matches: int

    def _idx(self, team: str) -> int | None:
        try:
            return self.teams.index(team)
        except ValueError:
            return None

    def lambdas(self, home: str, away: str) -> tuple[float, float] | None:
        i, j = self._idx(home), self._idx(away)
        if i is None or j is None:
            return None
        lh = np.exp(self.attack[i] + self.defence[j] + self.home_adv)
        la = np.exp(self.attack[j] + self.defence[i])
        return float(lh), float(la)

    def predict(self, home: str, away: str, lam: tuple[float, float] | None = None) -> np.ndarray | None:
        lam = lam or self.lambdas(home, away)
        if lam is None:
            return None
        return score_matrix(*lam, self.rho)


def score_matrix(lh: float, la: float, rho: float = 0.0) -> np.ndarray:
    g = np.arange(MAX_GOALS + 1)
    m = np.outer(poisson.pmf(g, lh), poisson.pmf(g, la))
    m[0, 0] *= 1 - lh * la * rho
    m[0, 1] *= 1 + lh * rho
    m[1, 0] *= 1 + la * rho
    m[1, 1] *= 1 - rho
    m = np.clip(m, 0, None)
    return m / m.sum()


def fit(df: pd.DataFrame, as_of: pd.Timestamp, xi: float = 0.0019,
        goals_cols: tuple[str, str] = ("gh", "ga"), min_matches: int = 60) -> DCModel | None:
    """df: kolumny date (datetime), home, away + goals_cols. Tylko mecze przed as_of."""
    d = df[df["date"] < as_of].dropna(subset=list(goals_cols))
    if len(d) < min_matches:
        return None
    teams = sorted(set(d["home"]) | set(d["away"]))
    idx = {t: k for k, t in enumerate(teams)}
    hi = d["home"].map(idx).to_numpy()
    ai = d["away"].map(idx).to_numpy()
    x = d[goals_cols[0]].to_numpy(dtype=float)
    y = d[goals_cols[1]].to_numpy(dtype=float)
    days = (as_of - d["date"]).dt.days.to_numpy(dtype=float)
    w = np.exp(-xi * days)
    n = len(teams)
    xi_int = np.rint(x).astype(int)
    yi_int = np.rint(y).astype(int)

    def nll(p):
        att = p[:n] - p[:n].mean()
        de = p[n:2 * n]
        home, rho = p[2 * n], p[2 * n + 1]
        lh = np.exp(att[hi] + de[ai] + home)
        la = np.exp(att[ai] + de[hi])
        # log-Poisson bez stałej (x! nie zależy od parametrów; dla xG ułamkowych też działa)
        ll = x * np.log(lh) - lh + y * np.log(la) - la
        t = _tau(xi_int, yi_int, lh, la, rho)
        ll = ll + np.log(np.clip(t, 1e-10, None))
        return -(w * ll).sum() + 1e-3 * (p[:2 * n] ** 2).sum()

    p0 = np.concatenate([np.zeros(n), np.zeros(n), [0.25, -0.05]])
    bounds = [(-3, 3)] * (2 * n) + [(-1, 1), (-0.3, 0.3)]
    res = minimize(nll, p0, method="L-BFGS-B", bounds=bounds, options={"maxiter": 500})
    p = res.x
    att = p[:n] - p[:n].mean()
    return DCModel(teams, att, p[n:2 * n], float(p[2 * n]), float(p[2 * n + 1]), len(d))


def markets(m: np.ndarray) -> dict[str, float]:
    g = np.arange(m.shape[0])
    total = g[:, None] + g[None, :]
    p1 = float(np.tril(m, -1).sum())
    px = float(np.trace(m))
    p2 = float(np.triu(m, 1).sum())
    ph = m.sum(axis=1)  # gole gospodarza
    pa = m.sum(axis=0)
    out = {
        "1": p1, "X": px, "2": p2,
        "1X": p1 + px, "X2": px + p2, "12": p1 + p2,
        "BTTS_tak": float(m[1:, 1:].sum()),
    }
    for line in (1.5, 2.5, 3.5):
        over = float(m[total > line].sum())
        out[f"Over_{line}"] = over
        out[f"Under_{line}"] = 1 - over
    for line in (0.5, 1.5):
        out[f"H_over_{line}"] = float(ph[g > line].sum())
        out[f"A_over_{line}"] = float(pa[g > line].sum())
    return out


def settle(market: str, gh: int, ga: int) -> bool:
    """Czy typ na danym rynku wszedł przy wyniku gh:ga."""
    t = gh + ga
    if market == "1":
        return gh > ga
    if market == "X":
        return gh == ga
    if market == "2":
        return gh < ga
    if market == "1X":
        return gh >= ga
    if market == "X2":
        return gh <= ga
    if market == "12":
        return gh != ga
    if market == "BTTS_tak":
        return gh > 0 and ga > 0
    if market.startswith("Over_"):
        return t > float(market.split("_")[1])
    if market.startswith("Under_"):
        return t < float(market.split("_")[1])
    if market.startswith("H_over_"):
        return gh > float(market.split("_")[2])
    if market.startswith("A_over_"):
        return ga > float(market.split("_")[2])
    raise ValueError(market)
