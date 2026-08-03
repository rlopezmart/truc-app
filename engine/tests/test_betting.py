"""Proves de l'escala del truc: `betting.py` i les accions d'aposta a `rules.py`.

La taula de valors i les sis regles de dinàmica són a la secció «Apostes en el
truc» de [docs/game-rules.md](../../../docs/game-rules.md). Aquest fitxer les
compara línia a línia, igual que `test_hierarchy.py` fa amb la jerarquia de
cartes.
"""

import pytest
from engine.tests.conftest import card, make_state, seeded

from truc_engine.actions import Accept, Action, Decline, PlayCard, RaiseBet
from truc_engine.betting import BET_LADDER, BET_POINTS, BetLevel, bet_value, next_bet
from truc_engine.cards import Rank, Suit
from truc_engine.deal import new_game, start_hand
from truc_engine.errors import IllegalActionError
from truc_engine.rules import apply_action, legal_actions
from truc_engine.state import GameState, Phase

_ONZE_BASTOS = card(Rank.ONZE, Suit.BASTOS)  # posició 1
_DEU_OROS = card(Rank.DEU, Suit.OROS)  # posició 2
_AS_ESPASES = card(Rank.AS, Suit.ESPASES)  # posició 3
_TRES_OROS = card(Rank.TRES, Suit.OROS)  # posició 7
_TRES_COPES = card(Rank.TRES, Suit.COPES)  # posició 7


def _apply(state: GameState, *actions: Action) -> GameState:
    """Aplica una seqüència d'accions, cartes o apostes, en ordre."""
    for action in actions:
        state = apply_action(state, action)
    return state


# --------------------------------------------------------------------------
# Com es descriuen les accions com a text.
# --------------------------------------------------------------------------


def test_raise_bet_describes_itself_by_level() -> None:
    assert str(RaiseBet(level=BetLevel.TRUC)) == "canta truc"
    assert str(RaiseBet(level=BetLevel.RETRUC)) == "canta retruc"
    assert str(RaiseBet(level=BetLevel.VAL_NOU)) == "canta val nou"
    assert str(RaiseBet(level=BetLevel.VAL_TOT)) == "canta val tot"


def test_accept_and_decline_describe_themselves() -> None:
    assert str(Accept()) == "veu"
    assert str(Decline()) == "no veu"


# --------------------------------------------------------------------------
# L'escala en si: taula de valors i graó següent.
# --------------------------------------------------------------------------


def test_the_ladder_matches_the_table_in_the_rules() -> None:
    """Transcripció literal de la taula d'«Apostes en el truc»."""
    assert BET_LADDER == (
        BetLevel.NONE,
        BetLevel.TRUC,
        BetLevel.RETRUC,
        BetLevel.VAL_NOU,
        BetLevel.VAL_TOT,
    )
    assert BET_POINTS[BetLevel.NONE] == 1
    assert BET_POINTS[BetLevel.TRUC] == 3
    assert BET_POINTS[BetLevel.RETRUC] == 6
    assert BET_POINTS[BetLevel.VAL_NOU] == 9


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        (BetLevel.NONE, BetLevel.TRUC),
        (BetLevel.TRUC, BetLevel.RETRUC),
        (BetLevel.RETRUC, BetLevel.VAL_NOU),
        (BetLevel.VAL_NOU, BetLevel.VAL_TOT),
    ],
)
def test_next_bet_moves_one_rung_at_a_time(level: BetLevel, expected: BetLevel) -> None:
    assert next_bet(level) == expected


def test_next_bet_is_none_once_the_ladder_is_exhausted() -> None:
    assert next_bet(BetLevel.VAL_TOT) is None


def test_val_tot_is_worth_the_target_score() -> None:
    assert bet_value(BetLevel.VAL_TOT, target_score=24) == 24
    assert bet_value(BetLevel.VAL_TOT, target_score=6) == 6


@pytest.mark.parametrize(
    ("level", "points"),
    [
        (BetLevel.NONE, 1),
        (BetLevel.TRUC, 3),
        (BetLevel.RETRUC, 6),
        (BetLevel.VAL_NOU, 9),
    ],
)
def test_bet_value_of_the_fixed_rungs_ignores_the_target_score(
    level: BetLevel, points: int
) -> None:
    assert bet_value(level, target_score=24) == points
    assert bet_value(level, target_score=6) == points


# --------------------------------------------------------------------------
# legal_actions a Phase.BETTING
# --------------------------------------------------------------------------


