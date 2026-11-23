# Test na historii – 2026-11-23

Okno testowe: od 2025-11-09 (model dopasowywany co tydzień tylko na wcześniejszych meczach).

## Trafność strategii „najpewniejszy typ meczu”

| Próg szansy | Typów | Trafność | Średni kurs | ROI (szac.) |
|---|---|---|---|---|
| 60% | 1443 | 76.3% | 1.24 | -5.4% |
| 65% | 1442 | 76.3% | 1.24 | -5.5% |
| 70% | 1397 | 76.9% | 1.24 | -5.0% |
| 75% | 1144 | 77.6% | 1.23 | -4.9% |
| 80% | 26 | 80.8% | 1.22 | -1.7% |

Wybrany próg: **70%** (najwyższa trafność przy średnim kursie ≥ 1.25).

## Dokładność 1X2 per liga (log-loss, niżej = lepiej)

| Liga | Mecze | Model | Model+rynek | Sam rynek | xi | Waga modelu |
|---|---|---|---|---|---|---|
| Bundesliga | 298 | 0.9914 | 0.9608 | 0.9608 | 0.001 | 0.0 |
| Championship | 549 | 1.071 | 1.0276 | 1.0276 | 0.003 | 0.0 |
| EPL | 373 | 1.0522 | 1.0249 | 1.0251 | 0.003 | 0.1 |
| Ekstraklasa | 302 | 1.0606 | inf | inf | 0.001 | 1.0 |
| LaLiga | 381 | 0.9681 | 0.9569 | 0.9569 | 0.001 | 0.0 |
| LigaPortugal | 309 | 0.9302 | 0.917 | 0.9177 | 0.003 | 0.2 |
| Ligue1 | 292 | 0.9935 | 0.9772 | 0.9772 | 0.001 | 0.0 |
| SerieA | 385 | 0.9562 | 0.9473 | 0.9474 | 0.001 | 0.1 |

## Rynki statystyczne (linia 2–3 poniżej oczekiwanej wartości)

| Rynek | Typów | Śr. szansa | Trafność |
|---|---|---|---|
| cards_total | 2527 | 81.5% | 81.2% |
| shots | 5054 | 75.4% | 74.1% |
| sot | 5038 | 80.1% | 81.2% |
