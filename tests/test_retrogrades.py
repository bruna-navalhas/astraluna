"""Station tests. The first ones use made-up speeds, so the answer is known exactly."""

import math
from datetime import UTC, datetime, timedelta

from astraluna.ephemeris import Planet, julian_day
from astraluna.retrogrades import StationKind, find_stations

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
