"""La censura de l'estat abans d'enviar-lo a un client.

**Aquest és l'únic lloc del projecte on es construeix un `PlayerView`**
(invariant 4 de `CLAUDE.md` i invariant de docs/ws-protocol.md). El servidor
projecta; el client no filtra res. Si mai cal que un client vegi alguna cosa
nova, es canvia aquí i enlloc més.

Què és públic i què no és una regla del joc (decisió 013 de docs/decisions.md):
la censura de debò viu a `truc_engine.project_seat()`. Aquest mòdul només hi
afegeix `type` i `game_id`, que són transport, no censura.
"""

from truc_engine.state import GameState, Seat
from truc_engine.view import project_seat
from truc_referee.messages import PlayerView


def project(state: GameState, seat: Seat, *, game_id: str) -> PlayerView:
    """La vista de `seat` sobre `state`, amb `game_id` afegit pel transport."""
    return PlayerView(game_id=game_id, **project_seat(state, seat).model_dump())
