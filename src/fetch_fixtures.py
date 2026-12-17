"""Terminarz najbliższych dni z publicznego API ESPN (zapasowe źródło, gdy
football-data.co.uk nie publikuje nadchodzących meczów danej ligi).

Dopisuje do data/fixtures.csv mecze lig, których tam brakuje.
"""
from __future__ import annotations

import datetime as dt

import pandas as pd
import requests

from .common import DATA

ESPN = "https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/scoreboard?dates={d}"
ESPN_LEAGUES = {
    "eng.1": "EPL", "eng.2": "Championship", "esp.1": "LaLiga", "ita.1": "SerieA",
    "ger.1": "Bundesliga", "fra.1": "Ligue1", "por.1": "LigaPortugal", "pol.1": "Ekstraklasa",
}
DAYS_AHEAD = 14


def _american_to_decimal(ml) -> float | None:
    try:
        ml = float(ml)
    except (TypeError, ValueError):
        return None
    if ml > 0:
        return round(1 + ml / 100, 3)
    if ml < 0:
        return round(1 + 100 / abs(ml), 3)
    return None


def fetch(days: int = DAYS_AHEAD) -> pd.DataFrame:
    rows = []
    today = dt.datetime.now(dt.timezone.utc).date()
    for code, league in ESPN_LEAGUES.items():
        for k in range(days + 1):
            d = (today + dt.timedelta(days=k)).strftime("%Y%m%d")
            try:
                r = requests.get(ESPN.format(code=code, d=d), timeout=30)
                data = r.json() if r.status_code == 200 else {}
            except (requests.RequestException, ValueError):
                continue
            for ev in (data or {}).get("events") or []:
                try:
                    row = _parse_event(ev, league)
                except Exception as e:  # pojedynczy zepsuty rekord nie może wywrócić całej akcji
                    print(f"ESPN {code} {d}: pominięto rekord ({e})")
                    continue
                if row:
                    rows.append(row)
    return pd.DataFrame(rows).drop_duplicates(subset=["date", "league", "home", "away"]) if rows else pd.DataFrame()


def _parse_event(ev: dict, league: str) -> dict | None:
    comp = (ev.get("competitions") or [{}])[0] or {}
    if ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return None
    teams = {c.get("homeAway"): (c.get("team") or {}).get("displayName") for c in comp.get("competitors") or []}
    if not teams.get("home") or not teams.get("away"):
        return None
    when = pd.Timestamp(ev.get("date")).tz_convert("Europe/Warsaw")
    odds = (comp.get("odds") or [{}])[0] or {}
    return {
        "date": when.strftime("%Y-%m-%d"), "time": when.strftime("%H:%M"), "league": league,
        "home": teams["home"], "away": teams["away"],
        "odds_h": _american_to_decimal((odds.get("homeTeamOdds") or {}).get("moneyLine")),
        "odds_d": _american_to_decimal((odds.get("drawOdds") or {}).get("moneyLine")),
        "odds_a": _american_to_decimal((odds.get("awayTeamOdds") or {}).get("moneyLine")),
        "odds_o25": None, "odds_u25": None, "source": "espn",
    }


def main() -> None:
    path = DATA / "fixtures.csv"
    base = pd.read_csv(path) if path.exists() else pd.DataFrame()
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    if not base.empty:
        base = base[base["date"] >= today]  # football-data bywa nieaktualne (miniony weekend)
    espn = fetch()
    if espn.empty:
        print("ESPN: brak meczów.")
        base.to_csv(path, index=False)
        return
    # dopisz mecze z dni/lig, których football-data nie ma (np. Ekstraklasa tylko na bieżący tydzień)
    have = set(zip(base["date"], base["league"])) if not base.empty else set()
    add = espn[[(d, l) not in have for d, l in zip(espn["date"], espn["league"])]]
    out = pd.concat([base, add], ignore_index=True) if not base.empty else add
    out.to_csv(path, index=False)
    print(f"ESPN: dodano {len(add)} meczów (ligi: {sorted(add['league'].unique())}); razem {len(out)}")


if __name__ == "__main__":
    main()
