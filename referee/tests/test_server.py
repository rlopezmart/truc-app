"""Proves del servidor, amb WebSockets de debò.

Aquestes proves són la comprovació d'extrem a extrem de la frontera de
seguretat: no miren l'estat intern del servidor sinó **el que arriba per cada
connexió**, que és l'únic que un client pot veure de veritat.
"""

from collections.abc import Iterator
from random import Random
from typing import Any

import pytest
from fastapi import WebSocketDisconnect
from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession

from truc_referee.server import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Un servidor amb llavor fixa, perquè reparteixi sempre igual."""
    app = create_app(rng_factory=lambda: Random(20260803), target_score=2)
    with TestClient(app) as test_client:
        yield test_client


def _join(
    socket: WebSocketTestSession, name: str, *, target_score: int | None = None
) -> dict[str, Any]:
    payload: dict[str, Any] = {"type": "join_game", "game_id": "taula", "player_name": name}
    if target_score is not None:
        payload["target_score"] = target_score
    socket.send_json(payload)
    welcome: dict[str, Any] = socket.receive_json()
    return welcome


def _drain_to_view(socket: WebSocketTestSession) -> dict[str, Any]:
    """Consumeix esdeveniments fins a la propera vista.

    Peta de seguida si el servidor rebutja l'acció: sense això, una acció que
    la prova donava per legal però ja no ho és es queda esperant per sempre
    una vista que no arribarà mai, en lloc de fallar amb un missatge clar.
    """
    while True:
        message: dict[str, Any] = socket.receive_json()
        if message["type"] == "action_rejected":
            pytest.fail(f"el servidor ha rebutjat l'acció: {message['reason']}")
        if message["type"] == "player_view":
            return message


def _drain_events_and_view(
    socket: WebSocketTestSession,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Com `_drain_to_view`, però es queda també amb els `game_event` pel camí."""
    events: list[dict[str, Any]] = []
    while True:
        message: dict[str, Any] = socket.receive_json()
        if message["type"] == "action_rejected":
            pytest.fail(f"el servidor ha rebutjat l'acció: {message['reason']}")
        if message["type"] == "player_view":
            return events, message
        if message["type"] == "game_event":
            events.append(message)


def test_health_reports_the_server_is_up(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_the_first_two_players_get_one_seat_each(client: TestClient) -> None:
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        assert _join(first, "Anna")["seat"] == 0
        assert _join(second, "Bernat")["seat"] == 1


def test_a_third_player_is_turned_away(client: TestClient) -> None:
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
        client.websocket_connect("/ws/taula") as third,
    ):
        _join(first, "Anna")
        _join(second, "Bernat")
        third.send_json({"type": "join_game", "game_id": "taula"})
        rejection = third.receive_json()
        assert rejection["type"] == "action_rejected"
        assert "seients ocupats" in rejection["reason"]


def test_the_first_message_must_be_a_join(client: TestClient) -> None:
    with client.websocket_connect("/ws/taula") as socket:
        socket.send_json(
            {
                "type": "player_action",
                "action": {"kind": "play_card", "card": {"rank": 1, "suit": "espases"}},
            }
        )
        rejection = socket.receive_json()
        assert rejection["type"] == "action_rejected"
        assert "JoinGame" in rejection["reason"]


def test_gibberish_is_rejected_without_dropping_the_connection(client: TestClient) -> None:
    with client.websocket_connect("/ws/taula") as socket:
        _join(socket, "Anna")
        socket.send_json({"type": "no_existeix"})
        rejection = socket.receive_json()
        assert rejection["type"] == "action_rejected"
        # La connexió segueix viva i continua responent.
        socket.send_json({"type": "tampoc_existeix"})
        assert socket.receive_json()["type"] == "action_rejected"


def test_nothing_is_playable_until_both_seats_are_taken(client: TestClient) -> None:
    with client.websocket_connect("/ws/taula") as socket:
        _join(socket, "Anna")
        socket.send_json(
            {
                "type": "player_action",
                "action": {"kind": "play_card", "card": {"rank": 1, "suit": "espases"}},
            }
        )
        rejection = socket.receive_json()
        assert rejection["type"] == "action_rejected"
        assert "S'espera l'altre jugador" in rejection["reason"]


