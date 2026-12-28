# Test na historii – 2026-12-28

Okno testowe: od 2025-12-23 (model dopasowywany co tydzień tylko na wcześniejszych meczach).

## Trafność strategii „najpewniejszy typ meczu”

| Próg szansy | Typów | Trafność | Średni kurs | ROI (szac.) |
|---|---|---|---|---|
| 60% | 1435 | 77.7% | 1.24 | -3.5% |
| 65% | 1434 | 77.8% | 1.24 | -3.4% |
| 70% | 1389 | 78.3% | 1.24 | -3.0% |
| 75% | 1144 | 78.7% | 1.23 | -3.5% |

Wybrany próg: **70%** (najwyższa trafność przy średnim kursie ≥ 1.25).

## Dokładność 1X2 per liga (log-loss, niżej = lepiej)

| Liga | Mecze | Model | Model+rynek | Sam rynek | xi | Waga modelu |
|---|---|---|---|---|---|---|
| Bundesliga | 295 | 1.0019 | 0.9619 | 0.9619 | 0.001 | 0.0 |
| Championship | 550 | 1.0791 | 1.0366 | 1.0366 | 0.003 | 0.0 |
| EPL | 368 | 1.0604 | 1.0407 | 1.0432 | 0.003 | 0.3 |
| Ekstraklasa | 306 | 1.0393 | inf | inf | 0.001 | 1.0 |
| LaLiga | 378 | 0.9709 | 0.9546 | 0.9546 | 0.001 | 0.0 |
| LigaPortugal | 305 | 0.9346 | 0.9181 | 0.9182 | 0.003 | 0.1 |
| Ligue1 | 287 | 1.0039 | 0.9933 | 0.9933 | 0.001 | 0.0 |
| SerieA | 384 | 0.9522 | 0.9472 | 0.9485 | 0.0019 | 0.3 |

## Rynki statystyczne (linia 2–3 poniżej oczekiwanej wartości)

| Rynek | Typów | Śr. szansa | Trafność |
|---|---|---|---|
| cards_total | 2507 | 81.6% | 81.9% |
| shots | 5014 | 75.3% | 74.6% |
| sot | 5000 | 80.0% | 81.4% |
