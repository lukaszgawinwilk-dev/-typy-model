"""Model statystyk meczowych drużyn: strzały, celne, faule, kartki, rożne.

Oczekiwana wartość dla drużyny = średnia z (jej średnia "za" w roli dom/wyjazd
z ostatnich N meczów, średnia "przeciw" rywala w przeciwnej roli),
przemnożona przez współczynnik ligi. Prawdopodobieństwo linii – rozkład
ujemny dwumianowy (wariancja = dispersion × średnia).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import nbinom

# statystyka -> (kolumna gospodarza, kolumna gościa)
STATS = {
    "shots": ("hs", "as"),
    "sot": ("hst", "ast"),
    "fouls": ("hf", "af"),
    "cards": ("cards_h", "cards_a"),
    "corners": ("hc", "ac"),
}
DISPERSION = {"shots": 1.4, "sot": 1.3, "fouls": 1.3, "cards": 1.2, "corners": 1.5}


def add_cards(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["cards_h"] = df["hy"].astype(float) + df["hr"].fillna(0).astype(float)
    df["cards_a"] = df["ay"].astype(float) + df["ar"].fillna(0).astype(float)
    return df


def team_expect(df: pd.DataFrame, as_of: pd.Timestamp, home: str, away: str,
                stat: str, n: int = 10) -> tuple[float, float] | None:
    hcol, acol = STATS[stat]
    d = df[(df["date"] < as_of)].dropna(subset=[hcol, acol])
    if d.empty:
        return None
    league_h = d[hcol].tail(400).mean()
    league_a = d[acol].tail(400).mean()
    h_home = d[d["home"] == home].tail(n)
    a_away = d[d["away"] == away].tail(n)
    if len(h_home) < 3 or len(a_away) < 3:
        return None
    # za / przeciw w danej roli, ściągnięte do średniej ligi
    h_for = 0.7 * h_home[hcol].mean() + 0.3 * league_h
    h_against = 0.7 * h_home[acol].mean() + 0.3 * league_a
    a_for = 0.7 * a_away[acol].mean() + 0.3 * league_a
    a_against = 0.7 * a_away[hcol].mean() + 0.3 * league_h
    exp_h = h_for * (a_against / league_h) if league_h else h_for
    exp_a = a_for * (h_against / league_a) if league_a else a_for
    return float(exp_h), float(exp_a)


def prob_over(mean: float, line: float, stat: str) -> float:
    """P(X > line) dla rozkładu ujemnego dwumianowego o średniej mean."""
    disp = DISPERSION.get(stat, 1.3)
    var = max(mean * disp, mean + 1e-6)
    p = mean / var
    r = mean * p / (1 - p)
    k = int(np.floor(line))
    return float(1 - nbinom.cdf(k, r, p))
