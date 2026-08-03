"""Agent de referència: tria uniformement d'entre les accions legals."""

from random import Random

from truc_ai.base import AgentView
from truc_engine.actions import Action


class RandomAgent:
    """No mira mai de quin tipus és l'acció.

    Per això continuarà sent vàlid quan `engine` afegeixi `CallTruc`,
    `Accept`, `Decline` i `RaiseBet`: aquest agent no els haurà de conèixer.
    """

    name = "dummy"

    def __init__(self, rng: Random) -> None:
        self._rng = rng

    def choose_action(self, view: AgentView) -> Action:
        if not view.legal_actions:
            msg = "No hi ha cap acció legal: no és el torn d'aquest agent."
            raise ValueError(msg)
        return self._rng.choice(view.legal_actions)
