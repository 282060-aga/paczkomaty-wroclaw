"""Przeliczanie współrzędnych między WGS84 (API) a PUWG 1992 (baza)."""

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry

from .config import EPSG_BAZY, EPSG_WGS84

# always_xy=True: kolejność (lon, lat), tak jak w GeoJSON.
_DO_BAZY = Transformer.from_crs(EPSG_WGS84, EPSG_BAZY, always_xy=True)
_DO_WGS84 = Transformer.from_crs(EPSG_BAZY, EPSG_WGS84, always_xy=True)

# 6 miejsc po przecinku to ok. 10 cm, wystarczająco dla mapy.
_PRECYZJA_STOPNIE = 6


def punkt_wgs84_do_bazy(lon: float, lat: float) -> Point:
    """Punkt podany w stopniach -> punkt w metrach (EPSG:2180)."""
    x, y = _DO_BAZY.transform(lon, lat)
    return Point(x, y)


def geometria_do_wgs84(geometria: BaseGeometry) -> BaseGeometry:
    """Geometria z bazy (EPSG:2180) -> WGS84, zaokrąglona do 6 miejsc."""

    def przelicz(wspolrzedne: np.ndarray) -> np.ndarray:
        lon, lat = _DO_WGS84.transform(wspolrzedne[:, 0], wspolrzedne[:, 1])
        return np.round(np.column_stack([lon, lat]), _PRECYZJA_STOPNIE)

    return shapely.transform(geometria, przelicz)
