"""`PolicyAgent`: l'agent de política paramètrica (§3-D d'ai/agent-approaches.md)."""

from random import Random

from truc_ai.base import AgentView
from truc_ai.policy import PolicyParams, sample_action
from truc_engine.actions import Action


class PolicyAgent:
    """Tria d'entre `view.legal_actions` mostrejant una `PolicyParams` calibrada.

    Estocàstic a posta (invariant 3b de `CLAUDE.md`): `temperature` és la
    palanca de dificultat, mai informació extra. `temperature=1.0` juga la
    política tal com s'ha calibrat; pujar-la l'acosta a `RandomAgent`.
    """

    def __init__(self, rng: Random, *, params: PolicyParams, temperature: float = 1.0) -> None:
        self._rng = rng
        self._params = params
        self._temperature = temperature
        self.name = f"policy(t={temperature:g})" if temperature != 1.0 else "policy"

    def choose_action(self, view: AgentView) -> Action:
        if not view.legal_actions:
            msg = "No hi ha cap acció legal: no és el torn d'aquest agent."
            raise ValueError(msg)
        return sample_action(self._params, view, self._rng, temperature=self._temperature)