def test_a_pending_bet_offers_accept_decline_and_the_next_rung() -> None:
    state = make_state(
        holdings=((_ONZE_BASTOS,), (_DEU_OROS,)),
        phase=Phase.BETTING,
        pending_bet=BetLevel.TRUC,
        bet_opener=0,
        last_raiser=0,
        to_act=1,
    )
    assert set(legal_actions(state)) == {
        Accept(),
        Decline(),
        RaiseBet(level=BetLevel.RETRUC),
    }


def test_a_pending_bet_at_the_top_of_the_ladder_cannot_be_raised_further() -> None:
    state = make_state(
        holdings=((_ONZE_BASTOS,), (_DEU_OROS,)),
        phase=Phase.BETTING,
        pending_bet=BetLevel.VAL_TOT,
        bet_opener=0,
        last_raiser=0,
        to_act=1,
    )
    assert set(legal_actions(state)) == {Accept(), Decline()}


# --------------------------------------------------------------------------
# Cantar i veure.
# --------------------------------------------------------------------------


def test_raising_moves_to_betting_and_passes_the_turn() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = apply_action(state, RaiseBet(level=BetLevel.TRUC))
    assert after.phase is Phase.BETTING
    assert after.pending_bet is BetLevel.TRUC
    assert after.bet_opener == 0
    assert after.last_raiser == 0
    assert after.to_act == 1
    # Ningú no ha jugat cap carta encara: l'aposta no toca la mà de ningú.
    assert after.holdings == state.holdings


def test_accepting_raises_the_value_and_gives_the_turn_back_to_the_opener() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(state, RaiseBet(level=BetLevel.TRUC), Accept())
    assert after.phase is Phase.PLAYING
    assert after.bet_level is BetLevel.TRUC
    assert after.pending_bet is None
    assert after.bet_opener is None
    assert after.to_act == 0
    # Qui ha cantat manté el bloqueig fins que l'altre pugi.
    assert after.last_raiser == 0
    assert not any(isinstance(action, RaiseBet) for action in legal_actions(after))


def test_the_opener_must_play_a_card_after_an_accept() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(state, RaiseBet(level=BetLevel.TRUC), Accept())
    playable = {a for a in legal_actions(after) if isinstance(a, PlayCard)}
    assert playable == {PlayCard(card=_ONZE_BASTOS)}


def test_a_raise_can_come_before_the_second_card_of_an_incomplete_trick() -> None:
    """Pujar és legal en el propi torn abans de jugar carta, en qualsevol bassa."""
    state = make_state(
        holdings=((_ONZE_BASTOS, _TRES_OROS), (_DEU_OROS, _TRES_COPES)),
        to_act=0,
    )
    after = _apply(state, PlayCard(card=_ONZE_BASTOS))
    assert after.to_act == 1
    assert RaiseBet(level=BetLevel.TRUC) in legal_actions(after)


# --------------------------------------------------------------------------
# Contrapujades i bloqueig d'alternança.
# --------------------------------------------------------------------------


def test_raises_must_be_gradual() -> None:
    """No es pot pujar a un graó que no sigui l'immediatament superior."""
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    with pytest.raises(IllegalActionError):
        apply_action(state, RaiseBet(level=BetLevel.RETRUC))


def test_a_counter_raise_hands_the_decision_back() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(state, RaiseBet(level=BetLevel.TRUC), RaiseBet(level=BetLevel.RETRUC))
    assert after.phase is Phase.BETTING
    assert after.pending_bet is BetLevel.RETRUC
    assert after.bet_opener == 0  # qui ha obert la ronda no canvia amb una contrapujada
    assert after.last_raiser == 1
    assert after.to_act == 0


def test_whoever_raises_cannot_raise_again_until_the_other_does() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(state, RaiseBet(level=BetLevel.TRUC), Accept())
    assert after.to_act == 0
    assert not any(isinstance(action, RaiseBet) for action in legal_actions(after))


def test_a_full_chain_of_counter_raises_reaches_val_tot() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(
        state,
        RaiseBet(level=BetLevel.TRUC),
        RaiseBet(level=BetLevel.RETRUC),
        RaiseBet(level=BetLevel.VAL_NOU),
        RaiseBet(level=BetLevel.VAL_TOT),
    )
    assert after.pending_bet is BetLevel.VAL_TOT
    assert not any(isinstance(action, RaiseBet) for action in legal_actions(after))


