"""Proves de `legal_actions()` i `apply_action()`.

Les mans es munten a mà, amb cartes triades, per poder provocar cada situació
de les regles sense dependre de cap llavor.
"""

import pytest
from engine.tests.conftest import card, make_state

from truc_engine.actions import PlayCard, RaiseTruc
from truc_engine.betting import TrucLevel
from truc_engine.cards import Card, Rank, Suit
from truc_engine.errors import IllegalActionError
from truc_engine.rules import apply_action, legal_actions
from truc_engine.state import GameState, Phase

# Cartes fortes, cadascuna a la seva posició de la jerarquia.
_ONZE_BASTOS = card(Rank.ONZE, Suit.BASTOS)  # posició 1
_DEU_OROS = card(Rank.DEU, Suit.OROS)  # posició 2
_AS_ESPASES = card(Rank.AS, Suit.ESPASES)  # posició 3

# Els tresos empaten entre ells; els quatres i els cincs, també.
_TRES_OROS = card(Rank.TRES, Suit.OROS)
_TRES_COPES = card(Rank.TRES, Suit.COPES)
_QUATRE_OROS = card(Rank.QUATRE, Suit.OROS)
_QUATRE_COPES = card(Rank.QUATRE, Suit.COPES)
_CINC_OROS = card(Rank.CINC, Suit.OROS)
_CINC_COPES = card(Rank.CINC, Suit.COPES)


def _play(state: GameState, *cards: Card) -> GameState:
    """Aplica una seqüència de cartes, alternant torns segons digui l'estat."""
    for entry in cards:
        state = apply_action(state, PlayCard(card=entry))
    return state


# --------------------------------------------------------------------------
# legal_actions
# --------------------------------------------------------------------------


def test_every_card_in_hand_is_playable() -> None:
    state = make_state(
        holdings=((_ONZE_BASTOS, _TRES_OROS, _QUATRE_OROS), (_DEU_OROS,)),
    )
    # A banda de les cartes, sempre es pot cantar truc si ningú ho ha fet
    # encara: vegeu test_betting.py per a les proves de l'escala en si.
    assert set(legal_actions(state)) == {
        PlayCard(card=_ONZE_BASTOS),
        PlayCard(card=_TRES_OROS),
        PlayCard(card=_QUATRE_OROS),
        RaiseTruc(level=TrucLevel.TRUC),
    }


def test_there_is_no_obligation_to_follow_suit() -> None:
    """El seient 1 té oros a la mà i tot i així pot jugar copes."""
    state = make_state(
        holdings=((_ONZE_BASTOS,), (_TRES_OROS, _TRES_COPES)),
        hand_leader=0,
    )
    state = _play(state, _ONZE_BASTOS)
    assert PlayCard(card=_TRES_COPES) in legal_actions(state)


def test_only_the_seat_to_act_has_legal_actions() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), hand_leader=1)
    assert legal_actions(state) == (
        PlayCard(card=_DEU_OROS),
        RaiseTruc(level=TrucLevel.TRUC),
    )


def test_a_finished_hand_has_no_legal_actions() -> None:
    state = make_state(
        holdings=(
            (_ONZE_BASTOS, _DEU_OROS, _CINC_OROS),
            (_QUATRE_OROS, _QUATRE_COPES, _CINC_COPES),
        ),
    )
    state = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)
    assert state.phase is Phase.HAND_OVER
    assert legal_actions(state) == ()


# --------------------------------------------------------------------------
# apply_action: rebuigs
# --------------------------------------------------------------------------


def test_playing_a_card_you_do_not_hold_is_illegal() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)))
    with pytest.raises(IllegalActionError):
        apply_action(state, PlayCard(card=_AS_ESPASES))


def test_playing_the_opponents_card_is_illegal() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), hand_leader=0)
    with pytest.raises(IllegalActionError):
        apply_action(state, PlayCard(card=_DEU_OROS))


def test_acting_after_the_hand_is_over_is_illegal() -> None:
    state = make_state(
        holdings=(
            (_ONZE_BASTOS, _DEU_OROS, _CINC_OROS),
            (_QUATRE_OROS, _QUATRE_COPES, _CINC_COPES),
        ),
    )
    state = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)
    with pytest.raises(IllegalActionError):
        apply_action(state, PlayCard(card=_CINC_OROS))


# --------------------------------------------------------------------------
# apply_action: efectes
# --------------------------------------------------------------------------


