"""Zapytania przestrzenne i statystyki dostępności paczkomatów.

Wszystkie obliczenia odbywają się w EPSG:2180, więc odległości i pola
powierzchni są w metrach. Statystyki osiedli liczone są tą samą metodą co
analiza QGIS z etapu 2: bufor 300 m wokół paczkomatów (bez POP), scalenie
buforów i część wspólna z każdym osiedlem.
"""

from dataclasses import dataclass

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry

from .baza import Osiedle, Paczkomat
from .config import PROMIEN_DOJSCIA_M, SEGMENTY_BUFORA, TYP_PACZKOMAT

M2_NA_KM2 = 1_000_000

# Progi klas pokrycia z README (etap 2): górna granica w % i nazwa klasy.
KLASY_POKRYCIA = ((25, "bardzo słabe"), (50, "słabe"), (75, "średnie"), (100, "dobre"))


@dataclass(frozen=True)
class StatystykiOsiedla:
    numer: int
    nazwa: str
    liczba_paczkomatow: int
    liczba_punktow_pop: int
    powierzchnia_km2: float
    gestosc_na_km2: float
    pokrycie_300m_proc: float
    klasa_pokrycia: str


@dataclass(frozen=True)
class Odleglosc:
    paczkomat: Paczkomat
    metry: float


def klasa_pokrycia(procent: float) -> str:
    """Przypisuje klasę pokrycia według progów 25/50/75%."""
    for prog, nazwa in KLASY_POKRYCIA:
        if procent < prog:
            return nazwa
    return KLASY_POKRYCIA[-1][1]


class AnalizaDostepnosci:
    """Dane wczytane raz przy starcie API wraz z indeksami przestrzennymi."""

    def __init__(self, paczkomaty: list[Paczkomat], osiedla: list[Osiedle]):
        self.paczkomaty = paczkomaty
        self.osiedla = osiedla
        self._po_nazwie = {p.nazwa.upper(): p for p in paczkomaty}
        self._indeks_osiedli = STRtree([o.geometria for o in osiedla])
        self.strefa_dojscia = self._zbuduj_strefe_dojscia()
        self.statystyki = [self._policz_osiedle(o) for o in osiedla]

    # --- wyszukiwanie paczkomatów -------------------------------------

    def znajdz(self, nazwa: str) -> Paczkomat | None:
        """Paczkomat po nazwie, np. WRO03B (wielkość liter bez znaczenia)."""
        return self._po_nazwie.get(nazwa.upper())

    def filtruj(
        self,
        typ: str | None = None,
        osiedle: str | None = None,
        tylko_calodobowe: bool = False,
    ) -> list[Paczkomat]:
        """Lista punktów spełniających podane warunki."""
        wynik = self.paczkomaty
        if typ:
            wynik = [p for p in wynik if p.typ == typ]
        if osiedle:
            szukane = osiedle.casefold()
            wynik = [p for p in wynik if p.osiedle and p.osiedle.casefold() == szukane]
        if tylko_calodobowe:
            wynik = [p for p in wynik if p.calodobowy]
        return wynik

    def najblizsze(self, punkt: Point, liczba: int = 1, typ: str | None = None) -> list[Odleglosc]:
        """`liczba` najbliższych punktów InPost, posortowanych po odległości."""
        kandydaci = self.filtruj(typ=typ)
        if not kandydaci:
            return []
        odleglosci = shapely.distance(punkt, [p.geometria for p in kandydaci])
        kolejnosc = np.argsort(odleglosci)[:liczba]
        return [Odleglosc(kandydaci[i], float(odleglosci[i])) for i in kolejnosc]

    def w_promieniu(self, punkt: Point, promien_m: float, typ: str | None = None) -> list[Odleglosc]:
        """Wszystkie punkty InPost w odległości do `promien_m` od punktu."""
        kandydaci = self.filtruj(typ=typ)
        if not kandydaci:
            return []
        indeks = STRtree([p.geometria for p in kandydaci])
        trafienia = indeks.query(punkt, predicate="dwithin", distance=promien_m)
        wynik = [Odleglosc(kandydaci[i], punkt.distance(kandydaci[i].geometria)) for i in trafienia]
        return sorted(wynik, key=lambda o: o.metry)

    # --- osiedla ------------------------------------------------------

    def osiedle_dla_punktu(self, punkt: Point) -> Osiedle | None:
        """Osiedle, w którym leży punkt, albo None (punkt poza Wrocławiem)."""
        trafienia = self._indeks_osiedli.query(punkt, predicate="intersects")
        return self.osiedla[trafienia[0]] if len(trafienia) else None

    def statystyki_osiedla(self, nazwa: str) -> StatystykiOsiedla | None:
        szukane = nazwa.casefold()
        return next((s for s in self.statystyki if s.nazwa.casefold() == szukane), None)

    def podsumowanie_miasta(self) -> dict:
        """Wskaźniki dla całego Wrocławia."""
        miasto = shapely.union_all([o.geometria for o in self.osiedla])
        pokryte = miasto.intersection(self.strefa_dojscia).area
        klasy = {nazwa: 0 for _, nazwa in KLASY_POKRYCIA}
        for s in self.statystyki:
            klasy[s.klasa_pokrycia] += 1
        return {
            "liczba_osiedli": len(self.osiedla),
            "liczba_punktow_inpost": len(self.paczkomaty),
            "liczba_paczkomatow": len(self.filtruj(typ=TYP_PACZKOMAT)),
            "liczba_punktow_pop": len(self.paczkomaty) - len(self.filtruj(typ=TYP_PACZKOMAT)),
            "powierzchnia_miasta_km2": round(miasto.area / M2_NA_KM2, 2),
            "pokrycie_300m_proc": round(100 * pokryte / miasto.area, 2),
            "osiedla_wg_klasy_pokrycia": klasy,
            "osiedla_bez_paczkomatu_w_300m": [
                s.nazwa for s in self.statystyki if s.pokrycie_300m_proc == 0
            ],
        }

    # --- obliczenia wykonywane raz przy starcie --------------------------

    def _zbuduj_strefe_dojscia(self) -> BaseGeometry:
        """Scalone bufory 300 m wokół paczkomatów (bez PaczkoPunktów)."""
        bufory = [
            p.geometria.buffer(PROMIEN_DOJSCIA_M, quad_segs=SEGMENTY_BUFORA)
            for p in self.filtruj(typ=TYP_PACZKOMAT)
        ]
        return shapely.union_all(bufory)

    def _policz_osiedle(self, osiedle: Osiedle) -> StatystykiOsiedla:
        obszar = osiedle.geometria
        w_osiedlu = [p for p in self.paczkomaty if obszar.contains(p.geometria)]
        liczba_paczkomatow = sum(1 for p in w_osiedlu if p.typ == TYP_PACZKOMAT)
        powierzchnia_km2 = obszar.area / M2_NA_KM2
        pokrycie = 100 * obszar.intersection(self.strefa_dojscia).area / obszar.area
        return StatystykiOsiedla(
            numer=osiedle.numer,
            nazwa=osiedle.nazwa,
            liczba_paczkomatow=liczba_paczkomatow,
            liczba_punktow_pop=len(w_osiedlu) - liczba_paczkomatow,
            powierzchnia_km2=round(powierzchnia_km2, 3),
            gestosc_na_km2=round(liczba_paczkomatow / powierzchnia_km2, 2),
            pokrycie_300m_proc=round(pokrycie, 2),
            klasa_pokrycia=klasa_pokrycia(pokrycie),
        )
