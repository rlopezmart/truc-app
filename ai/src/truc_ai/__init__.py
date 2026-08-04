"""Paquet `truc_ai`. Vegeu ai/README.md."""

from truc_ai.base import Agent, AgentView
from truc_ai.catalog import AGENT_CATALOG, AGENT_NAMES, AgentFactory, build_agent
from truc_ai.policy import PolicyParams, default_params, heuristic_prior
from truc_ai.policy_agent import PolicyAgent
from truc_ai.random_agent import RandomAgent

__version__ = "0.1.0"

__all__ = [
    "AGENT_CATALOG",
    "AGENT_NAMES",
    "Agent",
    "AgentFactory",
    "AgentView",
    "PolicyAgent",
    "PolicyParams",
    "RandomAgent",
    "__version__",
    "build_agent",
    "default_params",
    "heuristic_prior",
]
