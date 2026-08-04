"""Catàleg d'agents disponibles, per nom."""

from collections.abc import Callable, Mapping
from functools import lru_cache, partial
from pathlib import Path
from random import Random
from typing import Final

from truc_ai.base import Agent
from truc_ai.policy import PolicyParams
from truc_ai.policy_agent import PolicyAgent
from truc_ai.random_agent import RandomAgent

AgentFactory = Callable[[Random], Agent]

_POLICY_D_PATH: Final[Path] = Path(__file__).parent / "data" / "policy_d.json"


@lru_cache(maxsize=1)
def _policy_d_params() -> PolicyParams:
    """Els pesos calibrats (`sim.calibrate`), llegits un sol cop per procés."""
    return PolicyParams.load(_POLICY_D_PATH)


def _build_policy_agent(rng: Random, *, temperature: float) -> Agent:
    return PolicyAgent(rng, params=_policy_d_params(), temperature=temperature)


AGENT_CATALOG: Final[Mapping[str, AgentFactory]] = {
    "dummy": RandomAgent,
    "policy": partial(_build_policy_agent, temperature=1.0),
    "policy-facil": partial(_build_policy_agent, temperature=3.0),
}
"""`policy-facil` és la mateixa política calibrada, amb la temperatura pujada
perquè s'acosti a l'atzar: la palanca de dificultat és soroll, mai
informació extra (invariant 3b de `CLAUDE.md`)."""

AGENT_NAMES: Final[tuple[str, ...]] = tuple(sorted(AGENT_CATALOG))


def build_agent(name: str, rng: Random) -> Agent:
    """Construeix l'agent d'aquest nom. `ValueError` si no hi és al catàleg."""
    try:
        factory = AGENT_CATALOG[name]
    except KeyError:
        msg = f"No hi ha cap agent «{name}» al catàleg. Disponibles: {', '.join(AGENT_NAMES)}."
        raise ValueError(msg) from None
    return factory(rng)
