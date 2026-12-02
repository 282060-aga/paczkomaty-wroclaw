"""Odczyt warstw z bazy SpatiaLite (paczkomaty.sqlite).

Geometrie są dekodowane w Pythonie, więc API nie wymaga biblioteki
mod_spatialite i działa tak samo na Windowsie, Linuksie i w Dockerze.
"""

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from shapely import wkb
from shapely.geometry.base import BaseGeometry

# Blob SpatiaLite: 0x00, bajt kolejności, SRID (4 B), MBR (4 x 8 B), 0x7C,
# a potem typ i współrzędne zapisane tak samo jak w WKB; na końcu 0xFE.
_POCZATEK_TRESCI = 39
_ZNACZNIK_KONCA = 0xFE


@dataclass(frozen=True)
class Paczkomat:
    """Punkt InPost z tabeli `paczkomaty`."""

    nazwa: str
    typ: str
    ulica: str
    numer: str
    kod_pocztowy: str
    godziny_otwarcia: str
    lokalizacja: str
    calodobowy: bool
    osiedle: str | None
    lon: float
    lat: float
    geometria: BaseGeometry  # EPSG:2180


@dataclass(frozen=True)
class Osiedle:
    """Osiedle z tabeli `osiedla`."""

    numer: int
    nazwa: str
    geometria: BaseGeometry  # EPSG:2180


def dekoduj_geometrie(blob: bytes) -> BaseGeometry:
    """Zamienia blob geometrii SpatiaLite na obiekt shapely."""
    if not blob or blob[0] != 0x00 or blob[-1] != _ZNACZNIK_KONCA:
        raise ValueError("To nie jest poprawny blob geometrii SpatiaLite")
    bajt_kolejnosci = blob[1:2]
    return wkb.loads(bajt_kolejnosci + blob[_POCZATEK_TRESCI:-1])


def _polacz(sciezka: Path) -> sqlite3.Connection:
    if not sciezka.exists():
        raise FileNotFoundError(f"Brak pliku bazy: {sciezka}")
    # Tryb tylko do odczytu: API nigdy nie zmienia bazy.
    return sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)


def wczytaj_paczkomaty(sciezka: Path) -> list[Paczkomat]:
    """Wczytuje wszystkie punkty InPost (paczkomaty i PaczkoPunkty)."""
    zapytanie = """
        SELECT name, typ, street, building, post_code, opening_hours,
               location_type, location_247, nazwaosied, lon, lat, GEOMETRY
        FROM paczkomaty
        ORDER BY name
    """
    with _polacz(sciezka) as polaczenie:
        wiersze = polaczenie.execute(zapytanie).fetchall()
    return [
        Paczkomat(
            nazwa=w[0],
            typ=w[1],
            ulica=w[2],
            numer=w[3],
            kod_pocztowy=w[4],
            godziny_otwarcia=w[5],
            lokalizacja=w[6],
            calodobowy=str(w[7]) == "1",
            osiedle=w[8],
            lon=w[9],
            lat=w[10],
            geometria=dekoduj_geometrie(w[11]),
        )
        for w in wiersze
    ]


def wczytaj_osiedla(sciezka: Path) -> list[Osiedle]:
    """Wczytuje granice 48 osiedli Wrocławia."""
    zapytanie = "SELECT nrosiedla, nazwaosied, GEOMETRY FROM osiedla ORDER BY nazwaosied"
    with _polacz(sciezka) as polaczenie:
        wiersze = polaczenie.execute(zapytanie).fetchall()
    return [
        Osiedle(numer=w[0], nazwa=w[1], geometria=dekoduj_geometrie(w[2]))
        for w in wiersze
    ]
