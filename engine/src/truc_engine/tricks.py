"""Resolució d'una bassa.

Vegeu «Dinàmica del joc» a [docs/game-rules.md](../../../docs/game-rules.md).
"""

from truc_engine.hierarchy import strength
from truc_engine.state import PlayedCard, Seat


def resolve_trick(played: tuple[PlayedCard, ...]) -> Seat | None:
    """Qui guanya una bassa completa, o `None` si acaba en empat.

    Guanya la carta més forta, és a dir la que ocupa la posició més petita de
    la jerarquia. Si les dues cartes comparteixen posició, la bassa empata.
    """
    best = min(played, key=lambda entry: strength(entry.card))
    tied = [entry for entry in played if strength(entry.card) == strength(best.card)]
    if len(tied) > 1:
        return None
    return best.seat
