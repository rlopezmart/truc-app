"""Proves del catàleg d'agents."""

from random import Random

import pytest

from truc_ai.catalog import AGENT_CATALOG, build_agent
from truc_ai.random_agent import RandomAgent


def test_the_catalog_lists_the_dummy_agent() -> None:
    assert "dummy" in AGENT_CATALOG


def test_building_the_dummy_agent_returns_a_random_agent() -> None:
    agent = build_agent("dummy", Random(0))
    assert isinstance(agent, RandomAgent)
    assert agent.name == "dummy"


def test_an_unknown_name_is_an_error() -> None:
    with pytest.raises(ValueError, match="catàleg"):
        build_agent("no-existeix", Random(0))
