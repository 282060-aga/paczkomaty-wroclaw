import pytest
from fastapi.testclient import TestClient

from paczkomaty_api.analiza import AnalizaDostepnosci
from paczkomaty_api.baza import wczytaj_osiedla, wczytaj_paczkomaty
from paczkomaty_api.config import SCIEZKA_BAZY
from paczkomaty_api.main import app


@pytest.fixture(scope="session")
def analiza():
    return AnalizaDostepnosci(wczytaj_paczkomaty(SCIEZKA_BAZY), wczytaj_osiedla(SCIEZKA_BAZY))


@pytest.fixture(scope="session")
def klient():
    with TestClient(app) as klient:
        yield klient
