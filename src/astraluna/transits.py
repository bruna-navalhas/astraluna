"""Transits: when a moving planet forms an aspect to a point of the natal chart.

A transit is "in orb" while the angle between the moving planet and the natal point
is within `orb` degrees of an exact aspect. Because planets go retrograde, the same
transit can become exact up to three times while it stays in orb, so a transit has
a start, an end, and a list of exact moments.

The search samples positions every few hours, finds where the distance to the
exact aspect changes sign or crosses the orb, and then refines each moment by
bisection to about a minute.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from astraluna.ephemeris import (
    Planet,
    datetime_from_julian_day,
    julian_day,
    planet_position,
)
from astraluna.natal import NatalChart
from astraluna.zodiac import normalise

# Change these to tune the calendar. 1° keeps it readable: a solar aspect lasts
# about two days, a Jupiter aspect a few weeks, a Pluto aspect several months.
DEFAULT_ORB = 1.0
# The Moon is left out: it would add about ten events a day. Lunations cover it.
TRANSITING_PLANETS = tuple(p for p in Planet if p is not Planet.MOON)

_STEP_DAYS = 0.25
_PRECISION_DAYS = 1 / 1440  # one minute


class Aspect(Enum):
    CONJUNCTION = (0, "Conjunção")
    SEXTILE = (60, "Sextil")
    SQUARE = (90, "Quadratura")
    TRINE = (120, "Trígono")
    OPPOSITION = (180, "Oposição")

    @property
    def angle(self) -> int:
        return self.value[0]

    @property
    def pt(self) -> str:
        return self.value[1]

    def targets(self) -> tuple[int, ...]:
        """Angular separations that make this aspect: a square is at +90° and -90°."""
        if self.angle in (0, 180):
            return (self.angle,)
        return (self.angle, 360 - self.angle)


class Angle(Enum):
    ASCENDANT = "Ascendente"
    MIDHEAVEN = "Meio do Céu"

    @property
    def pt(self) -> str:
        return self.value


Point = Planet | Angle
PositionFn = Callable[[Planet, float], float]  # (planet, julian day) -> longitude


@dataclass(frozen=True)
class Transit:
    transiting: Planet
    natal: Point
    aspect: Aspect
    start: datetime | None  # None: already in orb when the search window opened
    end: datetime | None  # None: still in orb when the search window closed
    peak: datetime  # closest approach inside the window
    exact: tuple[datetime, ...]  # moments of exact aspect, empty if it never perfects


def natal_points(chart: NatalChart) -> dict[Point, float]:
    points: dict[Point, float] = {p: pos.longitude for p, pos in chart.planets.items()}
    points[Angle.ASCENDANT] = chart.ascendant
    points[Angle.MIDHEAVEN] = chart.midheaven
    return points


def signed_distance(moving: float, natal: float, target: float) -> float:
    """How far (in degrees, -180 to 180) the separation is from the target angle."""
    return normalise(moving - natal - target + 180) - 180


def _ephemeris_longitude(planet: Planet, jd: float) -> float:
    return planet_position(planet, jd)[0]


def find_transits(
    points: dict[Point, float],
    start: datetime,
    end: datetime,
    *,
    orb: float = DEFAULT_ORB,
    planets: tuple[Planet, ...] = TRANSITING_PLANETS,
    position: PositionFn = _ephemeris_longitude,
) -> list[Transit]:
    """All transits in orb at any time between `start` and `end`, sorted by peak."""
    jd0, jd1 = julian_day(start), julian_day(end)
    steps = int((jd1 - jd0) / _STEP_DAYS) + 1
    times = [min(jd0 + i * _STEP_DAYS, jd1) for i in range(steps + 1)]
    transits = []
    for planet in planets:
        longitudes = [position(planet, jd) for jd in times]
        for point, natal in points.items():
            for aspect in Aspect:
                for target in aspect.targets():

                    def distance(jd, planet=planet, natal=natal, target=target):
                        return signed_distance(position(planet, jd), natal, target)

                    samples = [signed_distance(lon, natal, target) for lon in longitudes]
                    for window in _orb_windows(times, samples, orb):
                        transits.append(
                            _build_transit(planet, point, aspect, window, distance, orb, jd0, jd1)
                        )
    return sorted(transits, key=lambda t: t.peak)


def _orb_windows(times, samples, orb):
    """Index ranges [i, j] of consecutive samples that are within orb."""
    i = 0
    while i < len(samples):
        if abs(samples[i]) <= orb:
            j = i
            while j + 1 < len(samples) and abs(samples[j + 1]) <= orb:
                j += 1
            yield i, j, times, samples
            i = j + 1
        else:
            i += 1


def _build_transit(planet, point, aspect, window, distance, orb, jd0, jd1) -> Transit:
    i, j, times, samples = window

    def outside(jd):
        return abs(distance(jd)) - orb

    start = None if i == 0 else _bisect(outside, times[i - 1], times[i])
    end = None if j == len(times) - 1 else _bisect(outside, times[j], times[j + 1])

    lo = times[i - 1] if i > 0 else jd0
    hi = times[j + 1] if j < len(times) - 1 else jd1
    exact = []
    for k in range(max(i - 1, 0), min(j + 1, len(times) - 1)):
        a, b = samples[k], samples[k + 1]
        if a == 0:
            exact.append(times[k])
        elif a * b < 0 and abs(a) < 90 and abs(b) < 90:  # a real crossing, not the ±180 wrap
            exact.append(_bisect(distance, times[k], times[k + 1]))

    if exact:
        peak = exact[0]
    else:
        k = min(range(i, j + 1), key=lambda k: abs(samples[k]))
        peak = _minimise(
            lambda jd: abs(distance(jd)),
            max(times[k] - _STEP_DAYS, lo),
            min(times[k] + _STEP_DAYS, hi),
        )

    to_dt = datetime_from_julian_day
    return Transit(
        transiting=planet,
        natal=point,
        aspect=aspect,
        start=None if start is None else to_dt(start),
        end=None if end is None else to_dt(end),
        peak=to_dt(peak),
        exact=tuple(to_dt(jd) for jd in exact),
    )


def _bisect(f, a: float, b: float) -> float:
    """Root of f between a and b, assuming f(a) and f(b) have opposite signs.

    A sample can land exactly on the root (f == 0); that sample is the answer.
    """
    fa, fb = f(a), f(b)
    if fa == 0:
        return a
    if fb == 0:
        return b
    while b - a > _PRECISION_DAYS:
        m = (a + b) / 2
        fm = f(m)
        if (fm < 0) == (fa < 0):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2


def _minimise(f, a: float, b: float) -> float:
    """Minimum of a unimodal f on [a, b] by golden-section search."""
    ratio = (5**0.5 - 1) / 2
    while b - a > _PRECISION_DAYS:
        c, d = b - ratio * (b - a), a + ratio * (b - a)
        if f(c) < f(d):
            b = d
        else:
            a = c
    return (a + b) / 2


def describe(transit: Transit) -> str:
    """Short Portuguese label, e.g. 'Júpiter Trígono Sol natal'."""
    return f"{transit.transiting.pt} {transit.aspect.pt} {transit.natal.pt} natal"
