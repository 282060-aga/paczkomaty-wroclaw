# paczkomaty-wroclaw

Baza danych przestrzennych i mini-API paczkomatów InPost we Wrocławiu z analizą ich dostępności pieszej. Sprawdzamy, które osiedla nie mają paczkomatu w zasięgu 300 m.

**Problem:** paczkomat w pobliżu domu to dziś podstawowa usługa, ale nie wszędzie jest blisko. Chcieliśmy sprawdzić, które części miasta są słabo obsłużone, czyli gdzie mieszkańcy mają do najbliższego paczkomatu więcej niż ok. 300 m (kilka minut pieszo).

**Cel:** zbudować bazę przestrzenną punktów InPost, policzyć dostępność dla każdego osiedla w QGIS i udostępnić dane oraz zapytania (np. najbliższy paczkomat) przez proste API.

Projekt ma cztery części: dane i baza SpatiaLite, analiza w QGIS, API w FastAPI oraz Docker, testy i CI.

## Dane

- **Punkty InPost** – pobrane z API InPost ShipX skryptem `pobieranie.py` (655 punktów: 589 paczkomatów i 66 PaczkoPunktów `POP-` w sklepach).
- **Granice osiedli** – 48 osiedli Wrocławia.

Wszystko jest w bazie `paczkomaty.sqlite` (SpatiaLite, układ PUWG 1992 / EPSG:2180). API przyjmuje i zwraca współrzędne w WGS84.

Najważniejsze pliki:

| Plik | Opis |
|---|---|
| `paczkomaty.sqlite` | baza z warstwami `paczkomaty` i `osiedla` |
| `paczkomaty_projekt.qgz` | projekt QGIS z warstwami i mapami |
| `*.gpkg` | warstwy wynikowe analizy (bufory 300 m, pokrycie osiedli, obszary poza zasięgiem) |
| `statystyki_osiedla.csv` | wyniki dla 48 osiedli |
| `src/paczkomaty_api/` | kod API |
| `tests/` | testy pytest |

## Uruchomienie

Wymagania: Python 3.11 lub nowszy (biblioteki z wersjami są w `requirements.txt`) albo Docker. Do otwarcia analizy potrzebny jest QGIS.

Lokalnie:

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn paczkomaty_api.main:app --app-dir src --reload
```

W Dockerze:

```bash
docker compose up --build
```

W obu przypadkach API działa pod http://127.0.0.1:8000, a dokumentacja Swagger pod http://127.0.0.1:8000/docs.

## Endpointy

| Endpoint | Opis |
|---|---|
| `GET /paczkomaty` | lista punktów (GeoJSON), filtry `typ`, `osiedle`, `calodobowe` |
| `GET /paczkomaty/{nazwa}` | jeden punkt, np. `WRO03B` |
| `GET /najblizszy?lat=&lon=` | najbliższe paczkomaty od punktu, z odległością w metrach |
| `GET /w-promieniu?lat=&lon=&promien=` | paczkomaty w promieniu (domyślnie 300 m) |
| `GET /osiedla` | statystyki osiedli, sortowanie `?sortuj=pokrycie` |
| `GET /osiedla/{nazwa}` | statystyki jednego osiedla |
| `GET /osiedla/geojson` | granice osiedli ze statystykami |
| `GET /statystyki` | podsumowanie dla całego miasta |
| `GET /zdrowie` | sprawdzenie, czy API działa |

Przykład:

```bash
curl "http://127.0.0.1:8000/najblizszy?lat=51.1099&lon=17.0326&liczba=3"
```

Szczegóły w [docs/API.md](docs/API.md).

## Analiza w QGIS

Wokół 589 paczkomatów (bez PaczkoPunktów) wyznaczyliśmy bufory 300 m, scaliliśmy je i policzyliśmy, jaka część powierzchni każdego osiedla jest w zasięgu.

![Pokrycie osiedli strefą 300 m](mapa1_pokrycie.png)

Główne wyniki:

- strefa 300 m obejmuje ok. 30% powierzchni Wrocławia,
- Bieńkowice to jedyne osiedle bez paczkomatu w zasięgu 300 m,
- najlepiej obsłużone są osiedla centralne (Powstańców Śląskich 96%, Huby 92%).

Pełne wyniki są w `statystyki_osiedla.csv`. Bufor liczony jest w linii prostej, więc rzeczywisty zasięg pieszy jest trochę mniejszy.

## Testy

```bash
pytest
```

Testy sprawdzają odczyt bazy, zapytania przestrzenne, zgodność wyników API z analizą QGIS i wszystkie endpointy. GitHub Actions uruchamia je automatycznie przy każdym pushu i pull requeście, a także buduje obraz Dockera.

Tablica zadań (Kanban): https://github.com/users/keozyna/projects/2
Harmonogram (wykres Gantta):[docs/harmonogram-gantt.xlsx](docs/harmonogram-gantt.xlsx)
