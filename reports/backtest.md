# Test na historii – 2026-12-21

Okno testowe: od 2025-12-18 (model dopasowywany co tydzień tylko na wcześniejszych meczach).

## Trafność strategii „najpewniejszy typ meczu”

| Próg szansy | Typów | Trafność | Średni kurs | ROI (szac.) |
|---|---|---|---|---|
| 60% | 1433 | 76.8% | 1.25 | -4.5% |
| 65% | 1431 | 76.9% | 1.25 | -4.5% |
| 70% | 1375 | 77.4% | 1.24 | -4.2% |
| 75% | 1128 | 77.6% | 1.23 | -4.9% |
| 80% | 9 | 77.8% | 1.20 | -6.2% |

Wybrany próg: **70%** (najwyższa trafność przy średnim kursie ≥ 1.25).

## Dokładność 1X2 per liga (log-loss, niżej = lepiej)

| Liga | Mecze | Model | Model+rynek | Sam rynek | xi | Waga modelu |
|---|---|---|---|---|---|---|
| Bundesliga | 295 | 1.0045 | 0.9699 | 0.9699 | 0.001 | 0.0 |
| Championship | 550 | 1.0782 | 1.0353 | 1.0353 | 0.003 | 0.0 |
| EPL | 368 | 1.0604 | 1.042 | 1.045 | 0.003 | 0.3 |
| Ekstraklasa | 306 | 1.0393 | inf | inf | 0.001 | 1.0 |
| LaLiga | 378 | 0.9783 | 0.9618 | 0.9618 | 0.001 | 0.0 |
| LigaPortugal | 304 | 0.9386 | 0.9252 | 0.926 | 0.003 | 0.2 |
| Ligue1 | 287 | 1.0039 | 0.9933 | 0.9933 | 0.001 | 0.0 |
| SerieA | 380 | 0.9522 | 0.9464 | 0.9474 | 0.0019 | 0.3 |

## Rynki statystyczne (linia 2–3 poniżej oczekiwanej wartości)

| Rynek | Typów | Śr. szansa | Trafność |
|---|---|---|---|
| cards_total | 2502 | 81.6% | 81.8% |
| shots | 5004 | 75.3% | 74.4% |
| sot | 4990 | 80.0% | 81.1% |
