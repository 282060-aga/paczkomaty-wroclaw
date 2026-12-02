"""Modele odpowiedzi JSON (opisują API w dokumentacji Swagger pod /docs)."""

from enum import Enum

from pydantic import BaseModel, Field


class TypPunktu(str, Enum):
    paczkomat = "paczkomat"
    punkt = "punkt"


class SortowanieOsiedli(str, Enum):
    nazwa = "nazwa"
    pokrycie = "pokrycie"
    liczba = "liczba"
    gestosc = "gestosc"


class StatystykiOsiedlaOdp(BaseModel):
    numer: int
    nazwa: str
    liczba_paczkomatow: int = Field(description="Paczkomaty wewnątrz osiedla (bez POP)")
    liczba_punktow_pop: int = Field(description="PaczkoPunkty w sklepach")
    powierzchnia_km2: float
    gestosc_na_km2: float = Field(description="Paczkomaty na km²")
    pokrycie_300m_proc: float = Field(description="% powierzchni w zasięgu 300 m od paczkomatu")
    klasa_pokrycia: str


class PodsumowanieMiasta(BaseModel):
    liczba_osiedli: int
    liczba_punktow_inpost: int
    liczba_paczkomatow: int
    liczba_punktow_pop: int
    powierzchnia_miasta_km2: float
    pokrycie_300m_proc: float
    osiedla_wg_klasy_pokrycia: dict[str, int]
    osiedla_bez_paczkomatu_w_300m: list[str]
