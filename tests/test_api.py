"""Testy endpointów FastAPI."""

import pytest

RYNEK = {"lat": 51.1099, "lon": 17.0326}


def test_zdrowie(klient):
    odp = klient.get("/zdrowie")
    assert odp.status_code == 200
    assert odp.json() == {"status": "ok", "punkty": 655, "osiedla": 48}


def test_lista_paczkomatow_to_geojson(klient):
    odp = klient.get("/paczkomaty")
    dane = odp.json()
    assert odp.headers["content-type"].startswith("application/geo+json")
    assert dane["type"] == "FeatureCollection"
    assert dane["liczba"] == len(dane["features"]) == 655
    lon, lat = dane["features"][0]["geometry"]["coordinates"]
    assert 16.7 < lon < 17.3 and 51.0 < lat < 51.3


def test_filtry_listy(klient):
    assert klient.get("/paczkomaty", params={"typ": "paczkomat"}).json()["liczba"] == 589
    huby = klient.get("/paczkomaty", params={"osiedle": "huby"}).json()
    assert all(f["properties"]["osiedle"] == "Huby" for f in huby["features"])
    calodobowe = klient.get("/paczkomaty", params={"calodobowe": True}).json()
    assert all(f["properties"]["calodobowy"] for f in calodobowe["features"])


def test_szczegoly_paczkomatu(klient):
    odp = klient.get("/paczkomaty/wro03b")
    assert odp.status_code == 200
    assert odp.json()["properties"]["nazwa"] == "WRO03B"


def test_nieistniejacy_paczkomat_404(klient):
    assert klient.get("/paczkomaty/XYZ999").status_code == 404


def test_najblizszy(klient):
    dane = klient.get("/najblizszy", params={**RYNEK, "liczba": 3}).json()
    assert dane["zapytanie"]["osiedle"] == "Stare Miasto"
    assert len(dane["features"]) == 3
    odleglosci = [f["properties"]["odleglosc_m"] for f in dane["features"]]
    assert odleglosci == sorted(odleglosci)
    assert all(f["properties"]["typ"] == "paczkomat" for f in dane["features"])


def test_w_promieniu(klient):
    dane = klient.get("/w-promieniu", params={**RYNEK, "promien": 800}).json()
    assert dane["liczba"] == len(dane["features"]) > 0
    assert all(f["properties"]["odleglosc_m"] <= 800 for f in dane["features"])


def test_wspolrzedne_spoza_polski_422(klient):
    assert klient.get("/najblizszy", params={"lat": 40.0, "lon": 17.0}).status_code == 422
    assert klient.get("/w-promieniu", params={**RYNEK, "promien": 0}).status_code == 422


def test_statystyki_osiedli(klient):
    dane = klient.get("/osiedla", params={"sortuj": "pokrycie"}).json()
    assert len(dane) == 48
    assert dane[0]["nazwa"] == "Powstańców Śląskich"
    assert dane[-1]["nazwa"] == "Bieńkowice"


def test_jedno_osiedle(klient):
    dane = klient.get("/osiedla/Huby").json()
    assert dane["liczba_paczkomatow"] == 20
    assert dane["gestosc_na_km2"] == 9.69
    assert klient.get("/osiedla/Nibylandia").status_code == 404


def test_osiedla_geojson(klient):
    dane = klient.get("/osiedla/geojson").json()
    assert len(dane["features"]) == 48
    assert dane["features"][0]["geometry"]["type"] == "MultiPolygon"
    assert "pokrycie_300m_proc" in dane["features"][0]["properties"]


def test_podsumowanie(klient):
    dane = klient.get("/statystyki").json()
    assert dane["pokrycie_300m_proc"] == 30.34
    assert dane["liczba_paczkomatow"] == 589


# --- testy dodane w części 4 (DevOps) ------------------------------------


def test_strona_glowna_wymienia_endpointy(klient):
    dane = klient.get("/").json()
    assert dane["dokumentacja"] == "/docs"
    assert "/najblizszy" in dane["endpointy"]


def test_dokumentacja_swagger_dostepna(klient):
    assert klient.get("/docs").status_code == 200
    schemat = klient.get("/openapi.json").json()
    assert "/najblizszy" in schemat["paths"]


def test_punkty_pop(klient):
    dane = klient.get("/paczkomaty", params={"typ": "punkt"}).json()
    assert dane["liczba"] == 66
    assert all(f["properties"]["typ"] == "punkt" for f in dane["features"])


def test_nieznany_typ_punktu_422(klient):
    assert klient.get("/paczkomaty", params={"typ": "skrytka"}).status_code == 422


@pytest.mark.parametrize(
    ("sortuj", "pole", "malejaco"),
    [
        ("pokrycie", "pokrycie_300m_proc", True),
        ("liczba", "liczba_paczkomatow", True),
        ("gestosc", "gestosc_na_km2", True),
    ],
)
def test_sortowanie_osiedli(klient, sortuj, pole, malejaco):
    dane = klient.get("/osiedla", params={"sortuj": sortuj}).json()
    wartosci = [o[pole] for o in dane]
    assert wartosci == sorted(wartosci, reverse=malejaco)


def test_nieznane_sortowanie_422(klient):
    assert klient.get("/osiedla", params={"sortuj": "wzrost"}).status_code == 422


def test_najblizszy_bez_wspolrzednych_422(klient):
    assert klient.get("/najblizszy").status_code == 422


def test_najblizszy_poza_wroclawiem(klient):
    # Poznań: punkt w Polsce, ale poza osiedlami Wrocławia.
    dane = klient.get("/najblizszy", params={"lat": 52.4064, "lon": 16.9252}).json()
    assert dane["zapytanie"]["osiedle"] is None
    assert dane["features"][0]["properties"]["w_zasiegu_300m"] is False


def test_w_zasiegu_300m_zgodne_z_odlegloscia(klient):
    dane = klient.get("/najblizszy", params={**RYNEK, "liczba": 20}).json()
    for f in dane["features"]:
        wlasciwosci = f["properties"]
        assert wlasciwosci["w_zasiegu_300m"] == (wlasciwosci["odleglosc_m"] <= 300)


def test_osiedle_wielkosc_liter_bez_znaczenia(klient):
    assert klient.get("/osiedla/HUBY").json()["nazwa"] == "Huby"
