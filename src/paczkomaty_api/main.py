"""Mini-API paczkomatów InPost we Wrocławiu.

Uruchomienie (z katalogu głównego repozytorium):
    uvicorn paczkomaty_api.main:app --app-dir src --reload
Dokumentacja interaktywna: http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from . import __version__
from .analiza import AnalizaDostepnosci
from .baza import wczytaj_osiedla, wczytaj_paczkomaty
from .config import PROMIEN_DOJSCIA_M, SCIEZKA_BAZY
from .geojson import feature_osiedla, feature_paczkomatu, feature_z_odlegloscia, kolekcja
from .schematy import PodsumowanieMiasta, SortowanieOsiedli, StatystykiOsiedlaOdp, TypPunktu
from .uklady import punkt_wgs84_do_bazy

# Zakres układu PUWG 1992 (obszar Polski). Punkty spoza niego nie dają się
# poprawnie przeliczyć do EPSG:2180.
Szerokosc = Annotated[
    float, Query(ge=49.0, le=55.0, description="Szerokość geograficzna (WGS84)", examples=[51.1099])
]
Dlugosc = Annotated[
    float, Query(ge=14.0, le=24.2, description="Długość geograficzna (WGS84)", examples=[17.0326])
]

KLUCZE_SORTOWANIA = {
    SortowanieOsiedli.nazwa: (lambda s: s.nazwa, False),
    SortowanieOsiedli.pokrycie: (lambda s: s.pokrycie_300m_proc, True),
    SortowanieOsiedli.liczba: (lambda s: s.liczba_paczkomatow, True),
    SortowanieOsiedli.gestosc: (lambda s: s.gestosc_na_km2, True),
}


class GeoJSONResponse(JSONResponse):
    media_type = "application/geo+json"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Wczytuje bazę i liczy statystyki raz, przy starcie serwera."""
    app.state.analiza = AnalizaDostepnosci(
        wczytaj_paczkomaty(SCIEZKA_BAZY), wczytaj_osiedla(SCIEZKA_BAZY)
    )
    yield


app = FastAPI(
    title="Paczkomaty InPost – Wrocław",
    description=(
        "Baza i mini-API paczkomatów InPost we Wrocławiu z analizą dostępności "
        f"pieszej ({PROMIEN_DOJSCIA_M} m). Współrzędne w WGS84 (EPSG:4326)."
    ),
    version=__version__,
    lifespan=lifespan,
)


def pobierz_analize(request: Request) -> AnalizaDostepnosci:
    return request.app.state.analiza


Analiza = Annotated[AnalizaDostepnosci, Depends(pobierz_analize)]


def _typ(typ: TypPunktu | None) -> str | None:
    return typ.value if typ else None


# --- informacje ----------------------------------------------------------


@app.get("/", tags=["info"])
def strona_glowna():
    return {
        "nazwa": app.title,
        "wersja": __version__,
        "dokumentacja": "/docs",
        "endpointy": [
            "/paczkomaty", "/paczkomaty/{nazwa}", "/najblizszy", "/w-promieniu",
            "/osiedla", "/osiedla/geojson", "/osiedla/{nazwa}", "/statystyki",
        ],
    }


@app.get("/zdrowie", tags=["info"])
def zdrowie(analiza: Analiza):
    """Sprawdzenie, czy API działa i ma wczytane dane (np. dla Dockera)."""
    return {"status": "ok", "punkty": len(analiza.paczkomaty), "osiedla": len(analiza.osiedla)}


# --- paczkomaty ----------------------------------------------------------


@app.get("/paczkomaty", tags=["paczkomaty"], response_class=GeoJSONResponse)
def lista_paczkomatow(
    analiza: Analiza,
    typ: TypPunktu | None = None,
    osiedle: Annotated[str | None, Query(description="Nazwa osiedla, np. Huby")] = None,
    calodobowe: Annotated[bool, Query(description="Tylko punkty czynne 24/7")] = False,
):
    """Punkty InPost jako GeoJSON FeatureCollection (można otworzyć w QGIS)."""
    wynik = analiza.filtruj(typ=_typ(typ), osiedle=osiedle, tylko_calodobowe=calodobowe)
    return kolekcja([feature_paczkomatu(p) for p in wynik], liczba=len(wynik))


