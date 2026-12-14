"""Retrogrades: when a planet appears to stop and move backwards.

A planet "stations" when its daily speed crosses zero. Going from positive to
negative speed is a retrograde station; from negative to positive, a direct station.
Everything else about retrogrades (the shadow period, the natal house it crosses)
is built on top of these two moments.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from astraluna.ephemeris import Planet, planet_position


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

    EXERCÍCIO (Bruna): implementa esta função até os testes em
    tests/test_retrogrades.py passarem. Pistas:

    1. Converte start e end em dias julianos com `julian_day` (ephemeris.py).
    2. Percorre o intervalo em passos de 0.25 dias e calcula `speed(planet, jd)`.
    3. Quando o sinal da velocidade muda entre duas amostras, há uma estação lá
       dentro. Positiva -> negativa é RETROGRADE; negativa -> positiva é DIRECT.
    4. Para encontrar o minuto exato, reutiliza `_bisect` de transits.py, com a
       própria velocidade como função (a estação é onde a velocidade é zero).
    5. Converte o resultado com `datetime_from_julian_day`.

    transits.py faz algo muito parecido em `find_transits`: lê-o primeiro.
    """
    raise NotImplementedError("Exercício: ver as pistas acima")