# --------------------------------------------------------------------------
# No veure: la mà s'acaba i es paga el graó ja acceptat.
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("bet_level", "pending_bet", "points"),
    [
        (BetLevel.NONE, BetLevel.TRUC, 1),
        (BetLevel.TRUC, BetLevel.RETRUC, 3),
        (BetLevel.RETRUC, BetLevel.VAL_NOU, 6),
        (BetLevel.VAL_NOU, BetLevel.VAL_TOT, 9),
    ],
)
def test_declining_pays_the_value_the_truc_had_before_the_unaccepted_raise(
    bet_level: BetLevel, pending_bet: BetLevel, points: int
) -> None:
    """`bet_level` és el graó ja acceptat; `pending_bet` és la pujada rebutjada."""
    state = make_state(
        holdings=((_ONZE_BASTOS,), (_DEU_OROS,)),
        phase=Phase.BETTING,
        bet_level=bet_level,
        pending_bet=pending_bet,
        bet_opener=0,
        last_raiser=0,
        to_act=1,
        scores=(0, 0),
    )
    after = apply_action(state, Decline())
    assert after.phase is Phase.HAND_OVER
    assert after.hand_winner == 0
    assert after.scores == (points, 0)


def test_declining_ends_the_hand_without_playing_the_remaining_cards() -> None:
    state = make_state(
        holdings=((_ONZE_BASTOS, _TRES_OROS), (_DEU_OROS, _TRES_COPES)),
        to_act=0,
        scores=(0, 0),
    )
    after = _apply(state, RaiseBet(level=BetLevel.TRUC), Decline())
    assert after.phase is Phase.HAND_OVER
    assert after.hand_winner == 0
    assert after.scores == (1, 0)
    # Ningú no ha jugat cap carta: la mà s'acaba abans que ningú en tregui cap.
    assert after.holdings == ((_ONZE_BASTOS, _TRES_OROS), (_DEU_OROS, _TRES_COPES))


def test_a_card_already_on_the_table_survives_a_decline() -> None:
    """Una carta jugada abans de la pujada no desapareix quan la mà s'acaba."""
    state = make_state(
        holdings=((_ONZE_BASTOS, _TRES_OROS), (_DEU_OROS, _TRES_COPES)),
        to_act=0,
    )
    state = _apply(state, PlayCard(card=_ONZE_BASTOS))
    after = _apply(state, RaiseBet(level=BetLevel.TRUC), Decline())
    assert after.phase is Phase.HAND_OVER
    assert after.current_trick == (state.current_trick[0],)


def test_val_tot_accepted_and_won_ends_the_game() -> None:
    """Seient 0 guanya les dues basses amb cartes més fortes que les de l'1."""
    state = make_state(
        holdings=((_ONZE_BASTOS, _AS_ESPASES), (_DEU_OROS, _TRES_OROS)),
        hand_leader=0,
        to_act=0,
        scores=(0, 0),
        target_score=6,
    )
    after = _apply(
        state,
        RaiseBet(level=BetLevel.TRUC),
        RaiseBet(level=BetLevel.RETRUC),
        RaiseBet(level=BetLevel.VAL_NOU),
        RaiseBet(level=BetLevel.VAL_TOT),
        Accept(),
        PlayCard(card=_ONZE_BASTOS),
        PlayCard(card=_DEU_OROS),
        PlayCard(card=_AS_ESPASES),
        PlayCard(card=_TRES_OROS),
    )
    assert after.phase is Phase.GAME_OVER
    assert after.game_winner == 0
    assert after.scores == (6, 0)


# --------------------------------------------------------------------------
# Reinicialització entre mans.
# --------------------------------------------------------------------------


def test_betting_state_resets_between_hands() -> None:
    rng = seeded(0)
    state = new_game(rng, target_score=24)
    state = apply_action(state, RaiseBet(level=BetLevel.TRUC))
    state = apply_action(state, Accept())
    assert state.bet_level is BetLevel.TRUC

    # Qui té el torn ha de jugar les tres cartes perquè la mà s'acabi de veres.
    while state.phase is Phase.PLAYING:
        playable = [a for a in legal_actions(state) if isinstance(a, PlayCard)]
        state = apply_action(state, playable[0])
    assert state.phase is Phase.HAND_OVER

    state = start_hand(state, rng)
    assert state.bet_level is BetLevel.NONE
    assert state.pending_bet is None
    assert state.bet_opener is None
    assert state.last_raiser is None


# --------------------------------------------------------------------------
# Immutabilitat.
# --------------------------------------------------------------------------


def test_applying_a_bet_action_does_not_mutate_the_state_it_receives() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    before = state.model_dump()
    apply_action(state, RaiseBet(level=BetLevel.TRUC))
    assert state.model_dump() == before