@app.get("/paczkomaty/{nazwa}", tags=["paczkomaty"], response_class=GeoJSONResponse)
def szczegoly_paczkomatu(nazwa: str, analiza: Analiza):
    """Jeden punkt InPost po nazwie, np. WRO03B."""
    paczkomat = analiza.znajdz(nazwa)
    if paczkomat is None:
        raise HTTPException(status_code=404, detail=f"Nie znaleziono punktu {nazwa}")
    return feature_paczkomatu(paczkomat)


# --- zapytania przestrzenne ------------------------------------------------


@app.get("/najblizszy", tags=["zapytania przestrzenne"], response_class=GeoJSONResponse)
def najblizszy_paczkomat(
    analiza: Analiza,
    lat: Szerokosc,
    lon: Dlugosc,
    liczba: Annotated[int, Query(ge=1, le=20, description="Ile najbliższych punktów zwrócić")] = 1,
    typ: TypPunktu | None = TypPunktu.paczkomat,
):
    """Najbliższe punkty InPost od podanego miejsca, z odległością w metrach."""
    punkt = punkt_wgs84_do_bazy(lon, lat)
    wyniki = analiza.najblizsze(punkt, liczba=liczba, typ=_typ(typ))
    osiedle = analiza.osiedle_dla_punktu(punkt)
    return kolekcja(
        [feature_z_odlegloscia(w) for w in wyniki],
        zapytanie={"lat": lat, "lon": lon, "osiedle": osiedle.nazwa if osiedle else None},
    )


@app.get("/w-promieniu", tags=["zapytania przestrzenne"], response_class=GeoJSONResponse)
def paczkomaty_w_promieniu(
    analiza: Analiza,
    lat: Szerokosc,
    lon: Dlugosc,
    promien: Annotated[int, Query(ge=1, le=5000, description="Promień w metrach")] = PROMIEN_DOJSCIA_M,
    typ: TypPunktu | None = TypPunktu.paczkomat,
):
    """Wszystkie punkty InPost w zadanym promieniu, posortowane po odległości."""
    punkt = punkt_wgs84_do_bazy(lon, lat)
    wyniki = analiza.w_promieniu(punkt, promien_m=promien, typ=_typ(typ))
    return kolekcja(
        [feature_z_odlegloscia(w) for w in wyniki],
        zapytanie={"lat": lat, "lon": lon, "promien_m": promien},
        liczba=len(wyniki),
    )


# --- osiedla i statystyki ----------------------------------------------------


@app.get("/osiedla", tags=["statystyki"], response_model=list[StatystykiOsiedlaOdp])
def statystyki_osiedli(analiza: Analiza, sortuj: SortowanieOsiedli = SortowanieOsiedli.nazwa):
    """Statystyki dostępności dla 48 osiedli Wrocławia."""
    klucz, malejaco = KLUCZE_SORTOWANIA[sortuj]
    return [asdict(s) for s in sorted(analiza.statystyki, key=klucz, reverse=malejaco)]


@app.get("/osiedla/geojson", tags=["statystyki"], response_class=GeoJSONResponse)
def osiedla_geojson(analiza: Analiza):
    """Granice osiedli ze statystykami jako GeoJSON (do pobrania / mapy)."""
    features = [
        feature_osiedla(o, s) for o, s in zip(analiza.osiedla, analiza.statystyki, strict=True)
    ]
    return kolekcja(features)


@app.get("/osiedla/{nazwa}", tags=["statystyki"], response_model=StatystykiOsiedlaOdp)
def statystyki_jednego_osiedla(nazwa: str, analiza: Analiza):
    """Statystyki jednego osiedla, np. /osiedla/Huby."""
    statystyki = analiza.statystyki_osiedla(nazwa)
    if statystyki is None:
        raise HTTPException(status_code=404, detail=f"Nie znaleziono osiedla {nazwa}")
    return asdict(statystyki)


@app.get("/statystyki", tags=["statystyki"], response_model=PodsumowanieMiasta)
def podsumowanie(analiza: Analiza):
    """Wskaźniki dostępności dla całego miasta."""
    return analiza.podsumowanie_miasta()
