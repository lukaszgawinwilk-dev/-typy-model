# Test na historii – 2026-12-07

Okno testowe: od 2025-12-04 (model dopasowywany co tydzień tylko na wcześniejszych meczach).

## Trafność strategii „najpewniejszy typ meczu”

| Próg szansy | Typów | Trafność | Średni kurs | ROI (szac.) |
|---|---|---|---|---|
| 60% | 1427 | 76.5% | 1.25 | -4.9% |
| 65% | 1424 | 76.6% | 1.24 | -4.8% |
| 70% | 1364 | 77.3% | 1.24 | -4.4% |
| 75% | 1110 | 77.8% | 1.23 | -4.7% |
| 80% | 18 | 77.8% | 1.21 | -5.8% |

Wybrany próg: **70%** (najwyższa trafność przy średnim kursie ≥ 1.25).

## Dokładność 1X2 per liga (log-loss, niżej = lepiej)

| Liga | Mecze | Model | Model+rynek | Sam rynek | xi | Waga modelu |
|---|---|---|---|---|---|---|
| Bundesliga | 295 | 1.0042 | 0.9723 | 0.9723 | 0.001 | 0.0 |
| Championship | 548 | 1.0709 | 1.0305 | 1.0305 | 0.003 | 0.0 |
| EPL | 369 | 1.0581 | 1.0334 | 1.0339 | 0.003 | 0.1 |
| Ekstraklasa | 299 | 1.0483 | inf | inf | 0.001 | 1.0 |
| LaLiga | 376 | 0.9759 | 0.9615 | 0.9615 | 0.001 | 0.0 |
| LigaPortugal | 304 | 0.9317 | 0.9199 | 0.9211 | 0.003 | 0.3 |
| Ligue1 | 287 | 0.9925 | 0.9774 | 0.9774 | 0.001 | 0.0 |
| SerieA | 380 | 0.9454 | 0.9373 | 0.9376 | 0.0019 | 0.2 |

## Rynki statystyczne (linia 2–3 poniżej oczekiwanej wartości)

| Rynek | Typów | Śr. szansa | Trafność |
|---|---|---|---|
| cards_total | 2499 | 81.6% | 81.6% |
| shots | 4998 | 75.4% | 74.1% |
| sot | 4982 | 80.0% | 81.0% |
