"""Convert ecliptic longitudes into zodiac signs and degrees.

The zodiac splits the 360° ecliptic into 12 signs of 30° each, starting at 0° Aries.
Everything else in the engine (natal charts, transits, aspects) produces longitudes,
and this module turns them into something a person can read.
"""

import math
from dataclasses import dataclass
from enum import Enum

DEGREES_PER_SIGN = 30.0


class Sign(Enum):
    """The twelve signs in zodiac order. The value is the Portuguese name."""

    ARIES = "Carneiro"
    TAURUS = "Touro"
    GEMINI = "Gémeos"
    CANCER = "Caranguejo"
    LEO = "Leão"
    VIRGO = "Virgem"
    LIBRA = "Balança"
    SCORPIO = "Escorpião"
    SAGITTARIUS = "Sagitário"
    CAPRICORN = "Capricórnio"
    AQUARIUS = "Aquário"
    PISCES = "Peixes"

    @property
    def pt(self) -> str:
        return self.value


@dataclass(frozen=True)
class ZodiacPosition:
    sign: Sign
    degree: float  # 0 <= degree < 30, within the sign


def normalise(longitude: float) -> float:
    """Bring any longitude into the range [0, 360).

    Python's % can return exactly 360.0 for tiny negative inputs (-1e-20 % 360),
    so that case is folded back to 0.
    """
    lon = longitude % 360.0
    return 0.0 if lon >= 360.0 else lon


def zodiac_position(longitude: float) -> ZodiacPosition:
    lon = normalise(longitude)
    index = int(lon // DEGREES_PER_SIGN)
    return ZodiacPosition(sign=list(Sign)[index], degree=lon - index * DEGREES_PER_SIGN)


def format_position(position: ZodiacPosition) -> str:
    """Format as degrees and minutes, e.g. 9°18' Balança.

    Minutes are truncated, as astrological software usually does. The small epsilon
    stops floating-point noise (9.3 * 60 = 557.999...) from losing a minute.
    """
    total_minutes = math.floor(position.degree * 60 + 1e-9)
    degrees, minutes = divmod(total_minutes, 60)
    return f"{degrees}°{minutes:02d}' {position.sign.pt}"
