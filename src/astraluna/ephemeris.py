"""Thin wrapper around the Swiss Ephemeris.

This is the only module that imports `swisseph`. Keeping the dependency in one place
makes the rest of the engine easy to test and means the ephemeris could be swapped
(for example for Skyfield, which is MIT-licensed) without touching anything else.

We use the built-in Moshier ephemeris, which needs no data files and is accurate to
about one arcsecond for the planets, far below anything astrologically meaningful.
"""

from datetime import UTC, datetime, timedelta
from enum import Enum

import swisseph as swe

_FLAGS = swe.FLG_MOSEPH | swe.FLG_SPEED
_J2000 = datetime(2000, 1, 1, 12, tzinfo=UTC)
_J2000_JD = 2451545.0


class Planet(Enum):
    """The ten bodies used in the charts. The value is the Portuguese name."""

    SUN = "Sol"
    MOON = "Lua"
    MERCURY = "Mercúrio"
    VENUS = "Vénus"
    MARS = "Marte"
    JUPITER = "Júpiter"
    SATURN = "Saturno"
    URANUS = "Úrano"
    NEPTUNE = "Neptuno"
    PLUTO = "Plutão"

    @property
    def pt(self) -> str:
        return self.value


_SWE_IDS = {
    Planet.SUN: swe.SUN,
    Planet.MOON: swe.MOON,
    Planet.MERCURY: swe.MERCURY,
    Planet.VENUS: swe.VENUS,
    Planet.MARS: swe.MARS,
    Planet.JUPITER: swe.JUPITER,
    Planet.SATURN: swe.SATURN,
    Planet.URANUS: swe.URANUS,
    Planet.NEPTUNE: swe.NEPTUNE,
    Planet.PLUTO: swe.PLUTO,
}


class PlacidusUndefinedError(ValueError):
    """Placidus houses cannot be built near the poles (above about 66° latitude)."""


def julian_day(moment: datetime) -> float:
    """Julian day in Universal Time for a timezone-aware datetime."""
    if moment.tzinfo is None:
        raise ValueError("moment must be timezone-aware")
    utc = moment.astimezone(UTC)
    hours = utc.hour + utc.minute / 60 + utc.second / 3600 + utc.microsecond / 3.6e9
    return swe.julday(utc.year, utc.month, utc.day, hours)


def datetime_from_julian_day(jd_ut: float) -> datetime:
    """Inverse of `julian_day`, in UTC."""
    return _J2000 + timedelta(days=jd_ut - _J2000_JD)


def planet_position(planet: Planet, jd_ut: float) -> tuple[float, float]:
    """Apparent geocentric ecliptic longitude (degrees) and daily speed (degrees/day)."""
    values = swe.calc_ut(jd_ut, _SWE_IDS[planet], _FLAGS)[0]
    return values[0], values[3]


def placidus_houses(
    jd_ut: float, latitude: float, longitude: float
) -> tuple[tuple[float, ...], float, float]:
    """Return the 12 Placidus cusps, the ascendant and the midheaven (MC)."""
    try:
        cusps, ascmc = swe.houses_ex(jd_ut, latitude, longitude, b"P", _FLAGS)
    except swe.Error as error:
        raise PlacidusUndefinedError(
            f"Placidus houses are undefined at latitude {latitude}°"
        ) from error
    # Some versions of the bindings return 13 values, with index 0 unused.
    cusps = tuple(cusps[1:13]) if len(cusps) == 13 else tuple(cusps)
    return cusps, ascmc[0], ascmc[1]
