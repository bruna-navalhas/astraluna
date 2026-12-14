"""Natal chart: where each planet was at birth, and in which house.

Birth data comes in local clock time plus an IANA time zone name (for example
"Europe/Lisbon"). The zone database knows the historical rules, which matters:
Portugal used Central European Time from 1992 to 1996, so a summer birth in 1993
was two hours ahead of UTC, not one.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from astraluna.ephemeris import Planet, julian_day, placidus_houses, planet_position
from astraluna.zodiac import ZodiacPosition, normalise, zodiac_position


@dataclass(frozen=True)
class BirthData:
    local_time: datetime  # naive, as written on the birth certificate
    timezone: str  # IANA name, e.g. "Europe/Lisbon"
    latitude: float  # degrees, north positive
    longitude: float  # degrees, east positive

    def utc(self) -> datetime:
        if self.local_time.tzinfo is not None:
            raise ValueError("local_time must be naive; the zone comes from `timezone`")
        return self.local_time.replace(tzinfo=ZoneInfo(self.timezone)).astimezone(UTC)


@dataclass(frozen=True)
class PlanetPosition:
    planet: Planet
    longitude: float
    speed: float  # degrees per day; negative means retrograde
    house: int  # 1 to 12

    @property
    def retrograde(self) -> bool:
        return self.speed < 0

    @property
    def zodiac(self) -> ZodiacPosition:
        return zodiac_position(self.longitude)


@dataclass(frozen=True)
class NatalChart:
    birth: BirthData
    planets: dict[Planet, PlanetPosition]
    cusps: tuple[float, ...]  # 12 house cusps; cusps[0] is the ascendant
    ascendant: float
    midheaven: float


def house_of(longitude: float, cusps: tuple[float, ...]) -> int:
    """House (1 to 12) that contains a longitude, given the 12 cusps in order.

    A house runs from its own cusp up to the next one, and the last house wraps
    around 0° Aries back to the first cusp.
    """
    if len(cusps) != 12:
        raise ValueError("expected 12 cusps")
    lon = normalise(longitude)
    for i in range(12):
        start, end = cusps[i], cusps[(i + 1) % 12]
        if normalise(lon - start) < normalise(end - start):
            return i + 1
    raise AssertionError("cusps do not cover the full circle")


def natal_chart(birth: BirthData) -> NatalChart:
    jd = julian_day(birth.utc())
    cusps, ascendant, midheaven = placidus_houses(jd, birth.latitude, birth.longitude)
    planets = {}
    for planet in Planet:
        longitude, speed = planet_position(planet, jd)
        planets[planet] = PlanetPosition(planet, longitude, speed, house_of(longitude, cusps))
    return NatalChart(birth, planets, cusps, ascendant, midheaven)
