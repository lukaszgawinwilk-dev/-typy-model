"""Prognozy na nadchodzące mecze -> data/predictions/latest.json (+ kopia z datą).

Dla każdego meczu z data/fixtures.csv (najbliższe DAYS_AHEAD dni):
prawdopodobieństwa rynków z Dixon-Coles (parametry z reports/params.json),
mieszanie z rynkiem (kursy przedmeczowe), kalibracja z testu na historii,
oczekiwane statystyki (strzały, celne, kartki) i "najpewniejszy typ meczu".
"""
from __future__ import annotations

import json
import math

import pandas as pd

from .backtest import MARGIN, MARKET_GROUP, PICK_MARKETS, calibrate, novig
from .common import DATA, PRED_DIR, REPORTS
from .data_prep import load_matches, model_targets, resolve_team
from .dixon_coles import fit, markets
from .stats_model import add_cards, prob_over, team_expect

DAYS_AHEAD = 14
DEFAULT = {"xi": 0.0019, "blend": 0.5, "threshold": 0.70, "min_odds": 1.20}


def load_params() -> dict:
    p = REPORTS / "params.json"
    return json.loads(p.read_text()) if p.exists() else {}


def main() -> None:
    PRED_DIR.mkdir(parents=True, exist_ok=True)
    fx_path = DATA / "fixtures.csv"
    if not fx_path.exists():
        print("Brak data/fixtures.csv – nic do prognozowania.")
        return
    try:
        fx = pd.read_csv(fx_path)
    except pd.errors.EmptyDataError:
        fx = pd.DataFrame(columns=["date", "league", "home", "away"])
    fx["date"] = pd.to_datetime(fx["date"])
    today = pd.Timestamp.today().normalize()
    fx = fx[(fx["date"] >= today) & (fx["date"] <= today + pd.Timedelta(days=DAYS_AHEAD))]
    params = load_params()
    cal = params.get("calibration", {})
    thr = params.get("threshold", DEFAULT["threshold"])
    min_odds = params.get("min_odds", DEFAULT["min_odds"])
    df = load_matches()
    dfc = add_cards(df)
    out = []
    for lg, part in fx.groupby("league"):
        xi = params.get("xi", {}).get(lg, DEFAULT["xi"])
        w = params.get("blend", {}).get(lg, DEFAULT["blend"])
        xgw = params.get("xg_weight", {}).get(lg, 0.0)
        hist = model_targets(df[df["league"] == lg], xg_weight=xgw)
        model = fit(hist, today, xi=xi, goals_cols=("th", "ta"))
        if model is None:
            continue
        for _, r in part.iterrows():
            home_m = resolve_team(r["home"], model.teams)
            away_m = resolve_team(r["away"], model.teams)
            if home_m is None or away_m is None or home_m == away_m:
                print(f"  nie dopasowano: {lg} {r['home']} – {r['away']}")
                continue
            lam = model.lambdas(home_m, away_m)
            if lam is None:
                continue
            raw = markets(model.predict(home_m, away_m, lam))
            mh, md, ma = novig(r.get("odds_h"), r.get("odds_d"), r.get("odds_a"))
            mo, mu = novig(r.get("odds_o25"), r.get("odds_u25"))
            mk_market = {"1": mh, "X": md, "2": ma, "Over_2.5": mo, "Under_2.5": mu}
            if not pd.isna(mh):
                mk_market.update({"1X": mh + md, "X2": md + ma, "12": mh + ma})
            odds_known = {"1": r.get("odds_h"), "X": r.get("odds_d"), "2": r.get("odds_a"),
                          "Over_2.5": r.get("odds_o25"), "Under_2.5": r.get("odds_u25")}
            probs = {}
            for mk in PICK_MARKETS:
                p = raw[mk]
                m = mk_market.get(mk)
                if m is not None and not pd.isna(m):
                    p = w * p + (1 - w) * m
                probs[mk] = round(calibrate(p, MARKET_GROUP[mk], cal), 4)
            best = None
            for mk, p in probs.items():
                o = odds_known.get(mk)
                est = o is None or pd.isna(o) or o <= 1
                odds = round(1 / (p * (1 + MARGIN)), 2) if est else float(o)
                if odds < min_odds or p < thr:
                    continue
                if best is None or p > best["prob"]:
                    best = {"market": mk, "prob": p, "odds": odds, "oddsEstimated": est}
            stats = {}
            for st in ("shots", "sot", "cards"):
                e = team_expect(dfc[dfc["league"] == lg], today, home_m, away_m, st)
                if e:
                    stats[st] = {"home": round(e[0], 2), "away": round(e[1], 2)}
            stat_tips = []
            for st, back in (("shots", 2.5), ("sot", 1.5)):
                if st in stats:
                    for side, team in (("home", r["home"]), ("away", r["away"])):
                        mean = stats[st][side]
                        line = math.floor(mean) - back
                        if line >= 0.5:
                            stat_tips.append({"stat": st, "team": team, "line": line,
                                              "prob": round(prob_over(mean, line, st), 4)})
            out.append({
                "date": r["date"].strftime("%Y-%m-%d"), "time": None if pd.isna(r.get("time")) else r.get("time"),
                "league": lg, "home": r["home"], "away": r["away"],
                "lambda": [round(lam[0], 3), round(lam[1], 3)],
                "probs": probs, "best": best, "expected_stats": stats,
                "stat_tips": sorted(stat_tips, key=lambda x: -x["prob"])[:2],
            })
    out.sort(key=lambda x: (x["date"], x["time"] or "", x["league"]))
    payload = {"generated": pd.Timestamp.now(tz="Europe/Warsaw").isoformat(timespec="minutes"),
               "threshold": thr, "n": len(out), "matches": out}
    text = json.dumps(payload, indent=1, ensure_ascii=False)
    (PRED_DIR / "latest.json").write_text(text)
    (PRED_DIR / f"{today.strftime('%Y-%m-%d')}.json").write_text(text)
    print(f"Prognozy: {len(out)} meczów, z typem: {sum(1 for m in out if m['best'])}")


if __name__ == "__main__":
    main()
