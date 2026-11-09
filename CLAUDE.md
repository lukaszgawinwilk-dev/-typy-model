# Instrukcje dla Claude

- Projekt: symulacja typów piłkarskich NA SUCHO. Nigdy nie stawiaj prawdziwych zakładów i nie loguj się do bukmachera.
- Użytkownik pisze po polsku – odpowiadaj po polsku.
- Środowisko Claude nie ma dostępu sieciowego do football-data.co.uk / Understat / API kursów –
  dane pobiera wyłącznie akcja GitHub (`.github/workflows/daily.yml`). Claude czyta wyniki z repo
  (`data/predictions/latest.json`, `reports/params.json`, `reports/backtest.md`).
- Baza wyników symulacji: artefakt https://claude.ai/artifact/Uk2S9apuiEMEEC7TKZNFo6
  (kolekcje simTips, simBets, model/simStats, model/simLearning, model/stakingRules).
- Nazwy drużyn w repo są w pisowni football-data.co.uk (np. „Man United”, „Ath Madrid”) – przy łączeniu
  z bazą artefaktu dopasowuj nazwy rozsądnie.
- Zmiany modelu testuj na danych syntetycznych lokalnie, a decyzję o wdrożeniu opieraj na `reports/backtest.md`.
- Użytkownik pozwolił (9.11.2026) zapisywać poprawki modelu bezpośrednio na gałąź main tego repozytorium.
  Zadania zaplanowane (symulacja) tylko czytają repo – nie zapisują do niego.
