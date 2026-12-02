"""Testy odczytu bazy SpatiaLite."""

import pytest
from shapely.geometry import MultiPolygon, Point

from paczkomaty_api.baza import dekoduj_geometrie, wczytaj_osiedla, wczytaj_paczkomaty
from paczkomaty_api.config import SCIEZKA_BAZY


def test_liczba_punktow_inpost():
    paczkomaty = wczytaj_paczkomaty(SCIEZKA_BAZY)
    assert len(paczkomaty) == 655
    assert sum(p.typ == "paczkomat" for p in paczkomaty) == 589


def test_liczba_osiedli():
    assert len(wczytaj_osiedla(SCIEZKA_BAZY)) == 48


def test_geometrie_sa_w_ukladzie_puwg1992():
    # Wrocław w EPSG:2180: x ok. 350 000, y ok. 360 000 m.
    for p in wczytaj_paczkomaty(SCIEZKA_BAZY):
        assert isinstance(p.geometria, Point)
        assert 340_000 < p.geometria.x < 380_000
        assert 340_000 < p.geometria.y < 380_000


def test_osiedla_sa_poprawnymi_wielokatami():
    for o in wczytaj_osiedla(SCIEZKA_BAZY):
        assert isinstance(o.geometria, MultiPolygon)
        assert o.geometria.is_valid


def test_niepoprawny_blob_zglasza_blad():
    with pytest.raises(ValueError):
        dekoduj_geometrie(b"\x01\x02\x03")


def test_brak_pliku_bazy(tmp_path):
    with pytest.raises(FileNotFoundError):
        wczytaj_paczkomaty(tmp_path / "nie_ma.sqlite")
