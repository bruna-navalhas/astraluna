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
from astraluna.transits import _bisect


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
