"""Pobiera xG meczów z Understat (5 czołowych lig) -> data/xg.csv.

Najpierw próbuje endpointu JSON (nowsza wersja strony), potem starego
formatu z `JSON.parse('...')` w HTML. Błędy nie przerywają całego przebiegu.
"""
from __future__ import annotations

import codecs
import json
import re
import sys
import time

import pandas as pd
import requests

from .common import DATA, UNDERSTAT_LEAGUES, current_season_start, N_SEASONS

UA = {
    "User-Agent": "Mozilla/5.0 (typy-model; prywatny projekt analityczny)",
    "X-Requested-With": "XMLHttpRequest",
}


def _dates_json(league: str, year: int) -> list | None:
    try:
        r = requests.get(f"https://understat.com/getLeagueData/{league}/{year}", headers=UA, timeout=60)
        if r.status_code == 200 and r.text.strip().startswith("{"):
            data = r.json()
            if isinstance(data, dict) and "dates" in data:
                return data["dates"]
    except (requests.RequestException, ValueError):
        pass
    try:
        r = requests.get(f"https://understat.com/league/{league}/{year}", headers=UA, timeout=60)
        m = re.search(r"datesData\s*=\s*JSON\.parse\('(.+?)'\)", r.text)
        if m:
            return json.loads(codecs.decode(m.group(1), "unicode_escape"))
    except (requests.RequestException, ValueError):
        pass
    return None


def main() -> None:
    rows = []
    start = current_season_start()
    for code, us_league in UNDERSTAT_LEAGUES.items():
        for year in range(start - N_SEASONS + 1, start + 1):
            dates = _dates_json(us_league, year)
            if not dates:
                print(f"brak xG: {code} {year}", file=sys.stderr)
                continue
            n = 0
            for m in dates:
                if not m.get("isResult"):
                    continue
                try:
                    rows.append({
                        "date": str(m["datetime"])[:10],
                        "league": code,
                        "home_us": m["h"]["title"],
                        "away_us": m["a"]["title"],
                        "xg_h": float(m["xG"]["h"]),
                        "xg_a": float(m["xG"]["a"]),
                    })
                    n += 1
                except (KeyError, TypeError, ValueError):
                    continue
            print(f"ok xG: {code} {year} – {n} meczów")
            time.sleep(1.5)
    if rows:
        pd.DataFrame(rows).to_csv(DATA / "xg.csv", index=False)
        print(f"Zapisano data/xg.csv: {len(rows)} meczów")
    else:
        print("Understat niedostępny – pomijam xG.")


if __name__ == "__main__":
    main()
