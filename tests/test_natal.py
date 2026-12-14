"""Natal chart tests.

The planetary positions are cross-checked against an independent source: NASA JPL's
DE421 ephemeris through Skyfield. Swiss Ephemeris and JPL are different
implementations, so agreement within 0.01° (36 arcseconds) is a real check that
the dates, time zones and coordinates are wired correctly.

All birth data here is fictional.
"""

import math
from datetime import UTC, datetime

import pytest
from skyfield.api import Loader
from skyfield.framelib import ecliptic_frame
from skyfield.nutationlib import iau2000a_radians, mean_obliquity
from skyfield_data import get_skyfield_data_path

from astraluna.ephemeris import PlacidusUndefinedError, Planet
from astraluna.natal import BirthData, house_of, natal_chart
from astraluna.zodiac import normalise

LISBON_1990 = BirthData(datetime(1990, 7, 15, 14, 30), "Europe/Lisbon", 38.7223, -9.1393)
PORTO_1993 = BirthData(datetime(1993, 7, 15, 6, 5), "Europe/Lisbon", 41.1579, -8.6291)
SAO_PAULO_1985 = BirthData(datetime(1985, 12, 3, 23, 50), "America/Sao_Paulo", -23.5505, -46.6333)
PROFILES = [LISBON_1990, PORTO_1993, SAO_PAULO_1985]

TOLERANCE = 0.01  # degrees

_SKYFIELD_NAMES = {
    Planet.SUN: "sun",
    Planet.MOON: "moon",
    Planet.MERCURY: "mercury",
    Planet.VENUS: "venus",
    Planet.MARS: "mars barycenter",
    Planet.JUPITER: "jupiter barycenter",
    Planet.SATURN: "saturn barycenter",
    Planet.URANUS: "uranus barycenter",
    Planet.NEPTUNE: "neptune barycenter",
    Planet.PLUTO: "pluto barycenter",
}


@pytest.fixture(scope="module")
def jpl():
    load = Loader(get_skyfield_data_path(), expire=False)
    return load.timescale(builtin=True), load("de421.bsp")


def angular_difference(a: float, b: float) -> float:
    """Smallest distance between two angles, in degrees."""
    return abs((a - b + 180) % 360 - 180)


# --- Time zones ----------------------------------------------------------------


def test_lisbon_summer_1990_is_utc_plus_one():
    assert LISBON_1990.utc() == datetime(1990, 7, 15, 13, 30, tzinfo=UTC)


def test_lisbon_summer_1993_is_utc_plus_two_because_portugal_used_cet():
    assert PORTO_1993.utc() == datetime(1993, 7, 15, 4, 5, tzinfo=UTC)


def test_birth_time_must_be_naive():
    birth = BirthData(datetime(1990, 1, 1, tzinfo=UTC), "Europe/Lisbon", 38.7, -9.1)
    with pytest.raises(ValueError):
        birth.utc()


# --- Houses --------------------------------------------------------------------

EQUAL_CUSPS = tuple(float(30 * i) for i in range(12))  # 0°, 30°, ..., 330°
WRAPPING_CUSPS = tuple(normalise(200.0 + 30 * i) for i in range(12))  # 200°, ..., 170°


@pytest.mark.parametrize(
    ("longitude", "cusps", "house"),
    [
        (0.0, EQUAL_CUSPS, 1),
        (29.9, EQUAL_CUSPS, 1),
        (30.0, EQUAL_CUSPS, 2),
        (359.0, EQUAL_CUSPS, 12),
        (200.0, WRAPPING_CUSPS, 1),
        (355.0, WRAPPING_CUSPS, 6),  # 6th house runs from 350° to 20°, across 0°
        (10.0, WRAPPING_CUSPS, 6),
        (199.0, WRAPPING_CUSPS, 12),
    ],
)
def test_house_of(longitude, cusps, house):
    assert house_of(longitude, cusps) == house


def test_house_of_needs_twelve_cusps():
    with pytest.raises(ValueError):
        house_of(10.0, (0.0, 90.0, 180.0, 270.0))


@pytest.mark.parametrize("birth", PROFILES)
def test_first_and_tenth_cusps_are_ascendant_and_midheaven(birth):
    chart = natal_chart(birth)
    assert chart.cusps[0] == pytest.approx(chart.ascendant)
    assert chart.cusps[9] == pytest.approx(chart.midheaven)


@pytest.mark.parametrize("birth", PROFILES)
def test_opposite_cusps_are_180_degrees_apart(birth):
    chart = natal_chart(birth)
    for i in range(6):
        assert angular_difference(chart.cusps[i], chart.cusps[i + 6]) == pytest.approx(180.0)


def test_placidus_is_undefined_near_the_poles():
    tromso = BirthData(datetime(1990, 1, 1, 12, 0), "Europe/Oslo", 69.6492, 18.9553)
    with pytest.raises(PlacidusUndefinedError):
        natal_chart(tromso)


@pytest.mark.parametrize("birth", PROFILES)
def test_each_planet_sits_in_the_house_its_longitude_falls_in(birth):
    chart = natal_chart(birth)
    for position in chart.planets.values():
        assert position.house == house_of(position.longitude, chart.cusps)


# --- Independent cross-checks against NASA JPL DE421 ---------------------------


@pytest.mark.parametrize("birth", PROFILES)
def test_planet_longitudes_match_jpl(birth, jpl):
    ts, eph = jpl
    t = ts.from_datetime(birth.utc())
    earth = eph["earth"]
    chart = natal_chart(birth)
    for planet, name in _SKYFIELD_NAMES.items():
        apparent = earth.at(t).observe(eph[name]).apparent()
        _lat, lon, _dist = apparent.frame_latlon(ecliptic_frame)
        assert angular_difference(chart.planets[planet].longitude, lon.degrees) < TOLERANCE, planet


@pytest.mark.parametrize("birth", PROFILES)
def test_ascendant_matches_spherical_astronomy_formula(birth, jpl):
    """ASC = atan2(cos RAMC, -(sin RAMC cos e + tan(lat) sin e)), computed with JPL time."""
    ts, _eph = jpl
    t = ts.from_datetime(birth.utc())
    ramc = math.radians((t.gast * 15 + birth.longitude) % 360)  # local sidereal time
    obliquity = math.radians(_true_obliquity(t))
    lat = math.radians(birth.latitude)
    asc = math.degrees(
        math.atan2(
            math.cos(ramc),
            -(math.sin(ramc) * math.cos(obliquity) + math.tan(lat) * math.sin(obliquity)),
        )
    )
    assert angular_difference(natal_chart(birth).ascendant, asc % 360) < TOLERANCE


def _true_obliquity(t) -> float:
    """Mean obliquity plus nutation in obliquity, in degrees (IAU 2000A)."""
    _dpsi, deps = iau2000a_radians(t)
    return mean_obliquity(t.tdb) / 3600 + math.degrees(deps)


def test_retrograde_follows_the_sign_of_the_speed():
    chart = natal_chart(LISBON_1990)
    for position in chart.planets.values():
        assert position.retrograde == (position.speed < 0)
    # July 1990: Saturn was retrograde, the Sun never is.
    assert chart.planets[Planet.SATURN].retrograde
    assert not chart.planets[Planet.SUN].retrograde
