"""Test na historii (walk-forward) i nauka parametrów.

Dla każdej ligi, tydzień po tygodniu w oknie testowym (domyślnie ostatnie 365 dni):
dopasowuje model tylko na meczach sprzed danego tygodnia i prognozuje ten tydzień.
Na tej podstawie uczy się:
  - xi (szybkość "zapominania" starych meczów) per liga,
  - waga mieszania modelu z rynkiem (kursy przedmeczowe) per liga,
  - tabela kalibracji (prognozowana szansa -> faktyczna trafność) per grupa rynków,
  - próg pewności strategii "najpewniejszy typ meczu" maksymalizujący trafność
    przy średnim kursie >= MIN_AVG_ODDS.
Wyniki: reports/params.json, reports/backtest.md, reports/backtest_preds.csv.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np
import pandas as pd

from .common import REPORTS
from .data_prep import load_matches, model_targets
from .dixon_coles import fit, markets, settle
from .stats_model import add_cards, prob_over, team_expect

TEST_DAYS = 365
XI_GRID = [0.001, 0.0019, 0.003]
BLEND_GRID = [round(x, 1) for x in np.arange(0, 1.01, 0.1)]
THRESHOLDS = [0.60, 0.65, 0.70, 0.75, 0.80]
MIN_ODDS = 1.20
MIN_AVG_ODDS = 1.25
MARGIN = 0.06  # założona marża dla rynków bez znanych kursów

MARKET_GROUP = {
    "1": "winner", "X": "winner", "2": "winner", "1X": "dc", "X2": "dc", "12": "dc",
    "Over_1.5": "goals", "Over_2.5": "goals", "Over_3.5": "goals",
    "Under_1.5": "goals", "Under_2.5": "goals", "Under_3.5": "goals",
    "H_over_0.5": "team_goals", "A_over_0.5": "team_goals",
    "H_over_1.5": "team_goals", "A_over_1.5": "team_goals",
}
PICK_MARKETS = list(MARKET_GROUP)  # BTTS wyłączone (słabe wyniki w kalibracji z bazy)


def novig(*odds):
    inv = [1 / o if o and o > 1 else np.nan for o in odds]
    s = np.nansum(inv)
    if not s or any(np.isnan(inv)):
        return [np.nan] * len(odds)
    return [i / s for i in inv]


def walk_forward(df: pd.DataFrame, league: str, xi: float, start: pd.Timestamp) -> list[dict]:
    d = df[df["league"] == league].sort_values("date")
    test = d[d["date"] >= start]
    rows = []
    if test.empty:
        return rows
    weeks = test["date"].dt.to_period("W").unique()
    for wk in weeks:
        wk_matches = test[test["date"].dt.to_period("W") == wk]
        as_of = wk_matches["date"].min()
        model = fit(d, as_of, xi=xi, goals_cols=("th", "ta"))
        if model is None:
            continue
        for _, r in wk_matches.iterrows():
            lam = model.lambdas(r["home"], r["away"])
            if lam is None:
                continue
            m = markets(model.predict(r["home"], r["away"], lam))
            row = {"league": league, "date": r["date"].strftime("%Y-%m-%d"), "home": r["home"],
                   "away": r["away"], "gh": int(r["gh"]), "ga": int(r["ga"]),
                   "lh": lam[0], "la": lam[1]}
            row.update({f"p_{k}": v for k, v in m.items()})
            # kursy przedmeczowe; gdy brak (Ekstraklasa) – kursy zamknięcia
            oh, od, oa = r.get("odds_h"), r.get("odds_d"), r.get("odds_a")
            if pd.isna(oh):
                oh, od, oa = r.get("close_h"), r.get("close_d"), r.get("close_a")
                r = r.copy()
                r["odds_h"], r["odds_d"], r["odds_a"] = oh, od, oa
            mh, md, ma = novig(oh, od, oa)
            mo, mu = novig(r.get("odds_o25"), r.get("odds_u25"))
            row.update({"m_1": mh, "m_X": md, "m_2": ma, "m_Over_2.5": mo, "m_Under_2.5": mu,
                        "odds_1": r.get("odds_h"), "odds_X": r.get("odds_d"), "odds_2": r.get("odds_a"),
                        "odds_Over_2.5": r.get("odds_o25"), "odds_Under_2.5": r.get("odds_u25")})
            rows.append(row)
    return rows


def logloss_1x2(rows: pd.DataFrame, w: float | None = None) -> float:
    eps = 1e-9
    ll = []
    for _, r in rows.iterrows():
        res = "1" if r["gh"] > r["ga"] else ("X" if r["gh"] == r["ga"] else "2")
        p = r[f"p_{res}"]
        if w is not None:
            if pd.isna(r["m_1"]):
                continue
            p = w * p + (1 - w) * r[f"m_{res}"]
        ll.append(-math.log(max(p, eps)))
    return float(np.mean(ll)) if ll else float("inf")


def blended(r: pd.Series, market: str, w: float) -> float:
    p = r[f"p_{market}"]
    # rynki pochodne 1X/X2/12 mieszamy przez składowe 1X2
    comp = {"1X": ("1", "X"), "X2": ("X", "2"), "12": ("1", "2")}
    if market in ("1", "X", "2", "Over_2.5", "Under_2.5"):
        m = r.get(f"m_{market}")
        if m is not None and not pd.isna(m):
            return w * p + (1 - w) * m
    if market in comp and not pd.isna(r.get("m_1")):
        a, b = comp[market]
        return w * p + (1 - w) * (r[f"m_{a}"] + r[f"m_{b}"])
    return p


def calibration(preds: pd.DataFrame, blend: dict) -> dict:
    """Tabela: grupa rynku -> lista przedziałów {lo, hi, n, mean_p, hit}."""
    recs = []
    for _, r in preds.iterrows():
        w = blend.get(r["league"], 1.0)
        for mk in PICK_MARKETS:
            p = blended(r, mk, w)
            if p < 0.5:
                continue
            recs.append((MARKET_GROUP[mk], p, settle(mk, r["gh"], r["ga"])))
    cal = {}
    rec = pd.DataFrame(recs, columns=["group", "p", "hit"])
    edges = np.arange(0.5, 1.0001, 0.05)
    for g, part in rec.groupby("group"):
        bins = []
        for lo, hi in zip(edges[:-1], edges[1:]):
            s = part[(part["p"] >= lo) & (part["p"] < hi)]
            if len(s):
                bins.append({"lo": round(lo, 2), "hi": round(hi, 2), "n": int(len(s)),
                             "mean_p": round(float(s["p"].mean()), 4),
                             "hit": round(float(s["hit"].mean()), 4)})
        cal[g] = bins
    return cal


def calibrate(p: float, group: str, cal: dict, k: float = 50.0) -> float:
    for b in cal.get(group, []):
        if b["lo"] <= p < b["hi"]:
            wgt = b["n"] / (b["n"] + k)
            return (1 - wgt) * p + wgt * (p + (b["hit"] - b["mean_p"]))
    return p


def est_odds(r: pd.Series, mk: str, p_cal: float) -> tuple[float, bool]:
    o = r.get(f"odds_{mk}")
    if o is not None and not pd.isna(o) and o > 1:
        return float(o), False
    return 1 / (p_cal * (1 + MARGIN)), True


def strategy(preds: pd.DataFrame, blend: dict, cal: dict) -> dict:
    """Najpewniejszy typ na mecz (jeden), dla różnych progów."""
    picks = []
    for _, r in preds.iterrows():
        w = blend.get(r["league"], 1.0)
        best = None
        for mk in PICK_MARKETS:
            p = calibrate(blended(r, mk, w), MARKET_GROUP[mk], cal)
            odds, est = est_odds(r, mk, p)
            if odds < MIN_ODDS:
                continue
            if best is None or p > best[1]:
                best = (mk, p, odds, est)
        if best:
            picks.append({"league": r["league"], "date": r["date"], "market": best[0], "p": best[1],
                          "odds": best[2], "est": best[3], "hit": settle(best[0], r["gh"], r["ga"])})
    pk = pd.DataFrame(picks)
    out = {}
    for t in THRESHOLDS:
        s = pk[pk["p"] >= t] if not pk.empty else pk
        if s.empty:
            continue
        roi = float(np.mean(np.where(s["hit"], s["odds"] - 1, -1)))
        out[str(t)] = {"n": int(len(s)), "hit": round(float(s["hit"].mean()), 4),
                       "avg_odds": round(float(s["odds"].mean()), 3), "roi_est": round(roi, 4),
                       "by_market": s.groupby("market")["hit"].agg(["count", "mean"]).round(3)
                       .rename(columns={"count": "n", "mean": "hit"}).to_dict("index")}
    return out


def stats_backtest(df: pd.DataFrame, start: pd.Timestamp) -> dict:
    df = add_cards(df)
    test = df[df["date"] >= start]
    recs = []
    lines = {"shots": 2.5, "sot": 1.5}
    for _, r in test.iterrows():
        for stat, back in lines.items():
            e = team_expect(df[df["league"] == r["league"]], r["date"], r["home"], r["away"], stat)
            if e is None:
                continue
            hcol, acol = ("hs", "as") if stat == "shots" else ("hst", "ast")
            for side, mean, col in (("H", e[0], hcol), ("A", e[1], acol)):
                if pd.isna(r[col]):
                    continue
                line = math.floor(mean) - back
                if line < 0.5:
                    continue
                p = prob_over(mean, line, stat)
                recs.append((stat, p, r[col] > line))
        e = team_expect(df[df["league"] == r["league"]], r["date"], r["home"], r["away"], "cards")
        if e is not None and not pd.isna(r["cards_h"]):
            tot = e[0] + e[1]
            line = math.floor(tot) - 1.5
            if line >= 0.5:
                recs.append(("cards_total", prob_over(tot, line, "cards"), (r["cards_h"] + r["cards_a"]) > line))
    rec = pd.DataFrame(recs, columns=["stat", "p", "hit"])
    out = {}
    for s, part in rec.groupby("stat"):
        out[s] = {"n": int(len(part)), "mean_p": round(float(part["p"].mean()), 4),
                  "hit": round(float(part["hit"].mean()), 4)}
    return out


def main() -> None:
    REPORTS.mkdir(exist_ok=True)
    df = load_matches()
    today = df["date"].max() + pd.Timedelta(days=1)
    start = today - pd.Timedelta(days=TEST_DAYS)
    leagues = sorted(df["league"].unique())
    params = {"updated": pd.Timestamp.today().strftime("%Y-%m-%d"), "test_from": start.strftime("%Y-%m-%d"),
              "xi": {}, "xg_weight": {}, "blend": {}, "logloss": {}}
    all_rows = []
    for lg in leagues:
        has_xg = df[(df["league"] == lg) & df["xg_h"].notna()].shape[0] > 200
        xgw = 0.5 if has_xg else 0.0
        dft = model_targets(df, xg_weight=xgw)
        best = None
        for xi in XI_GRID:
            rows = pd.DataFrame(walk_forward(dft, lg, xi, start))
            if rows.empty:
                continue
            ll = logloss_1x2(rows)
            print(f"{lg} xi={xi}: n={len(rows)} logloss={ll:.4f}", flush=True)
            if best is None or ll < best[1]:
                best = (xi, ll, rows)
        if best is None:
            continue
        xi, ll, rows = best
        if rows["m_1"].notna().sum() >= 50:
            wbest = min(BLEND_GRID, key=lambda w: logloss_1x2(rows, w))
        else:
            wbest = 1.0  # brak kursów – sam model
        params["xi"][lg] = xi
        params["xg_weight"][lg] = xgw
        params["blend"][lg] = wbest
        params["logloss"][lg] = {"model": round(ll, 4), "blend": round(logloss_1x2(rows, wbest), 4),
                                 "market": round(logloss_1x2(rows, 0.0), 4), "n": int(len(rows))}
        all_rows.append(rows)
    if not all_rows:
        print("Brak danych do testu.")
        sys.exit(1)
    preds = pd.concat(all_rows, ignore_index=True)
    preds.round(4).to_csv(REPORTS / "backtest_preds.csv", index=False)
    # uczciwy test: kalibracja z pierwszej połowy okna, strategia oceniana na drugiej
    preds = preds.sort_values("date").reset_index(drop=True)
    half = len(preds) // 2
    cal_first = calibration(preds.iloc[:half], params["blend"])
    strat = strategy(preds.iloc[half:], params["blend"], cal_first)
    cal = calibration(preds, params["blend"])  # do prognoz na żywo – całe okno
    stats = stats_backtest(df, start)
    # wybór progu: najwyższa trafność przy avg_odds >= MIN_AVG_ODDS i n >= 150
    ok = {t: v for t, v in strat.items() if v["avg_odds"] >= MIN_AVG_ODDS and v["n"] >= 150}
    params["threshold"] = float(max(ok, key=lambda t: ok[t]["hit"])) if ok else 0.70
    params["min_odds"] = MIN_ODDS
    params["calibration"] = cal
    params["strategy"] = strat
    params["stats_backtest"] = stats
    (REPORTS / "params.json").write_text(json.dumps(params, indent=1, ensure_ascii=False))
    write_report(params)
    print("Zapisano reports/params.json i reports/backtest.md")


def write_report(p: dict) -> None:
    L = [f"# Test na historii – {p['updated']}", "",
         f"Okno testowe: od {p['test_from']} (model dopasowywany co tydzień tylko na wcześniejszych meczach).", "",
         "## Trafność strategii „najpewniejszy typ meczu”", "",
         "| Próg szansy | Typów | Trafność | Średni kurs | ROI (szac.) |", "|---|---|---|---|---|"]
    for t, v in p["strategy"].items():
        L.append(f"| {float(t):.0%} | {v['n']} | {v['hit']:.1%} | {v['avg_odds']:.2f} | {v['roi_est']:+.1%} |")
    L += ["", f"Wybrany próg: **{p['threshold']:.0%}** (najwyższa trafność przy średnim kursie ≥ {MIN_AVG_ODDS}).", "",
          "## Dokładność 1X2 per liga (log-loss, niżej = lepiej)", "",
          "| Liga | Mecze | Model | Model+rynek | Sam rynek | xi | Waga modelu |", "|---|---|---|---|---|---|---|"]
    for lg, v in p["logloss"].items():
        L.append(f"| {lg} | {v['n']} | {v['model']} | {v['blend']} | {v['market']} | {p['xi'][lg]} | {p['blend'][lg]} |")
    L += ["", "## Rynki statystyczne (linia 2–3 poniżej oczekiwanej wartości)", "",
          "| Rynek | Typów | Śr. szansa | Trafność |", "|---|---|---|---|"]
    for s, v in p["stats_backtest"].items():
        L.append(f"| {s} | {v['n']} | {v['mean_p']:.1%} | {v['hit']:.1%} |")
    (REPORTS / "backtest.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
