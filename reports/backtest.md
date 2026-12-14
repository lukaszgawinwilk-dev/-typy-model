# Test na historii – 2026-12-14

Okno testowe: od 2025-12-10 (model dopasowywany co tydzień tylko na wcześniejszych meczach).

## Trafność strategii „najpewniejszy typ meczu”

| Próg szansy | Typów | Trafność | Średni kurs | ROI (szac.) |
|---|---|---|---|---|
| 60% | 1430 | 75.5% | 1.24 | -6.2% |
| 65% | 1428 | 75.6% | 1.24 | -6.2% |
| 70% | 1380 | 76.3% | 1.24 | -5.5% |
| 75% | 1106 | 76.8% | 1.22 | -6.0% |
| 80% | 22 | 77.3% | 1.21 | -6.3% |

Wybrany próg: **70%** (najwyższa trafność przy średnim kursie ≥ 1.25).

## Dokładność 1X2 per liga (log-loss, niżej = lepiej)

| Liga | Mecze | Model | Model+rynek | Sam rynek | xi | Waga modelu |
|---|---|---|---|---|---|---|
| Bundesliga | 295 | 1.0012 | 0.9714 | 0.9714 | 0.001 | 0.0 |
| Championship | 554 | 1.0767 | 1.0365 | 1.0365 | 0.003 | 0.0 |
| EPL | 368 | 1.059 | 1.0381 | 1.0397 | 0.003 | 0.3 |
| Ekstraklasa | 298 | 1.0467 | inf | inf | 0.001 | 1.0 |
| LaLiga | 377 | 0.9728 | 0.959 | 0.959 | 0.001 | 0.0 |
| LigaPortugal | 304 | 0.9305 | 0.9184 | 0.9194 | 0.003 | 0.3 |
| Ligue1 | 287 | 0.9918 | 0.9808 | 0.9808 | 0.001 | 0.0 |
| SerieA | 380 | 0.9485 | 0.94 | 0.9402 | 0.001 | 0.1 |

## Rynki statystyczne (linia 2–3 poniżej oczekiwanej wartości)

| Rynek | Typów | Śr. szansa | Trafność |
|---|---|---|---|
| cards_total | 2505 | 81.6% | 81.6% |
| shots | 5010 | 75.3% | 74.4% |
| sot | 4994 | 80.0% | 81.1% |
