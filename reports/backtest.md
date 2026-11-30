# Test na historii – 2026-11-30

Okno testowe: od 2025-11-26 (model dopasowywany co tydzień tylko na wcześniejszych meczach).

## Trafność strategii „najpewniejszy typ meczu”

| Próg szansy | Typów | Trafność | Średni kurs | ROI (szac.) |
|---|---|---|---|---|
| 60% | 1430 | 76.6% | 1.24 | -4.9% |
| 65% | 1429 | 76.6% | 1.24 | -4.9% |
| 70% | 1371 | 77.5% | 1.24 | -4.2% |
| 75% | 1125 | 78.5% | 1.23 | -3.9% |
| 80% | 24 | 79.2% | 1.22 | -3.6% |

Wybrany próg: **70%** (najwyższa trafność przy średnim kursie ≥ 1.25).

## Dokładność 1X2 per liga (log-loss, niżej = lepiej)

| Liga | Mecze | Model | Model+rynek | Sam rynek | xi | Waga modelu |
|---|---|---|---|---|---|---|
| Bundesliga | 295 | 1.0003 | 0.9669 | 0.9669 | 0.001 | 0.0 |
| Championship | 554 | 1.0688 | 1.0282 | 1.0282 | 0.003 | 0.0 |
| EPL | 368 | 1.0551 | 1.0288 | 1.0291 | 0.003 | 0.1 |
| Ekstraklasa | 299 | 1.0509 | inf | inf | 0.001 | 1.0 |
| LaLiga | 376 | 0.969 | 0.9567 | 0.9567 | 0.001 | 0.0 |
| LigaPortugal | 304 | 0.9258 | 0.9137 | 0.9147 | 0.003 | 0.3 |
| Ligue1 | 287 | 0.9997 | 0.983 | 0.983 | 0.001 | 0.0 |
| SerieA | 380 | 0.949 | 0.94 | 0.9401 | 0.001 | 0.1 |

## Rynki statystyczne (linia 2–3 poniżej oczekiwanej wartości)

| Rynek | Typów | Śr. szansa | Trafność |
|---|---|---|---|
| cards_total | 2504 | 81.5% | 81.1% |
| shots | 5008 | 75.4% | 74.0% |
| sot | 4992 | 80.1% | 81.0% |