def test_applying_an_action_does_not_mutate_the_state_it_receives() -> None:
    state = make_state(holdings=((_ONZE_BASTOS, _TRES_OROS), (_DEU_OROS, _TRES_COPES)))
    before = state.model_dump()
    apply_action(state, PlayCard(card=_ONZE_BASTOS))
    assert state.model_dump() == before


def test_applying_the_same_action_twice_gives_the_same_result() -> None:
    state = make_state(holdings=((_ONZE_BASTOS, _TRES_OROS), (_DEU_OROS, _TRES_COPES)))
    action = PlayCard(card=_ONZE_BASTOS)
    assert apply_action(state, action) == apply_action(state, action)


def test_the_played_card_leaves_the_hand_and_lands_on_the_table() -> None:
    state = make_state(holdings=((_ONZE_BASTOS, _TRES_OROS), (_DEU_OROS, _TRES_COPES)))
    after = apply_action(state, PlayCard(card=_ONZE_BASTOS))
    assert after.holdings[0] == (_TRES_OROS,)
    assert after.current_trick[0].card == _ONZE_BASTOS
    assert after.current_trick[0].seat == 0
    assert after.to_act == 1


def test_the_trick_winner_leads_the_next_one() -> None:
    state = make_state(
        holdings=((_QUATRE_OROS, _TRES_OROS), (_ONZE_BASTOS, _TRES_COPES)),
        hand_leader=0,
    )
    after = _play(state, _QUATRE_OROS, _ONZE_BASTOS)
    assert after.tricks[0].winner == 1
    assert after.leader == 1
    assert after.to_act == 1


def test_a_tie_does_not_change_who_leads() -> None:
    state = make_state(
        holdings=((_TRES_OROS, _QUATRE_OROS), (_TRES_COPES, _QUATRE_COPES)),
        hand_leader=0,
    )
    after = _play(state, _TRES_OROS, _TRES_COPES)
    assert after.tricks[0].winner is None
    assert after.leader == 0
    assert after.to_act == 0


def test_a_hand_stops_as_soon_as_it_is_decided() -> None:
    """Guanyar la primera bassa i empatar la segona ja tanca la mà."""
    state = make_state(
        holdings=((_ONZE_BASTOS, _TRES_OROS, _CINC_OROS), (_QUATRE_OROS, _TRES_COPES, _CINC_COPES)),
        hand_leader=0,
    )
    after = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _TRES_OROS, _TRES_COPES)
    assert after.phase is Phase.HAND_OVER
    assert after.truc_winner == 0
    assert len(after.tricks) == 2
    # La tercera bassa no s'ha jugat i les cartes segueixen a la mà.
    assert after.holdings == ((_CINC_OROS,), (_CINC_COPES,))


def test_three_tied_tricks_give_the_hand_to_whoever_led_the_first() -> None:
    state = make_state(
        holdings=(
            (_TRES_OROS, _QUATRE_OROS, _CINC_OROS),
            (_TRES_COPES, _QUATRE_COPES, _CINC_COPES),
        ),
        hand_leader=1,
        leader=1,
    )
    after = _play(
        state, _TRES_COPES, _TRES_OROS, _QUATRE_COPES, _QUATRE_OROS, _CINC_COPES, _CINC_OROS
    )
    assert [trick.winner for trick in after.tricks] == [None, None, None]
    assert after.truc_winner == 1
    assert after.scores == (0, 1)


def test_winning_a_hand_scores_exactly_one_point() -> None:
    state = make_state(
        holdings=(
            (_ONZE_BASTOS, _DEU_OROS, _CINC_OROS),
            (_QUATRE_OROS, _QUATRE_COPES, _CINC_COPES),
        ),
        scores=(3, 5),
    )
    after = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)
    assert after.scores == (4, 5)


def test_reaching_the_target_score_ends_the_game() -> None:
    state = make_state(
        holdings=(
            (_ONZE_BASTOS, _DEU_OROS, _CINC_OROS),
            (_QUATRE_OROS, _QUATRE_COPES, _CINC_COPES),
        ),
        scores=(0, 0),
        target_score=1,
    )
    after = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)
    assert after.phase is Phase.GAME_OVER
    assert after.game_winner == 0
    assert legal_actions(after) == ()


def test_a_hand_that_does_not_reach_the_target_only_ends_the_hand() -> None:
    state = make_state(
        holdings=(
            (_ONZE_BASTOS, _DEU_OROS, _CINC_OROS),
            (_QUATRE_OROS, _QUATRE_COPES, _CINC_COPES),
        ),
        target_score=2,
    )
    after = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)
    assert after.phase is Phase.HAND_OVER
    assert after.game_winner is None
