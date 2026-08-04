"""Proves de `project()`.

La censura de debò —quina carta és pública, quina no— viu a
`truc_engine.project_seat()` i es prova a `engine/tests/test_view.py`
(decisió 013 de docs/decisions.md). Aquí només queda comprovar que `project()`
hi afegeix bé `game_id` i que el resultat coincideix camp a camp amb
`project_seat()`.
"""

from random import Random

from truc_engine.deal import new_game
from truc_engine.state import NUM_SEATS
from truc_engine.view import SeatView, project_seat
from truc_referee.projection import project


def test_project_adds_the_game_id() -> None:
    state = new_game(Random(1))
    view = project(state, 0, game_id="partida-x")
    assert view.game_id == "partida-x"
    assert view.type == "player_view"


def test_project_matches_project_seat_field_by_field() -> None:
    state = new_game(Random(2))
    for seat in range(NUM_SEATS):
        seat_view = project_seat(state, seat)
        wire_view = project(state, seat, game_id="g")
        for field in SeatView.model_fields:
            assert getattr(wire_view, field) == getattr(seat_view, field), field
