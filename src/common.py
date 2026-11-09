"""Wspólna konfiguracja: ligi, sezony, ścieżki."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
PRED_DIR = DATA / "predictions"

# Kod football-data.co.uk -> nasz kod ligi
FD_LEAGUES = {
    "E0": "EPL",
    "E1": "Championship",
    "SP1": "LaLiga",
    "I1": "SerieA",
    "D1": "Bundesliga",
    "F1": "Ligue1",
    "P1": "LigaPortugal",
}
# Ligi z plików "new" (inny format, bez statystyk meczowych)
FD_NEW_LEAGUES = {"POL": "Ekstraklasa"}

# Understat: nasz kod -> nazwa ligi w Understat
UNDERSTAT_LEAGUES = {
    "EPL": "EPL",
    "LaLiga": "La_liga",
    "SerieA": "Serie_A",
    "Bundesliga": "Bundesliga",
    "Ligue1": "Ligue_1",
}

N_SEASONS = 5  # ile sezonów historii pobieramy


def season_codes(today: dt.date | None = None, n: int = N_SEASONS) -> list[str]:
    """Kody sezonów football-data, np. '2627' dla 2026/27, od najstarszego."""
    today = today or dt.date.today()
    start = today.year if today.month >= 7 else today.year - 1
    codes = []
    for y in range(start - n + 1, start + 1):
        codes.append(f"{y % 100:02d}{(y + 1) % 100:02d}")
    return codes


def current_season_start(today: dt.date | None = None) -> int:
    today = today or dt.date.today()
    return today.year if today.month >= 7 else today.year - 1
