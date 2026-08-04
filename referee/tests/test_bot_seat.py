"""Que el `referee` pugui asseure un agent sense passar per cap client (decisió 014).

Igual que `test_server.py`, es llegeix **el que arriba per cable**: cap prova
d'aquí mira `GameSession` per dins. Un únic humà connectat contra `opponent`
ha de bastar per jugar una partida sencera.
"""

from collections.abc import Iterator
from random import Random
from typing import Any

import pytest
from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession

from truc_referee.server import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app(rng_factory=lambda: Random(20260803), target_score=2)
    with TestClient(app) as test_client:
        yield test_client


def _join_with_opponent(
    socket: WebSocketTestSession, name: str, opponent: str, *, target_score: int | None = None
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "type": "join_game",
        "game_id": "taula",
        "player_name": name,
        "opponent": opponent,
    }
    if target_score is not None:
        payload["target_score"] = target_score
    socket.send_json(payload)
    welcome: dict[str, Any] = socket.receive_json()
    return welcome


def _drain_to_view(socket: WebSocketTestSession) -> dict[str, Any]:
    while True:
        message: dict[str, Any] = socket.receive_json()
        if message["type"] == "action_rejected":
            pytest.fail(f"el servidor ha rebutjat l'acció: {message['reason']}")
        if message["type"] == "player_view":
            return message


def test_a_single_human_gets_seated_against_a_bot(client: TestClient) -> None:
    with client.websocket_connect("/ws/taula") as human:
        welcome = _join_with_opponent(human, "Anna", "dummy")
        assert welcome["seat"] in (0, 1)
        view = _drain_to_view(human)
        assert len(view["holding"]) == 3
        # No cal cap segona connexió: la taula ja és plena.
        assert view["opponent_card_count"] == 3


def test_unknown_opponent_name_is_rejected(client: TestClient) -> None:
    with client.websocket_connect("/ws/taula") as human:
        human.send_json(
            {
                "type": "join_game",
                "game_id": "taula",
                "player_name": "Anna",
                "opponent": "no-existeix",
            }
        )
        # Encara arriba el Welcome del propi seient abans de tancar, o directament
        # es rebutja: acceptem totes dues formes, però la connexió no es queda penjada.
        message = human.receive_json()
        if message["type"] == "welcome":
            message = human.receive_json()
        assert message["type"] == "action_rejected"
        assert "no-existeix" in message["reason"]


def _respond(view: dict[str, Any]) -> dict[str, Any]:
    """Tria una acció legal per a `view`: veu qualsevol aposta, si no juga la primera carta.

    El bot `dummy` pot cantar truc o envit en qualsevol moment: la resposta de
    l'humà ha de mirar `legal_actions`, no assumir que sempre pot jugar carta.
    """
    kinds: dict[str, dict[str, Any]] = {action["kind"]: action for action in view["legal_actions"]}
    if "accept_truc" in kinds:
        return kinds["accept_truc"]
    if "accept_envit" in kinds:
        return kinds["accept_envit"]
    return next(action for action in view["legal_actions"] if action["kind"] == "play_card")


def test_a_human_plays_a_whole_game_against_a_bot_over_the_wire(client: TestClient) -> None:
    """La prova d'acceptació de la fita: es pot jugar contra la màquina sol."""
    with client.websocket_connect("/ws/taula") as human:
        _join_with_opponent(human, "Anna", "dummy")
        view = _drain_to_view(human)

        for _ in range(400):
            if view["game_winner"] is not None:
                break
            if view["your_turn"]:
                human.send_json({"type": "player_action", "action": _respond(view)})
                view = _drain_to_view(human)
            else:  # pragma: no cover - depèn de qui reparteix primer
                pytest.fail("mai no hauria de ser el torn de l'humà mentre s'espera el bot")
        else:  # pragma: no cover - només si la partida no s'acaba mai
            pytest.fail("la partida no ha arribat mai a la puntuació objectiu")

        assert view["phase"] == "game_over"
        assert view["game_winner"] is not None
        # Cap carta oculta del bot no ha travessat mai la connexió humana.
        assert len(view["holding"]) <= 3


def test_the_bot_never_gets_anything_but_the_projected_view(client: TestClient) -> None:
    """El bot es condueix amb `GameSession.view()`/`submit()`, mai amb l'estat intern.

    Es comprova indirectament: si el bot tingués accés a `GameState` en lloc de
    `PlayerView`, `RandomAgent` no canviaria de comportament (no mira els
    tipus), però qualsevol agent que sí que ho fes trencaria aquí en rebre una
    vista amb `opponent_card_count` en lloc de cartes senceres. La prova de
    conformitat de tipus real és `cli/tests/test_agent_seat.py`; aquí només
    es comprova que la partida avança sense error i sense filtrar cartes.
    """
    with client.websocket_connect("/ws/taula") as human:
        _join_with_opponent(human, "Anna", "dummy")
        view = _drain_to_view(human)
        assert "holdings" not in view  # el camp intern, en plural, mai hi surt
        assert "dealt" not in view
