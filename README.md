# typy-model

Prywatny model do **symulacji typów piłkarskich na sucho** (bez prawdziwych pieniędzy).
Cel: jak najwyższa trafność typów; zakłady w Superbet stawia wyłącznie właściciel repozytorium.

## Jak to działa

Codziennie o 5:30 (czasu polskiego) akcja GitHub „Dane i prognozy”:

1. pobiera wyniki, statystyki (strzały, celne, faule, rożne, kartki), sędziów i kursy
   z [football-data.co.uk](https://www.football-data.co.uk) – ostatnie 5 sezonów:
   Premier League, Championship, LaLiga, Serie A, Bundesliga, Ligue 1, Liga Portugal, Ekstraklasa (wynik + kursy),
2. próbuje pobrać xG z Understat (5 czołowych lig),
3. w poniedziałki: **test na historii** (walk-forward, ostatnie 365 dni) i nauka parametrów
   → `reports/params.json`, `reports/backtest.md`,
4. prognozy na najbliższe 3 dni → `data/predictions/latest.json`.

Zadanie Claude „Symulacja typów (na sucho)” (7:41) czyta prognozy, symuluje kupony,
rozlicza je i uczy się na błędach (baza w artefakcie Claude).

## Model

- **Dixon-Coles** z wagą czasową (`xi`), cel = mieszanka goli i xG,
- mieszanie z rynkiem (kursy przedmeczowe bez marży) – waga uczona per liga,
- **kalibracja**: prognozowana szansa → faktyczna trafność z testu na historii,
- rynki: 1X2, podwójna szansa, over/under 1.5/2.5/3.5, gole drużyny, statystyki (strzały, celne, kartki).

## Ręczne uruchomienie

Zakładka **Actions** → „Dane i prognozy” → **Run workflow** (opcja „Uruchom test na historii”).