def test_each_seat_only_ever_receives_its_own_cards(client: TestClient) -> None:
    """La prova que importa: es llegeix el que passa pel cable, no el render."""
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        _join(first, "Anna")
        _join(second, "Bernat")

        view_a = _drain_to_view(first)
        view_b = _drain_to_view(second)

        assert view_a["seat"] == 0
        assert view_b["seat"] == 1
        assert len(view_a["holding"]) == 3
        assert len(view_b["holding"]) == 3
        assert view_a["opponent_card_count"] == 3

        # Cap carta d'un no és a la vista de l'altre.
        cards_a = {(card["rank"], card["suit"]) for card in view_a["holding"]}
        cards_b = {(card["rank"], card["suit"]) for card in view_b["holding"]}
        assert not cards_a & cards_b


def test_playing_out_of_turn_is_rejected_and_the_game_does_not_move(
    client: TestClient,
) -> None:
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        _join(first, "Anna")
        _join(second, "Bernat")
        view_a = _drain_to_view(first)
        view_b = _drain_to_view(second)

        waiting, waiting_view = (first, view_a) if not view_a["your_turn"] else (second, view_b)
        waiting.send_json(
            {
                "type": "player_action",
                "action": {"kind": "play_card", "card": waiting_view["holding"][0]},
            }
        )
        rejection = waiting.receive_json()
        assert rejection["type"] == "action_rejected"
        assert "No és el torn" in rejection["reason"]


def test_two_humans_play_a_whole_game_to_the_target_score(client: TestClient) -> None:
    """La prova d'acceptació de la fita: una partida sencera d'1 contra 1."""
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        _join(first, "Anna")
        _join(second, "Bernat")

        sockets = {0: first, 1: second}
        views = {0: _drain_to_view(first), 1: _drain_to_view(second)}
        leaked: list[tuple[int, dict[str, Any]]] = []

        for _ in range(400):
            if views[0]["game_winner"] is not None:
                break

            seat = 0 if views[0]["your_turn"] else 1
            sockets[seat].send_json(
                {
                    "type": "player_action",
                    "action": {
                        "kind": "play_card",
                        "card": views[seat]["holding"][0],
                    },
                }
            )
            views = {0: _drain_to_view(first), 1: _drain_to_view(second)}

            # A cada pas, cap dels dos no veu les cartes de l'altre.
            held = {
                index: {(card["rank"], card["suit"]) for card in views[index]["holding"]}
                for index in (0, 1)
            }
            if held[0] & held[1]:
                leaked.append((seat, views[0]))
        else:  # pragma: no cover - només si la partida no s'acaba mai
            pytest.fail("la partida no ha arribat mai a la puntuació objectiu")

        assert not leaked, "una vista ha filtrat cartes de l'oponent"
        assert views[0]["game_winner"] == views[1]["game_winner"]
        assert max(views[0]["scores"]) == 2
        assert views[0]["phase"] == "game_over"


def test_join_game_sets_the_target_score_of_a_new_game(client: TestClient) -> None:
    """El fixture crea l'app amb `target_score=2`; el `JoinGame` ho pot pujar."""
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        _join(first, "Anna", target_score=7)
        _join(second, "Bernat")
        view = _drain_to_view(first)
        assert view["target_score"] == 7


def test_the_second_players_target_score_is_ignored(client: TestClient) -> None:
    """La partida ja existeix quan seu el segon jugador: el seu valor no compta."""
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        _join(first, "Anna", target_score=7)
        _join(second, "Bernat", target_score=99)
        view = _drain_to_view(first)
        assert view["target_score"] == 7


def test_a_target_score_below_one_does_not_validate(client: TestClient) -> None:
    with client.websocket_connect("/ws/taula") as socket:
        socket.send_json(
            {"type": "join_game", "game_id": "taula", "target_score": 0},
        )
        with pytest.raises(WebSocketDisconnect):
            socket.receive_json()


