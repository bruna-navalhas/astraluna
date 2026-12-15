# Astraluna

A personal astrological calendar. A deterministic Python engine computes transits,
retrogrades, lunations and synastry from an astronomical ephemeris; an LLM layer only
writes interpretations of the events the engine computed, and automated evaluations
check that every claim in those texts matches the computed facts.

> Interpretations are symbolic and reflective. Nothing here is presented as a
> scientific prediction.

## Status

Early development (portfolio MVP planned for March 2027).

- [x] Project setup: uv, ruff, pytest, GitHub Actions
- [x] Zodiac positions from ecliptic longitude
- [x] Natal chart: planets, ascendant, Placidus houses (cross-checked against NASA JPL DE421)
- [x] Transits with orbs and start, peak, exact and end dates
- [x] Retrograde cycles with pre- and post-shadow (stations written by Bruna)
- [x] Houses crossed by a retrograde (written by Bruna)
- [ ] Lunations (new and full moons) with the natal house they activate
- [ ] FastAPI + PostgreSQL, `.ics` feed
- [ ] LLM interpretations with fact-consistency evals in CI
- [ ] Deployment on Azure Container Apps
- [ ] Synastry for the people in your circle
- [ ] Web interface

## Run locally

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
```

## Privacy

Real birth data never goes into this repository. Tests and examples use fictional
profiles.

## License

AGPL-3.0, because the engine will use the Swiss Ephemeris under its AGPL licence.
