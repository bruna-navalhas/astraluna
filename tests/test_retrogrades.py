"""Station tests. The first ones use made-up speeds, so the answer is known exactly."""

import math
from datetime import UTC, datetime, timedelta

from astraluna.ephemeris import Planet, julian_day, planet_position
from astraluna.retrogrades import StationKind, find_cycles, find_stations
from astraluna.transits import signed_distance

T0 = datetime(2027, 1, 1, tzinfo=UTC)
JD0 = julian_day(T0)
MINUTES = timedelta(minutes=2)


def day(n: float) -> datetime:
    return T0 + timedelta(days=n)


def fake_speed(t_days: float) -> float:
    # Positive until day 10, negative from day 10 to day 30, positive again after.
    return math.cos(2 * math.pi * t_days / 40)


def stations(days, speed=fake_speed):
    return find_stations(Planet.MERCURY, T0, day(days), speed=lambda _planet, jd: speed(jd - JD0))


def test_speed_turning_negative_is_a_retrograde_station():
    first = stations(20)[0]
    assert first.kind is StationKind.RETROGRADE
    assert abs(first.moment - day(10)) < MINUTES


def test_speed_turning_positive_is_a_direct_station():
    retro, direct = stations(35)
    assert direct.kind is StationKind.DIRECT
    assert abs(direct.moment - day(30)) < MINUTES


def test_no_stations_when_speed_never_changes_sign():
    assert stations(40, speed=lambda t: 1.0) == []


def test_stations_are_in_time_order():
    moments = [s.moment for s in stations(80)]
    assert moments == sorted(moments)


def test_the_sun_never_stations():
    assert find_stations(Planet.SUN, T0, day(365)) == []


def test_mercury_retrograde_early_2027():
    found = find_stations(Planet.MERCURY, T0, day(90))
    assert [(s.kind, s.moment.date()) for s in found] == [
        (StationKind.RETROGRADE, datetime(2027, 2, 9).date()),
        (StationKind.DIRECT, datetime(2027, 3, 3).date()),
    ]


# --- Cycles with shadows ---------------------------------------------------------


def test_mercury_cycle_early_2027_has_shadows_on_both_sides():
    (cycle,) = find_cycles(Planet.MERCURY, T0, day(90))
    assert cycle.shadow_start < cycle.retrograde < cycle.direct < cycle.shadow_end
    # Mercury's shadows last roughly two weeks each.
    assert 10 < (cycle.retrograde - cycle.shadow_start).days < 25
    assert 10 < (cycle.shadow_end - cycle.direct).days < 25


def test_shadow_boundaries_sit_on_the_stations_longitudes():
    (cycle,) = find_cycles(Planet.MERCURY, T0, day(90))
    start_lon = planet_position(Planet.MERCURY, julian_day(cycle.shadow_start))[0]
    end_lon = planet_position(Planet.MERCURY, julian_day(cycle.shadow_end))[0]
    assert abs(signed_distance(start_lon, cycle.direct_longitude, 0)) < 0.01
    assert abs(signed_distance(end_lon, cycle.retrograde_longitude, 0)) < 0.01


def test_retrograde_moves_backwards_through_the_sky():
    (cycle,) = find_cycles(Planet.MERCURY, T0, day(90))
    assert signed_distance(cycle.direct_longitude, cycle.retrograde_longitude, 0) < 0


def test_a_year_of_mercury_has_three_cycles_and_the_sun_none():
    assert len(find_cycles(Planet.MERCURY, T0, day(365))) == 3
    assert find_cycles(Planet.SUN, T0, day(365)) == []
