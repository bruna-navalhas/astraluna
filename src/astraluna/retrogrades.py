"""Retrogrades: when a planet appears to stop and move backwards.

A planet "stations" when its daily speed crosses zero. Going from positive to
negative speed is a retrograde station; from negative to positive, a direct station.
Everything else about retrogrades (the shadow period, the natal house it crosses)
is built on top of these two moments.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from astraluna.ephemeris import (
    Planet,
    datetime_from_julian_day,
    julian_day,
    planet_position,
)
from astraluna.natal import house_of  # noqa: F401  (vais usá-la no exercício)
from astraluna.transits import _bisect, signed_distance
from astraluna.zodiac import normalise  # noqa: F401  (vais usá-la no exercício)


class StationKind(Enum):
    RETROGRADE = "Estação retrógrada"
    DIRECT = "Estação direta"


@dataclass(frozen=True)
class Station:
    planet: Planet
    moment: datetime
    kind: StationKind


def _ephemeris_speed(planet: Planet, jd: float) -> float:
    return planet_position(planet, jd)[1]


def find_stations(
    planet: Planet,
    start: datetime,
    end: datetime,
    *,
    speed=_ephemeris_speed,
) -> list[Station]:
    """Every station of `planet` between `start` and `end`, in time order.

    Steps the interval in quarter-day samples; where the sign of the speed changes,
    bisects to the minute at which the speed is zero.
    """
    jd = julian_day(start)
    jd_end = julian_day(end)
    previous = speed(planet, jd)
    stations = []

    while jd < jd_end:
        next_jd = min(jd + 0.25, jd_end)
        current = speed(planet, next_jd)
        if (previous < 0) != (current < 0):
            moment = _bisect(lambda x: speed(planet, x), jd, next_jd)
            kind = StationKind.RETROGRADE if current < 0 else StationKind.DIRECT
            stations.append(Station(planet, datetime_from_julian_day(moment), kind))
        jd, previous = next_jd, current

    return stations


@dataclass(frozen=True)
class RetrogradeCycle:
    """One full retrograde cycle, from the first shadow to the last.

    The pre-shadow starts when the planet first reaches the longitude where it will
    later turn direct. The post-shadow ends when it gets back to the longitude where
    it turned retrograde. Between those two moments it covers the same stretch of sky
    three times, which is why astrologers treat the whole period as one theme.
    """

    planet: Planet
    shadow_start: datetime
    retrograde: datetime  # retrograde station
    direct: datetime  # direct station
    shadow_end: datetime
    retrograde_longitude: float  # where it turned retrograde (the higher longitude)
    direct_longitude: float  # where it turned direct (the lower longitude)


_MAX_SHADOW_DAYS = 400.0
_STEP = 0.25


def find_cycles(
    planet: Planet,
    start: datetime,
    end: datetime,
    *,
    longitude=None,
    speed=_ephemeris_speed,
) -> list[RetrogradeCycle]:
    """Retrograde cycles whose retrograde station falls between `start` and `end`."""
    if longitude is None:

        def longitude(p, jd):
            return planet_position(p, jd)[0]

    stations = find_stations(planet, start, end, speed=speed)
    cycles = []
    for first, second in zip(stations, stations[1:], strict=False):
        if first.kind is not StationKind.RETROGRADE or second.kind is not StationKind.DIRECT:
            continue
        jd_r, jd_d = julian_day(first.moment), julian_day(second.moment)
        lon_r, lon_d = longitude(planet, jd_r), longitude(planet, jd_d)

        def before_direct_point(jd, lon_d=lon_d):
            return signed_distance(longitude(planet, jd), lon_d, 0)

        def before_retro_point(jd, lon_r=lon_r):
            return signed_distance(longitude(planet, jd), lon_r, 0)

        shadow_start = _walk(before_direct_point, jd_r, -_STEP)
        shadow_end = _walk(before_retro_point, jd_d, _STEP)
        cycles.append(
            RetrogradeCycle(
                planet,
                datetime_from_julian_day(shadow_start),
                first.moment,
                second.moment,
                datetime_from_julian_day(shadow_end),
                lon_r,
                lon_d,
            )
        )
    return cycles


def _walk(distance, jd: float, step: float) -> float:
    """Walk from `jd` in steps until `distance` changes sign, then refine by bisection."""
    previous = distance(jd)
    for _ in range(int(_MAX_SHADOW_DAYS / _STEP)):
        nxt = jd + step
        current = distance(nxt)
        if (previous < 0) != (current < 0):
            return _bisect(distance, min(jd, nxt), max(jd, nxt))
        jd, previous = nxt, current
    raise RuntimeError("shadow boundary not found")


def houses_crossed(
    from_longitude: float, to_longitude: float, cusps: tuple[float, ...]
) -> list[int]:
    """Natal houses a retrograde passes through, in the order it passes them.

    A retrograde goes backwards: it starts at `from_longitude` (the higher one, where
    the planet turned retrograde) and ends at `to_longitude` (the lower one, where it
    turned direct). Return each house once, in order of travel.

    EXERCÍCIO (Bruna): implementa esta função. Pistas:

    1. Cria uma lista vazia `houses`.
    2. Calcula a distância a percorrer: `normalise(from_longitude - to_longitude)`.
    3. Anda de 0.1° em 0.1° desde 0 até essa distância (um ciclo `while`).
       Em cada passo, a longitude é `from_longitude - passo`.
    4. Descobre a casa com `house_of(longitude, cusps)` (está em natal.py).
    5. Se essa casa ainda não é a última da lista, junta-a (`houses.append(...)`).
    6. No fim, devolve `houses`.

    Exemplo: um retrógrado que vai de 20° a 5° e cruza a cúspide da casa 3 nos 10°
    dá [3, 2], porque anda para trás: primeiro a casa 3, depois a casa 2.
    """
    houses = []
    distance = normalise(from_longitude - to_longitude)
    step = 0.0
    while step <= distance:
        house = house_of(from_longitude - step, cusps)
        if not houses or houses[-1] != house:
            houses.append(house)
        step += 0.1
    return houses
