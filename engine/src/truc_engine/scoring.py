"""Qui guanya la mà, i quan queda decidida.

Transcripció directa de les cinc condicions de «Dinàmica del joc» a
[docs/game-rules.md](../../../docs/game-rules.md). Estan escrites una per una,
en lloc de reduir-les a una taula de casos, perquè es puguin comparar amb el
document línia a línia.
"""

from truc_engine.state import NUM_SEATS, Seat, Trick

type TrickResults = tuple[Seat | None, ...]
"""El resultat de cada bassa jugada: el seient guanyador, o `None` si empat."""


def trick_results(tricks: tuple[Trick, ...]) -> TrickResults:
    """Els resultats de les basses ja resoltes, en ordre."""
    return tuple(trick.winner for trick in tricks)


def _wins_hand(seat: Seat, results: TrickResults, hand_leader: Seat) -> bool:
    """Si aquest seient ja té guanyada la mà amb les basses jugades fins ara."""
    wins = [index for index, result in enumerate(results) if result == seat]
    ties = [index for index, result in enumerate(results) if result is None]

    # Guanyar dues basses.
    if len(wins) >= 2:
        return True
    # Guanyar la primera bassa i empatar-ne una altra.
    if 0 in wins and ties:
        return True
    # Empatar la primera bassa i guanyar-ne la segona.
    if 0 in ties and 1 in wins:
        return True
    # Empatar les dues primeres basses i guanyar-ne la tercera.
    if 0 in ties and 1 in ties and 2 in wins:
        return True
    # Empatar les tres basses i haver començat a la primera.
    return len(ties) == NUM_SEATS + 1 and seat == hand_leader


def hand_winner(results: TrickResults, hand_leader: Seat) -> Seat | None:
    """Qui ha guanyat la mà, o `None` si encara no està decidida.

    Retornar `None` vol dir «cal jugar una altra bassa». Un cop jugades les
    tres basses el resultat sempre queda decidit, cosa que comprova
    `test_scoring.py` recorrent totes les seqüències possibles.
    """
    winners = [seat for seat in range(NUM_SEATS) if _wins_hand(seat, results, hand_leader)]
    if not winners:
        return None
    if len(winners) > 1:  # pragma: no cover - impossible, però val més petar
        msg = (
            f"Les regles donen la mà a més d'un seient alhora: {winners} amb "
            f"basses {results} i mà de {hand_leader}."
        )
        raise RuntimeError(msg)
    return winners[0]
