"""Wczytanie meczów i dołączenie xG z Understat (dopasowanie po dacie i podobieństwie nazw)."""
from __future__ import annotations

import difflib
import re

import numpy as np
import pandas as pd

from .common import DATA

# Ręczne aliasy: nazwa Understat -> nazwa football-data
ALIASES = {
    "Manchester United": "Man United",
    "Manchester City": "Man City",
    "Newcastle United": "Newcastle",
    "Wolverhampton Wanderers": "Wolves",
    "Nottingham Forest": "Nott'm Forest",
    "Tottenham": "Tottenham",
    "West Bromwich Albion": "West Brom",
    "Sheffield United": "Sheffield United",
    "Atletico Madrid": "Ath Madrid",
    "Athletic Club": "Ath Bilbao",
    "Real Betis": "Betis",
    "Real Sociedad": "Sociedad",
    "Celta Vigo": "Celta",
    "Rayo Vallecano": "Vallecano",
    "Espanyol": "Espanol",
    "Deportivo Alaves": "Alaves",
    "AC Milan": "Milan",
    "Parma Calcio 1913": "Parma",
    "Bayer Leverkusen": "Leverkusen",
    "Borussia M.Gladbach": "M'gladbach",
    "Borussia Dortmund": "Dortmund",
    "Eintracht Frankfurt": "Ein Frankfurt",
    "FC Cologne": "FC Koln",
    "Mainz 05": "Mainz",
    "RasenBallsport Leipzig": "RB Leipzig",
    "Hamburger SV": "Hamburg",
    "Paris Saint Germain": "Paris SG",
    "Saint-Etienne": "St Etienne",
}


def _norm(s: str) -> str:
    s = str(s).lower()
    s = re.sub(r"\b(fc|cf|ac|afc|sc|calcio|club|de|cd|ud|sd|1\.)\b", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)


def _sim(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, _norm(a), _norm(b)).ratio()


def load_matches(with_xg: bool = True) -> pd.DataFrame:
    df = pd.read_csv(DATA / "matches.csv")
    df["date"] = pd.to_datetime(df["date"])
    df = df.rename(columns={"fthg": "gh", "ftag": "ga"})
    df["xg_h"] = np.nan
    df["xg_a"] = np.nan
    xg_path = DATA / "xg.csv"
    if with_xg and xg_path.exists():
        xg = pd.read_csv(xg_path)
        xg["date"] = pd.to_datetime(xg["date"])
        df = _attach_xg(df, xg)
    return df


def _attach_xg(df: pd.DataFrame, xg: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    by_key = {}
    for i, r in df.iterrows():
        by_key.setdefault((r["league"], r["date"]), []).append(i)
    matched = 0
    for _, r in xg.iterrows():
        h = ALIASES.get(r["home_us"], r["home_us"])
        a = ALIASES.get(r["away_us"], r["away_us"])
        best, best_s = None, 0.0
        for delta in (0, -1, 1):
            for i in by_key.get((r["league"], r["date"] + pd.Timedelta(days=delta)), []):
                s = _sim(h, df.at[i, "home"]) + _sim(a, df.at[i, "away"])
                if s > best_s:
                    best, best_s = i, s
        if best is not None and best_s >= 1.2:
            df.at[best, "xg_h"] = r["xg_h"]
            df.at[best, "xg_a"] = r["xg_a"]
            matched += 1
    print(f"xG dopasowane do {matched}/{len(xg)} meczów")
    return df


def model_targets(df: pd.DataFrame, xg_weight: float = 0.5) -> pd.DataFrame:
    """Cel do dopasowania modelu: mieszanka goli i xG (gdy xG dostępne)."""
    df = df.copy()
    has = df["xg_h"].notna() & df["xg_a"].notna()
    df["th"] = df["gh"].astype(float)
    df["ta"] = df["ga"].astype(float)
    df.loc[has, "th"] = (1 - xg_weight) * df.loc[has, "gh"] + xg_weight * df.loc[has, "xg_h"]
    df.loc[has, "ta"] = (1 - xg_weight) * df.loc[has, "ga"] + xg_weight * df.loc[has, "xg_a"]
    return df
