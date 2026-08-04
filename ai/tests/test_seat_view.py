"""La prova que manté `engine.SeatView` al dia amb el protocol d'`ai`.

Germana de `cli/tests/test_agent_seat.py`, però amb `SeatView` (decisió 013):
si `SeatView` deixa de tenir algun camp que `AgentView` demana, `mypy --strict`
peta aquí abans que enlloc més.
"""

from random import Random

from truc_ai import AgentView, RandomAgent
from truc_engine.deal import new_game
from truc_engine.view import project_seat


def test_a_seat_view_satisfies_the_agent_view_protocol() -> None:
    state = new_game(Random(0))
    view: AgentView = project_seat(state, state.to_act)
    action = RandomAgent(Random(0)).choose_action(view)
    assert action in view.legal_actions
