"""Catàleg d'agents disponibles, per nom."""

from collections.abc import Callable, Mapping
from random import Random
from typing import Final

from truc_ai.base import Agent
from truc_ai.random_agent import RandomAgent

AgentFactory = Callable[[Random], Agent]

AGENT_CATALOG: Final[Mapping[str, AgentFactory]] = {"dummy": RandomAgent}

AGENT_NAMES: Final[tuple[str, ...]] = tuple(sorted(AGENT_CATALOG))


def build_agent(name: str, rng: Random) -> Agent:
    """Construeix l'agent d'aquest nom. `ValueError` si no hi és al catàleg."""
    try:
        factory = AGENT_CATALOG[name]
    except KeyError:
        msg = f"No hi ha cap agent «{name}» al catàleg. Disponibles: {', '.join(AGENT_NAMES)}."
        raise ValueError(msg) from None
    return factory(rng)
