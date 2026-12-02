"""Budowanie odpowiedzi w formacie GeoJSON (RFC 7946, współrzędne WGS84)."""

from dataclasses import asdict

from shapely.geometry import mapping

from .analiza import Odleglosc, StatystykiOsiedla
from .baza import Osiedle, Paczkomat
from .config import PROMIEN_DOJSCIA_M
from .uklady import geometria_do_wgs84


def wlasciwosci_paczkomatu(paczkomat: Paczkomat) -> dict:
    return {
        "nazwa": paczkomat.nazwa,
        "typ": paczkomat.typ,
        "adres": f"{paczkomat.ulica} {paczkomat.numer}, {paczkomat.kod_pocztowy} Wrocław",
        "godziny_otwarcia": paczkomat.godziny_otwarcia,
        "lokalizacja": paczkomat.lokalizacja,
        "calodobowy": paczkomat.calodobowy,
        "osiedle": paczkomat.osiedle,
    }


def feature_paczkomatu(paczkomat: Paczkomat, dodatkowe: dict | None = None) -> dict:
    """Punkt InPost jako Feature. Współrzędne pochodzą wprost z API InPost."""
    return {
        "type": "Feature",
        "id": paczkomat.nazwa,
        "geometry": {"type": "Point", "coordinates": [paczkomat.lon, paczkomat.lat]},
        "properties": {**wlasciwosci_paczkomatu(paczkomat), **(dodatkowe or {})},
    }


def feature_z_odlegloscia(wynik: Odleglosc) -> dict:
    return feature_paczkomatu(
        wynik.paczkomat,
        {
            "odleglosc_m": round(wynik.metry, 1),
            "w_zasiegu_300m": wynik.metry <= PROMIEN_DOJSCIA_M,
        },
    )


def feature_osiedla(osiedle: Osiedle, statystyki: StatystykiOsiedla) -> dict:
    return {
        "type": "Feature",
        "id": osiedle.numer,
        "geometry": mapping(geometria_do_wgs84(osiedle.geometria)),
        "properties": asdict(statystyki),
    }


def kolekcja(features: list[dict], **metadane) -> dict:
    """FeatureCollection; metadane trafiają jako dodatkowe pola obiektu."""
    return {"type": "FeatureCollection", **metadane, "features": features}
