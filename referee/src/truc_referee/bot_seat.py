"""Pont entre un `Agent` d'`ai` i un seient del `referee`, sense passar per cap client.

Decisió 014: en lloc que el bot es connecti pel WebSocket com un client més, el
`referee` el condueix directament, cridant `GameSession.view()`/`submit()` —
exactament el mateix camí que ja fa servir un humà. L'agent no té cap accés
privilegiat a l'estat: només veu la `PlayerView` que `project()` li dona
(invariant 3 de `CLAUDE.md`), i qui parla amb `apply_action()` continua sent
`GameSession.submit()`, mai aquest mòdul.
"""

from collections.abc import Mapping
from random import Random

from truc_ai import Agent, build_agent
from truc_engine.state import ACTIVE_PHASES, Seat
from truc_referee.messages import GameEvent
from truc_referee.session import GameSession


def bot_display_name(catalog_name: str) -> str:
    """Com es diu a taula un seient ocupat per un agent del catàleg."""
    return f"Màquina ({catalog_name})"


def build_bot(catalog_name: str, rng: Random) -> Agent:
    """Construeix l'agent d'aquest nom.

    Llança `ValueError` si `catalog_name` no és al catàleg (`truc_ai.build_agent`).
    """
    return build_agent(catalog_name, rng)


def drive_bots(session: GameSession, bots: Mapping[Seat, Agent]) -> tuple[GameEvent, ...]:
    """Fa jugar els bots mentre sigui el seu torn, i retorna tots els esdeveniments.

    Un bot pot haver de jugar diverses vegades seguides: si guanya o perd una
    mà i li toca començar la següent (`hand_leader` rota), o si l'altre seient
    també és un bot. S'atura tan bon punt torna a ser el torn d'un humà, o quan
    la partida arriba a una fase sense accions legals (`HAND_OVER`/`GAME_OVER`
    ja no hi haurien de caure mai perquè `GameSession.submit()` reparteix tot
    sol la mà següent).
    """
    events: list[GameEvent] = []
    state = session.state
    while state.phase in ACTIVE_PHASES and state.to_act in bots:
        seat = state.to_act
        view = session.view(seat)
        action = bots[seat].choose_action(view)
        events.extend(session.submit(seat, action))
        state = session.state
    return tuple(events)
