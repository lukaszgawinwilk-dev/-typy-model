"""Pobiera dane z football-data.co.uk i zapisuje znormalizowane pliki:

- data/matches.csv  – rozegrane mecze (wyniki, statystyki, sędzia, kursy, kursy zamknięcia)
- data/fixtures.csv – nadchodzące mecze z kursami (jeśli serwis je publikuje)

Uruchamiane w GitHub Actions (środowisko Claude nie ma dostępu do tej strony).
"""
from __future__ import annotations

import io
import sys
import time

import pandas as pd
import requests

from .common import DATA, FD_LEAGUES, FD_NEW_LEAGUES, season_codes

BASE = "https://www.football-data.co.uk"
UA = {"User-Agent": "typy-model/1.0 (prywatny projekt analityczny)"}

# Kolumny wyjściowe (nazwa_nasza: [kandydaci z pliku źródłowego])
COLMAP = {
    "home": ["HomeTeam", "Home", "HT"],
    "away": ["AwayTeam", "Away", "AT"],
    "fthg": ["FTHG", "HG"],
    "ftag": ["FTAG", "AG"],
    "hthg": ["HTHG"],
    "htag": ["HTAG"],
    "referee": ["Referee"],
    "hs": ["HS"], "as_": ["AS"],
    "hst": ["HST"], "ast": ["AST"],
    "hf": ["HF"], "af": ["AF"],
    "hc": ["HC"], "ac": ["AC"],
    "hy": ["HY"], "ay": ["AY"],
    "hr": ["HR"], "ar": ["AR"],
    # kursy przedmeczowe (średnia rynku, potem Bet365)
    "odds_h": ["AvgH", "B365H", "BbAvH"],
    "odds_d": ["AvgD", "B365D", "BbAvD"],
    "odds_a": ["AvgA", "B365A", "BbAvA"],
    "odds_o25": ["Avg>2.5", "B365>2.5", "BbAv>2.5"],
    "odds_u25": ["Avg<2.5", "B365<2.5", "BbAv<2.5"],
    # kursy zamknięcia (Pinnacle, potem średnia rynku)
    "close_h": ["PSCH", "AvgCH", "B365CH"],
    "close_d": ["PSCD", "AvgCD", "B365CD"],
    "close_a": ["PSCA", "AvgCA", "B365CA"],
    "close_o25": ["PC>2.5", "AvgC>2.5", "B365C>2.5"],
    "close_u25": ["PC<2.5", "AvgC<2.5", "B365C<2.5"],
}


def _get(url: str, tries: int = 3) -> bytes | None:
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code == 200 and r.content:
                return r.content
            if r.status_code == 404:
                return None
        except requests.RequestException as e:  # pragma: no cover - sieć
            print(f"  błąd {url}: {e}", file=sys.stderr)
        time.sleep(2 * (i + 1))
    return None


def _read_csv(raw: bytes) -> pd.DataFrame:
    if raw.startswith(b"\xef\xbb\xbf"):  # BOM UTF-8 – inaczej pierwsza kolumna nazywa się "ï»¿Div"
        raw = raw[3:]
    df = pd.read_csv(io.BytesIO(raw), encoding="latin-1", on_bad_lines="skip")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _normalize(df: pd.DataFrame, league: str, season: str | None) -> pd.DataFrame:
    out = pd.DataFrame()
    out["date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce").dt.strftime("%Y-%m-%d")
    out["time"] = df["Time"] if "Time" in df.columns else None
    out["league"] = league
    if season is None and "Season" in df.columns:
        out["season"] = df["Season"].astype(str)
    else:
        out["season"] = season
    for col, cands in COLMAP.items():
        for c in cands:
            if c in df.columns:
                out[col] = df[c]
                break
        else:
            out[col] = None
    out = out.rename(columns={"as_": "as"})
    out = out.dropna(subset=["date", "home", "away"])
    return out


def fetch_main(seasons: list[str]) -> list[pd.DataFrame]:
    frames = []
    for code in seasons:
        for div, league in FD_LEAGUES.items():
            url = f"{BASE}/mmz4281/{code}/{div}.csv"
            raw = _get(url)
            if raw is None:
                print(f"brak: {url}")
                continue
            df = _read_csv(raw)
            if df.empty or "Date" not in df.columns:
                continue
            frames.append(_normalize(df, league, code))
            print(f"ok: {league} {code} – {len(df)} meczów")
    return frames


def fetch_new(n_seasons: int) -> list[pd.DataFrame]:
    frames = []
    for code, league in FD_NEW_LEAGUES.items():
        url = f"{BASE}/new/{code}.csv"
        raw = _get(url)
        if raw is None:
            print(f"brak: {url}")
            continue
        df = _read_csv(raw)
        if df.empty:
            continue
        norm = _normalize(df, league, None)
        seasons = sorted(norm["season"].dropna().unique())[-n_seasons:]
        norm = norm[norm["season"].isin(seasons)]
        frames.append(norm)
        print(f"ok: {league} – {len(norm)} meczów")
    return frames


def fetch_fixtures() -> pd.DataFrame:
    frames = []
    for path in ("fixtures.csv", "new_league_fixtures.csv"):
        raw = _get(f"{BASE}/{path}")
        if raw is None:
            continue
        df = _read_csv(raw)
        if df.empty:
            continue
        if "Div" in df.columns:
            df = df[df["Div"].isin(FD_LEAGUES)]
            for div, league in FD_LEAGUES.items():
                part = df[df["Div"] == div]
                if not part.empty:
                    frames.append(_normalize(part, league, None))
        elif "Country" in df.columns:
            part = df[df["Country"].astype(str).str.contains("Poland", case=False)]
            if not part.empty:
                frames.append(_normalize(part, "Ekstraklasa", None))
    if not frames:
        print("football-data: brak nadchodzących meczów w fixtures.csv")
        return pd.DataFrame()
    fx = pd.concat(frames, ignore_index=True)
    fx["source"] = "football-data"
    print(f"football-data fixtures: {fx.groupby('league').size().to_dict()}")
    return fx[["date", "time", "league", "home", "away", "odds_h", "odds_d", "odds_a", "odds_o25", "odds_u25", "source"]]


def main() -> None:
    DATA.mkdir(exist_ok=True)
    seasons = season_codes()
    frames = fetch_main(seasons) + fetch_new(len(seasons))
    if not frames:
        print("Nie pobrano żadnych danych – zostawiam poprzednie pliki.")
        sys.exit(1)
    matches = pd.concat(frames, ignore_index=True)
    matches = matches[matches["fthg"].notna() & matches["ftag"].notna()]
    matches = matches.sort_values(["date", "league", "home"]).drop_duplicates(
        subset=["date", "league", "home", "away"], keep="last")
    matches.to_csv(DATA / "matches.csv", index=False)
    print(f"Zapisano data/matches.csv: {len(matches)} meczów")

    fx = fetch_fixtures()
    fx_path = DATA / "fixtures.csv"
    if not fx.empty:
        fx.to_csv(fx_path, index=False)
        print(f"Zapisano data/fixtures.csv: {len(fx)} meczów")
    elif fx_path.exists():
        fx_path.unlink()  # stary terminarz – ESPN uzupełni


if __name__ == "__main__":
    main()
