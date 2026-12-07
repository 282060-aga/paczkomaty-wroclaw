# Mini-API paczkomatów (FastAPI)

API udostępnia dane z bazy `paczkomaty.sqlite` i wykonuje zapytania przestrzenne:
szukanie najbliższego paczkomatu, paczkomatów w promieniu i statystyki osiedli.
Na wejściu i wyjściu współrzędne są w WGS84 (EPSG:4326), a obliczenia odbywają się
w PUWG 1992 (EPSG:2180), czyli w metrach.

## Uruchomienie

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn paczkomaty_api.main:app --app-dir src --reload
```

Dokumentacja interaktywna (Swagger): http://127.0.0.1:8000/docs

Ścieżkę do bazy można zmienić zmienną środowiskową `PACZKOMATY_DB`
(domyślnie `paczkomaty.sqlite` w katalogu głównym repozytorium).

## Endpointy

| Metoda i adres | Opis | Format |
|---|---|---|
| `GET /zdrowie` | czy API działa i ma wczytane dane | JSON |
| `GET /paczkomaty` | lista punktów; filtry `typ` (`paczkomat`/`punkt`), `osiedle`, `calodobowe` | GeoJSON |
| `GET /paczkomaty/{nazwa}` | jeden punkt, np. `/paczkomaty/WRO03B` | GeoJSON |
| `GET /najblizszy?lat=&lon=&liczba=` | najbliższe paczkomaty z odległością w metrach i osiedlem punktu | GeoJSON |
| `GET /w-promieniu?lat=&lon=&promien=` | paczkomaty w promieniu (domyślnie 300 m) | GeoJSON |
| `GET /osiedla?sortuj=` | statystyki 48 osiedli (`nazwa`, `pokrycie`, `liczba`, `gestosc`) | JSON |
| `GET /osiedla/{nazwa}` | statystyki jednego osiedla | JSON |
| `GET /osiedla/geojson` | granice osiedli ze statystykami, do pobrania lub do QGIS | GeoJSON |
| `GET /statystyki` | podsumowanie dla całego Wrocławia | JSON |

### Przykłady

```bash
curl "http://127.0.0.1:8000/najblizszy?lat=51.1099&lon=17.0326&liczba=3"
curl "http://127.0.0.1:8000/osiedla?sortuj=pokrycie"
curl "http://127.0.0.1:8000/paczkomaty?typ=paczkomat" -o paczkomaty.geojson
```

Plik `paczkomaty.geojson` można przeciągnąć prosto do QGIS.

## Jak to działa

- `baza.py` czyta tabele `paczkomaty` i `osiedla` i dekoduje geometrię SpatiaLite
  do obiektów shapely. Nie wymaga biblioteki `mod_spatialite`.
- `analiza.py` wykonuje zapytania przestrzenne: odległości, indeks STRtree,
  punkt w wielokącie, bufory 300 m i ich część wspólną z osiedlami.
- Statystyki osiedli liczy się tą samą metodą co analizę QGIS z etapu 2
  (bufor 300 m z 16 segmentami na ćwiartkę, tylko paczkomaty bez POP).
  Testy sprawdzają zgodność z `statystyki_osiedla.csv`: liczba paczkomatów zgadza się
  w każdym z 48 osiedli, pokrycie miasta wynosi 30,34%.
- Dane są wczytywane raz przy starcie serwera (ok. 0,2 s), więc zapytania są szybkie.

## Testy

```bash
pytest
```

Testy (44) są w katalogu `tests/`: odczyt bazy, zapytania przestrzenne, zgodność z QGIS
i wszystkie endpointy.

W Dockerze: `docker compose run --rm api pytest`. Uruchomienie API w Dockerze opisuje [README](../README.md#uruchomienie-w-dockerze).
