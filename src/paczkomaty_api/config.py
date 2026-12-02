"""Ustawienia API. Ścieżkę do bazy można nadpisać zmienną PACZKOMATY_DB."""

import os
from pathlib import Path

KATALOG_PROJEKTU = Path(__file__).resolve().parents[2]

SCIEZKA_BAZY = Path(
    os.environ.get("PACZKOMATY_DB", KATALOG_PROJEKTU / "paczkomaty.sqlite")
)

# Układ bazy: PUWG 1992 (metry). Układ wejścia/wyjścia API: WGS84 (stopnie).
EPSG_BAZY = 2180
EPSG_WGS84 = 4326

# Promień dojścia pieszego przyjęty w analizie QGIS (etap 2).
PROMIEN_DOJSCIA_M = 300

# Liczba segmentów na ćwiartkę okręgu przy buforowaniu. Wartość 16 daje
# takie same pola powierzchni jak analiza QGIS (statystyki_osiedla.csv).
SEGMENTY_BUFORA = 16

# Analiza dostępności obejmuje tylko paczkomaty, bez PaczkoPunktów (POP).
TYP_PACZKOMAT = "paczkomat"
TYP_PUNKT = "punkt"
