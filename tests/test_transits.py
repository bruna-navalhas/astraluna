"""Transit search tests.

Most tests drive the search with made-up planetary motion, so the expected answer
is known exactly. The last ones use the real ephemeris and check the Sun's
transits over 0° and 270° against the equinox and solstice times computed by
Skyfield from NASA JPL DE421.
"""

import math
from datetime import UTC, datetime, timedelta

import pytest
from skyfield import almanac
from skyfield.api import Loader
from skyfield_data import get_skyfield_data_path

from astraluna.ephemeris import Planet, julian_day
from astraluna.transits import (
    Angle,
    Aspect,
    describe,
    find_transits,
    signed_distance,
)
from astraluna.zodiac import normalise

T0 = datetime(2027, 1, 1, tzinfo=UTC)
JD0 = julian_day(T0)
MINUTES = timedelta(minutes=2)


def day(n: float) -> datetime:
    return T0 + timedelta(days=n)


def search(motion, days, natal=60.0, **kwargs):
    """Run the search for one fake planet moving as motion(days since T0)."""
    return find_transits(
        {Planet.SUN: natal},
        T0,
        day(days),
        planets=(Planet.MARS,),
        position=lambda _planet, jd: normalise(motion(jd - JD0)),
        **kwargs,
    )


# --- Geometry --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("moving", "natal", "target", "expected"),
    [
        (60.0, 60.0, 0, 0.0),
        (61.0, 60.0, 0, 1.0),
        (59.0, 60.0, 0, -1.0),
        (1.0, 359.0, 0, 2.0),  # across 0° Aries
        (150.5, 60.0, 90, 0.5),
        (330.0, 60.0, 270, 0.0),  # the other side of a square
    ],
)
def test_signed_distance(moving, natal, target, expected):
    assert signed_distance(moving, natal, target) == pytest.approx(expected)


def test_square_and_trine_have_two_sides_conjunction_and_opposition_one():
    assert Aspect.SQUARE.targets() == (90, 270)
    assert Aspect.TRINE.targets() == (120, 240)
    assert Aspect.CONJUNCTION.targets() == (0,)
    assert Aspect.OPPOSITION.targets() == (180,)


# --- Search with known motion ----------------------------------------------------


def test_direct_motion_gives_one_transit_with_start_exact_and_end():
    # 1°/day from 10°: reaches 59° on day 49, 60° on day 50, 61° on day 51.
    (transit,) = search(lambda t: 10 + t, days=100)
    assert transit.aspect is Aspect.CONJUNCTION
    assert abs(transit.start - day(49)) < MINUTES
    assert abs(transit.exact[0] - day(50)) < MINUTES
    assert abs(transit.end - day(51)) < MINUTES
    assert transit.peak == transit.exact[0]


def test_crossing_the_opposite_point_is_an_opposition_not_a_conjunction():
    # From 230° to 250°, passing 240° = natal 60° + 180°.
    (transit,) = search(lambda t: 230 + t, days=20)
    assert transit.aspect is Aspect.OPPOSITION
    assert abs(transit.exact[0] - day(10)) < MINUTES


def test_retrograde_loops_inside_the_orb_give_one_transit_with_several_exact_hits():
    # Oscillates ±0.6° around 60°: always in orb, exact on days 5, 15, ..., 55.
    (transit,) = search(lambda t: 60 + 0.6 * math.sin(2 * math.pi * (t - 5) / 20), days=60)
    assert transit.start is None and transit.end is None
    assert len(transit.exact) == 6
    for hit, expected in zip(transit.exact, [5, 15, 25, 35, 45, 55], strict=True):
        assert abs(hit - day(expected)) < MINUTES


def test_transit_that_never_perfects_peaks_at_closest_approach():
    # Stays between 60.2° and 60.8°; closest on day 15.
    (transit,) = search(lambda t: 60.5 + 0.3 * math.sin(2 * math.pi * t / 20), days=20)
    assert transit.exact == ()
    assert abs(transit.peak - day(15)) < timedelta(minutes=10)


def test_orb_is_configurable():
    (narrow,) = search(lambda t: 10 + t, days=100, orb=0.5)
    assert abs(narrow.end - narrow.start - timedelta(days=1)) < MINUTES


def test_describe_in_portuguese():
    (transit,) = search(lambda t: 10 + t, days=100)
    assert describe(transit) == "Marte Conjunção Sol natal"
    assert Angle.ASCENDANT.pt == "Ascendente"


# --- Real ephemeris against NASA JPL DE421 ---------------------------------------


@pytest.fixture(scope="module")
def seasons():
    load = Loader(get_skyfield_data_path(), expire=False)
    ts, eph = load.timescale(builtin=True), load("de421.bsp")
    t, kinds = almanac.find_discrete(ts.utc(2026, 12, 1), ts.utc(2027, 4, 1), almanac.seasons(eph))
    return {int(k): ti.utc_datetime() for ti, k in zip(t, kinds, strict=True)}


@pytest.mark.parametrize(("natal", "season"), [(270.0, 3), (0.0, 0)])
def test_sun_conjunctions_match_solstice_and_equinox(natal, season, seasons):
    # Skyfield seasons: 0 = March equinox (Sun at 0°), 3 = December solstice (270°).
    transits = find_transits(
        {Planet.SUN: natal},
        datetime(2026, 12, 1, tzinfo=UTC),
        datetime(2027, 4, 1, tzinfo=UTC),
        planets=(Planet.SUN,),
    )
    (conjunction,) = [t for t in transits if t.aspect is Aspect.CONJUNCTION]
    assert abs(conjunction.exact[0] - seasons[season]) < MINUTES