def test_a_declined_bet_ends_the_hand_over_the_wire(client: TestClient) -> None:
    """Aposta cantada i no vista: la mà s'acaba i el servidor en reparteix una altra."""
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        _join(first, "Anna")
        _join(second, "Bernat")
        sockets = {0: first, 1: second}
        views = {0: _drain_to_view(first), 1: _drain_to_view(second)}

        raiser = 0 if views[0]["your_turn"] else 1
        responder = 1 - raiser
        sockets[raiser].send_json(
            {"type": "player_action", "action": {"kind": "raise_truc", "level": "truc"}}
        )
        views = {0: _drain_to_view(first), 1: _drain_to_view(second)}
        assert views[raiser]["phase"] == "truc_betting"
        assert views[raiser]["pending_truc"] == "truc"
        assert not views[raiser]["your_turn"]
        assert views[responder]["your_turn"]

        sockets[responder].send_json({"type": "player_action", "action": {"kind": "decline_truc"}})
        views = {0: _drain_to_view(first), 1: _drain_to_view(second)}

        # La mà s'ha acabat i el servidor ja n'ha repartit una altra tot sol.
        assert views[0]["phase"] == "playing"
        assert views[0]["hand_number"] == 2
        assert views[0]["scores"][raiser] == 1
        assert views[0]["scores"][responder] == 0
        assert views[0]["truc_level"] == "none"


def test_an_accepted_envit_shows_only_the_minimum_over_the_wire(client: TestClient) -> None:
    """El recompte dels envits arriba pel cable amb la forma exacta que mana la censura:
    l'obridor sempre hi surt, el rival només si guanya.

    Puntuació objectiu pròpia i alta (per damunt del fixture, `target_score=2`):
    amb un objectiu tan baix, *la falta* val tan poc a l'inici que capa quins graons
    es poden cantar (vegeu «Apostes en els envits» a docs/game-rules.md), i aquí
    volem provar el recompte, no aquesta altra regla.
    """
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        _join(first, "Anna", target_score=24)
        _join(second, "Bernat")
        sockets = {0: first, 1: second}
        views = {0: _drain_to_view(first), 1: _drain_to_view(second)}

        opener = 0 if views[0]["your_turn"] else 1
        responder = 1 - opener
        sockets[opener].send_json(
            {"type": "player_action", "action": {"kind": "raise_envit", "level": "envit"}}
        )
        views = {0: _drain_to_view(first), 1: _drain_to_view(second)}
        assert views[opener]["phase"] == "envit_betting"
        assert views[opener]["pending_envit"] == "envit"

        sockets[responder].send_json({"type": "player_action", "action": {"kind": "accept_envit"}})
        views = {0: _drain_to_view(first), 1: _drain_to_view(second)}
        assert views[0]["envit_level"] == "envit"

        # Es juga la mà sencera fins que es tanca, per arribar al recompte.
        showdown: dict[str, Any] | None = None
        for _ in range(20):
            if views[0]["phase"] != "playing":
                break
            seat = 0 if views[0]["your_turn"] else 1
            sockets[seat].send_json(
                {
                    "type": "player_action",
                    "action": {"kind": "play_card", "card": views[seat]["holding"][0]},
                }
            )
            for index in (0, 1):
                events, views[index] = _drain_events_and_view(sockets[index])
                resolved = next((e for e in events if e["kind"] == "envit_resolved"), None)
                if resolved is not None:
                    showdown = resolved["showdown"]

        assert showdown is not None, "no s'ha arribat a resoldre l'envit"
        assert showdown["opener_pair"] is not None
        assert showdown["opener_value"] >= 0
        if showdown["winner"] == showdown["opener"]:
            assert showdown["responder_pair"] is None
            assert showdown["responder_value"] is None
        else:
            assert showdown["responder_pair"] is not None
            assert showdown["responder_value"] is not None
            assert showdown["responder_value"] >= showdown["opener_value"]


def test_the_game_reports_what_happens_along_the_way(client: TestClient) -> None:
    with (
        client.websocket_connect("/ws/taula") as first,
        client.websocket_connect("/ws/taula") as second,
    ):
        _join(first, "Anna")
        _join(second, "Bernat")
        view_a = _drain_to_view(first)
        view_b = _drain_to_view(second)

        seat, socket, view = (0, first, view_a) if view_a["your_turn"] else (1, second, view_b)
        socket.send_json(
            {
                "type": "player_action",
                "action": {"kind": "play_card", "card": view["holding"][0]},
            }
        )
        event = socket.receive_json()
        assert event["type"] == "game_event"
        assert event["kind"] == "card_played"
        assert event["seat"] == seat
        assert "juga" in event["message"]
