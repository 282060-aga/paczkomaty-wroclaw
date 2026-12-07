# Paczkomaty InPost we Wrocławiu

[![Testy](https://github.com/282060-aga/paczkomaty-wroclaw/actions/workflows/testy.yml/badge.svg)](https://github.com/282060-aga/paczkomaty-wroclaw/actions/workflows/testy.yml)

Baza danych przestrzennych i mini-API paczkomatów InPost we Wrocławiu z analizą
ich dostępności pieszej. Sprawdzamy, które osiedla Wrocławia nie mają paczkomatu
w zasięgu 300 m dojścia.

Projekt składa się z czterech części:

1. **Dane i baza** – pobranie punktów InPost z API i zapisanie ich razem z granicami
   osiedli w bazie SpatiaLite (`paczkomaty.sqlite`).
2. **Analiza w QGIS** – strefy dojścia 300 m, statystyki osiedli i mapy.
3. **Mini-API (FastAPI)** – dane i zapytania przestrzenne dostępne przez HTTP.
4. **DevOps i dokumentacja** – Docker, automatyczne testy (GitHub Actions), ten plik.

## Spis treści

- [Struktura repozytorium](#struktura-repozytorium)
- [Źródła danych](#źródła-danych)
- [Uruchomienie lokalne](#uruchomienie-lokalne)
- [Uruchomienie w Dockerze](#uruchomienie-w-dockerze)
- [Endpointy API](#endpointy-api)
- [Testy i CI](#testy-i-ci)
- [Analiza dostępności w QGIS](#analiza-dostępności-w-qgis-strefy-300-m)
- [Wyniki](#wyniki)
- [Ograniczenia](#ograniczenia)

## Struktura repozytorium

| Plik / katalog | Opis |
|---|---|
| `pobieranie.py` | skrypt pobierający punkty InPost we Wrocławiu z API ShipX |
| `inpost_wroclaw.csv` | pobrane punkty InPost (655 wierszy) |
| `paczkomaty.sqlite` | baza SpatiaLite (EPSG:2180): warstwy `osiedla` (48 osiedli) i `paczkomaty` (655 punktów) |
| `paczkomaty_projekt.qgz` | projekt QGIS z wszystkimi warstwami i trzema wydrukami map |
| `*.gpkg` | warstwy wynikowe analizy QGIS (opis niżej) |
| `statystyki_osiedla.csv` | tabela wyników dla 48 osiedli (UTF-8) |
| `mapa*.png` | mapy wyeksportowane z QGIS |
| `src/paczkomaty_api/` | kod mini-API (FastAPI) |
| `tests/` | testy automatyczne (pytest) |
| `docs/API.md` | szczegółowy opis API |
| `Dockerfile`, `docker-compose.yml` | uruchomienie API w kontenerze |
| `.github/workflows/testy.yml` | CI: testy przy każdym pushu i pull requeście |

## Źródła danych

- **Punkty InPost** – publiczne API InPost ShipX
  (`https://api-shipx-pl.easypack24.net/v1/points?city=Wrocław`), pobrane skryptem
  `pobieranie.py`. Punkty o nazwach zaczynających się od `POP-` to PaczkoPunkty
  w sklepach (typ `punkt`, 66 szt.), pozostałe to paczkomaty (typ `paczkomat`, 589 szt.).
- **Granice osiedli** – 48 osiedli Wrocławia z portalu Otwarte Dane Wrocław
  (warstwa granic osiedli), zapisane w tabeli `osiedla`.
- Układ współrzędnych bazy: **PUWG 1992 (EPSG:2180)**, jednostki w metrach.
  API przyjmuje i zwraca współrzędne w **WGS84 (EPSG:4326)**.

## Uruchomienie lokalne

Potrzebny jest Python 3.11 lub nowszy (testowane na 3.13).

```bash
git clone https://github.com/282060-aga/paczkomaty-wroclaw.git
cd paczkomaty-wroclaw

python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # Linux / macOS

pip install -r requirements.txt
uvicorn paczkomaty_api.main:app --app-dir src --reload
```

Następnie otwórz w przeglądarce:

- http://127.0.0.1:8000/docs – interaktywna dokumentacja (Swagger), można tam
  wywoływać endpointy bez pisania kodu,
- http://127.0.0.1:8000/zdrowie – szybkie sprawdzenie, czy API działa.

Ścieżkę do bazy można zmienić zmienną środowiskową `PACZKOMATY_DB`
(domyślnie `paczkomaty.sqlite` w katalogu głównym repozytorium).

## Uruchomienie w Dockerze

Potrzebny jest zainstalowany [Docker Desktop](https://www.docker.com/products/docker-desktop/)
(Windows / macOS) albo Docker Engine (Linux).

```bash
docker compose up --build
```

API będzie dostępne pod tym samym adresem: http://127.0.0.1:8000/docs.
Zatrzymanie: `Ctrl+C` (albo `docker compose down`, jeśli uruchomiono z `-d`).

Inne przydatne polecenia:

```bash
docker compose up --build -d        # uruchomienie w tle
docker compose logs -f              # podgląd logów
docker compose run --rm api pytest  # testy wewnątrz kontenera
docker compose down                 # zatrzymanie i usunięcie kontenera
```

Bez docker compose:

```bash
docker build -t paczkomaty-api .
docker run --rm -p 8000:8000 paczkomaty-api
```

Obraz zawiera tylko to, czego potrzebuje API (kod, bazę `paczkomaty.sqlite`
i testy). Pliki QGIS i mapy są pomijane (`.dockerignore`). Docker sam sprawdza
co 30 s endpoint `/zdrowie`, więc w `docker ps` widać status `healthy`.

## Endpointy API

| Metoda i adres | Opis | Format |
|---|---|---|
| `GET /` | informacje o API i lista endpointów | JSON |
| `GET /zdrowie` | czy API działa i ma wczytane dane | JSON |
| `GET /paczkomaty` | lista punktów; filtry `typ` (`paczkomat`/`punkt`), `osiedle`, `calodobowe` | GeoJSON |
| `GET /paczkomaty/{nazwa}` | jeden punkt, np. `/paczkomaty/WRO03B` | GeoJSON |
| `GET /najblizszy?lat=&lon=&liczba=` | najbliższe paczkomaty z odległością w metrach i osiedlem punktu | GeoJSON |
| `GET /w-promieniu?lat=&lon=&promien=` | paczkomaty w promieniu (domyślnie 300 m) | GeoJSON |
| `GET /osiedla?sortuj=` | statystyki 48 osiedli (`nazwa`, `pokrycie`, `liczba`, `gestosc`) | JSON |
| `GET /osiedla/{nazwa}` | statystyki jednego osiedla, np. `/osiedla/Huby` | JSON |
| `GET /osiedla/geojson` | granice osiedli ze statystykami, do pobrania lub do QGIS | GeoJSON |
| `GET /statystyki` | podsumowanie dla całego Wrocławia | JSON |

### Przykłady

Najbliższe 3 paczkomaty od Rynku:

```bash
curl "http://127.0.0.1:8000/najblizszy?lat=51.1099&lon=17.0326&liczba=3"
```

Fragment odpowiedzi:

```json
{
  "type": "FeatureCollection",
  "zapytanie": {"lat": 51.1099, "lon": 17.0326, "osiedle": "Stare Miasto"},
  "features": [
    {
      "type": "Feature",
      "id": "WRO26H",
      "geometry": {"type": "Point", "coordinates": [17.03298, 51.11328]},
      "properties": {
        "nazwa": "WRO26H",
        "typ": "paczkomat",
        "adres": "Uniwersytecka 19, 50-145 Wrocław",
        "odleglosc_m": 376.8,
        "w_zasiegu_300m": false
      }
    }
  ]
}
```

Inne przykłady:

```bash
curl "http://127.0.0.1:8000/osiedla?sortuj=pokrycie"
curl "http://127.0.0.1:8000/statystyki"
curl "http://127.0.0.1:8000/paczkomaty?typ=paczkomat" -o paczkomaty.geojson
```

Plik `paczkomaty.geojson` można przeciągnąć prosto do QGIS.
Więcej szczegółów (jak API liczy statystyki): [docs/API.md](docs/API.md).

## Testy i CI

```bash
pytest
```

Testy (44) są w katalogu `tests/`:

- `test_baza.py` – odczyt bazy SpatiaLite i poprawność geometrii,
- `test_analiza.py` – zapytania przestrzenne i zgodność wyników z analizą QGIS
  (`statystyki_osiedla.csv`),
- `test_api.py` – wszystkie endpointy API, w tym błędne zapytania (kody 404 i 422).

**GitHub Actions** (`.github/workflows/testy.yml`) uruchamia się przy każdym
pushu do `main` i przy każdym pull requeście:

1. instaluje zależności i uruchamia `pytest`,
2. buduje obraz Dockera, uruchamia w nim testy i sprawdza, czy API odpowiada
   na `/zdrowie`.

Wynik widać w zakładce **Actions** na GitHubie i w znaczku na górze tego pliku.

## Analiza dostępności w QGIS (strefy 300 m)

Celem analizy było sprawdzenie, które osiedla Wrocławia nie mają paczkomatu InPost
w zasięgu 300 m dojścia.

### Dane analizy

| Plik | Opis |
|---|---|
| `paczkomaty.sqlite` | baza SpatiaLite (EPSG:2180): warstwy osiedla (48 osiedli) i paczkomaty (655 punktów InPost) |
| `paczkomaty_projekt.qgz` | projekt QGIS z wszystkimi warstwami i trzema wydrukami map |
| `bufor_300m.gpkg` | strefa 300 m wokół paczkomatów (bufory scalone) |
| `strefa_300m_miasto.gpkg` | ta sama strefa przycięta do granic miasta (do prezentacji na mapie) |
| `osiedla_statystyki.gpkg` | osiedla z liczbą paczkomatów |
| `osiedla_pokrycie.gpkg` | osiedla z liczbą paczkomatów i % powierzchni w zasięgu 300 m |
| `poza_zasiegiem.gpkg` | obszary osiedli bez paczkomatu w promieniu 300 m |
| `statystyki_osiedla.csv` | tabela wyników dla 48 osiedli (UTF-8) |

Aby otworzyć analizę: pobierz repozytorium i otwórz `paczkomaty_projekt.qgz`
w QGIS (ścieżki do warstw są względne).

### Metoda

1. Wczytanie warstw osiedla i paczkomaty z bazy SpatiaLite (układ PUWG 1992,
   EPSG:2180, jednostki w metrach).
2. Filtr `"typ" = 'paczkomat'`: analizą objęto 589 paczkomatów, bez 66 PaczkoPunktów
   (punkty `POP-` w sklepach).
3. Bufor 300 m wokół każdego paczkomatu, z agregacją (scaleniem) nakładających się stref.
4. Policz punkty w poligonie: liczba paczkomatów w każdym osiedlu (`NUMPOINTS`).
5. Analiza nakładania się: powierzchnia (`bufor_300m_area`, m²) i odsetek powierzchni
   osiedla w zasięgu 300 m (`bufor_300m_pc`, %).
6. Różnica: osiedla minus strefa 300 m, czyli obszary poza zasięgiem.
7. Mapa ciepła (promień 500 m) do pokazania zagęszczenia paczkomatów.

3 paczkomaty leżą tuż za granicą miasta. Pozostawiono je w analizie, bo obsługują
mieszkańców osiedli przygranicznych (wpływ na wynik: 30,34% zamiast 30,33%).

API liczy statystyki tą samą metodą, a testy sprawdzają, że wyniki zgadzają się
z tabelą z QGIS.

### Mapy

**Pokrycie osiedli strefą 300 m**

![Pokrycie osiedli](mapa1_pokrycie.png)

**Zagęszczenie paczkomatów**

![Zagęszczenie paczkomatów](mapa2_zageszcznie.png)

**Obszary bez paczkomatu w zasięgu 300 m**

![Obszary poza zasięgiem](mapa3_bez_paczkomatu_300m.png)

## Wyniki

- Strefa 300 m obejmuje **30,3%** powierzchni Wrocławia (292,5 km²).
- **Bieńkowice** to jedyne osiedle bez żadnego paczkomatu w zasięgu 300 m (0%).
- Pokrycie poniżej 10% mają też: Świniary (3,1%), Osobowice - Rędzin (5,7%),
  Zacisze - Zalesie - Szczytniki (8,2%), Jerzmanowo - Jarnołtów - Strachowice - Osiniec (8,5%).
- Najlepiej obsłużone są osiedla centralne: Powstańców Śląskich (96,1%), Huby (91,5%),
  Przedmieście Świdnickie (90,7%), Nadodrze (86,7%).
- Największe zagęszczenie: Huby (9,7 paczkomatu/km²), Plac Grunwaldzki (9,0/km²),
  Powstańców Śląskich (8,4/km²).

| Pokrycie | Liczba osiedli |
|---|---|
| bardzo słabe (< 25%) | 12 |
| słabe (25–50%) | 20 |
| średnie (50–75%) | 8 |
| dobre (> 75%) | 8 |

Pełna tabela: [statystyki_osiedla.csv](statystyki_osiedla.csv)
(albo przez API: `GET /osiedla?sortuj=pokrycie`).

## Ograniczenia

- Bufor liczony jest w linii prostej. Rzeczywista droga piesza (ulice, rzeki, tory)
  jest dłuższa, więc faktyczny zasięg jest mniejszy. Dokładniejszym podejściem byłyby
  izochrony po sieci drogowej (np. wtyczka ORS Tools / QNEAT3).
- Odsetek liczony jest od całej powierzchni osiedla, także lasów, pól i terenów
  niezabudowanych. Dlatego osiedla peryferyjne (Leśnica, Osobowice, Świniary)
  wypadają gorzej, niż wynikałoby to z liczby mieszkańców bez dostępu.
- Wyniki zależą od kompletności danych pobranych z API InPost.
