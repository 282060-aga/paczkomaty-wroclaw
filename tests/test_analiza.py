"""Testy zapytań przestrzennych i zgodności z analizą QGIS (etap 2)."""

import csv

import pytest

from paczkomaty_api.analiza import klasa_pokrycia
from paczkomaty_api.config import KATALOG_PROJEKTU
from paczkomaty_api.uklady import punkt_wgs84_do_bazy

WYNIKI_QGIS = KATALOG_PROJEKTU / "statystyki_osiedla.csv"


def wczytaj_wyniki_qgis():
    with open(WYNIKI_QGIS, encoding="utf-8") as plik:
        return {w["nazwaosied"]: w for w in csv.DictReader(plik)}


def test_liczba_paczkomatow_w_osiedlach_jak_w_qgis(analiza):
    qgis = wczytaj_wyniki_qgis()
    for s in analiza.statystyki:
        assert s.liczba_paczkomatow == int(qgis[s.nazwa]["NUMPOINTS"]), s.nazwa


def test_pokrycie_osiedli_jak_w_qgis(analiza):
    qgis = wczytaj_wyniki_qgis()
    for s in analiza.statystyki:
        assert s.pokrycie_300m_proc == pytest.approx(float(qgis[s.nazwa]["bufor_300m_pc"]), abs=0.05), s.nazwa


def test_podsumowanie_miasta(analiza):
    wynik = analiza.podsumowanie_miasta()
    assert wynik["pokrycie_300m_proc"] == pytest.approx(30.34, abs=0.05)
    assert wynik["osiedla_wg_klasy_pokrycia"] == {"bardzo słabe": 12, "słabe": 20, "średnie": 8, "dobre": 8}
    assert wynik["osiedla_bez_paczkomatu_w_300m"] == ["Bieńkowice"]


def test_najblizszy_dla_wspolrzednych_paczkomatu_to_on_sam(analiza):
    paczkomat = analiza.znajdz("WRO03B")
    punkt = punkt_wgs84_do_bazy(paczkomat.lon, paczkomat.lat)
    [wynik] = analiza.najblizsze(punkt)
    assert wynik.paczkomat.nazwa == "WRO03B"
    assert wynik.metry < 1


def test_najblizsze_sa_posortowane(analiza):
    punkt = punkt_wgs84_do_bazy(17.0326, 51.1099)  # Rynek
    wyniki = analiza.najblizsze(punkt, liczba=5)
    odleglosci = [w.metry for w in wyniki]
    assert len(wyniki) == 5
    assert odleglosci == sorted(odleglosci)


def test_w_promieniu_zgodne_z_najblizszymi(analiza):
    punkt = punkt_wgs84_do_bazy(17.0326, 51.1099)
    w_promieniu = analiza.w_promieniu(punkt, promien_m=1000)
    najblizsze = analiza.najblizsze(punkt, liczba=len(w_promieniu) + 1)
    assert [w.paczkomat.nazwa for w in w_promieniu] == [w.paczkomat.nazwa for w in najblizsze[:-1]]
    assert all(w.metry <= 1000 for w in w_promieniu)
    assert najblizsze[-1].metry > 1000


def test_filtr_typu(analiza):
    assert all(p.typ == "punkt" for p in analiza.filtruj(typ="punkt"))
    assert len(analiza.filtruj(typ="punkt")) == 66


def test_osiedle_dla_punktu(analiza):
    assert analiza.osiedle_dla_punktu(punkt_wgs84_do_bazy(17.0326, 51.1099)).nazwa == "Stare Miasto"
    assert analiza.osiedle_dla_punktu(punkt_wgs84_do_bazy(18.0, 52.0)) is None


@pytest.mark.parametrize(
    ("procent", "klasa"),
    [(0, "bardzo słabe"), (24.9, "bardzo słabe"), (25, "słabe"), (60, "średnie"), (75, "dobre"), (100, "dobre")],
)
def test_klasa_pokrycia(procent, klasa):
    assert klasa_pokrycia(procent) == klasa
