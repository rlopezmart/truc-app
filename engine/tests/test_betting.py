"""Proves de l'escala del truc: `betting.py` i les accions d'aposta a `rules.py`.

La taula de valors i les sis regles de dinàmica són a la secció «Apostes en el
truc» de [docs/game-rules.md](../../../docs/game-rules.md). Aquest fitxer les
compara línia a línia, igual que `test_hierarchy.py` fa amb la jerarquia de
cartes.
"""

import pytest
from engine.tests.conftest import card, make_state, seeded

from truc_engine.actions import (
    AcceptEnvit,
    AcceptTruc,
    Action,
    DeclineEnvit,
    DeclineTruc,
    PlayCard,
    RaiseEnvit,
    RaiseTruc,
)
from truc_engine.betting import (
    ENVIT_LADDER,
    ENVIT_POINTS,
    TRUC_LADDER,
    TRUC_POINTS,
    EnvitLevel,
    TrucLevel,
    declined_envit_level,
    envit_raises,
    envit_value,
    next_truc,
    truc_value,
)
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


def test_raise_truc_describes_itself_by_level() -> None:
    assert str(RaiseTruc(level=TrucLevel.TRUC)) == "canta truc"
    assert str(RaiseTruc(level=TrucLevel.RETRUC)) == "canta retruc"
    assert str(RaiseTruc(level=TrucLevel.VAL_NOU)) == "canta val nou"
    assert str(RaiseTruc(level=TrucLevel.VAL_TOT)) == "canta val tot"


def test_accept_and_decline_truc_describe_themselves() -> None:
    assert str(AcceptTruc()) == "veu el truc"
    assert str(DeclineTruc()) == "no veu el truc"


def test_raise_envit_describes_itself_by_level() -> None:
    assert str(RaiseEnvit(level=EnvitLevel.ENVIT)) == "canta envit"
    assert str(RaiseEnvit(level=EnvitLevel.JO_ENVIT)) == "canta jo envit"
    assert str(RaiseEnvit(level=EnvitLevel.DOS_MES)) == "canta dos mes"
    assert str(RaiseEnvit(level=EnvitLevel.LA_FALTA)) == "canta envit la falta"


def test_accept_and_decline_envit_describe_themselves() -> None:
    assert str(AcceptEnvit()) == "veu l'envit"
    assert str(DeclineEnvit()) == "no veu l'envit"


# --------------------------------------------------------------------------
# L'escala dels envits.
# --------------------------------------------------------------------------


def test_the_envit_ladder_matches_the_table_in_the_rules() -> None:
    assert ENVIT_LADDER == (
        EnvitLevel.NONE,
        EnvitLevel.UN_PUNT,
        EnvitLevel.ENVIT,
        EnvitLevel.JO_ENVIT,
        EnvitLevel.DOS_MES,
        EnvitLevel.LA_FALTA,
    )
    assert ENVIT_POINTS[EnvitLevel.NONE] == 0
    assert ENVIT_POINTS[EnvitLevel.UN_PUNT] == 1
    assert ENVIT_POINTS[EnvitLevel.ENVIT] == 2
    assert ENVIT_POINTS[EnvitLevel.JO_ENVIT] == 4
    assert ENVIT_POINTS[EnvitLevel.DOS_MES] == 6


def _raises(
    level: EnvitLevel, *, target_score: int = 24, scores: tuple[int, int] = (0, 0)
) -> tuple[EnvitLevel, ...]:
    return envit_raises(level, target_score=target_score, scores=scores)


def test_envit_raises_never_offers_the_fictional_un_punt_rung() -> None:
    for level in (EnvitLevel.NONE, EnvitLevel.UN_PUNT, EnvitLevel.ENVIT, EnvitLevel.JO_ENVIT):
        assert EnvitLevel.UN_PUNT not in _raises(level)


def test_envit_raises_offers_every_rung_above_including_non_gradual_ones() -> None:
    """A diferència del truc, es pot saltar directament a qualsevol graó superior."""
    assert _raises(EnvitLevel.NONE) == (
        EnvitLevel.ENVIT,
        EnvitLevel.JO_ENVIT,
        EnvitLevel.DOS_MES,
        EnvitLevel.LA_FALTA,
    )
    assert _raises(EnvitLevel.ENVIT) == (
        EnvitLevel.JO_ENVIT,
        EnvitLevel.DOS_MES,
        EnvitLevel.LA_FALTA,
    )
    assert _raises(EnvitLevel.LA_FALTA) == ()


def test_la_falta_is_worth_the_difference_to_the_target_score() -> None:
    assert envit_value(EnvitLevel.LA_FALTA, target_score=24, scores=(12, 5)) == 12
    assert envit_value(EnvitLevel.LA_FALTA, target_score=24, scores=(5, 12)) == 12


def test_la_falta_can_be_worth_less_than_dos_mes_near_the_end_of_the_game() -> None:
    """El graó més alt per posició no ho és necessàriament per valor."""
    value = envit_value(EnvitLevel.LA_FALTA, target_score=24, scores=(22, 20))
    assert value == 2
    assert value < ENVIT_POINTS[EnvitLevel.DOS_MES]


def test_envit_raises_drops_fixed_rungs_worth_at_least_la_falta() -> None:
    """Si la falta val 3, ni jo envit (4) ni dos mes (6) es poden cantar."""
    assert envit_value(EnvitLevel.LA_FALTA, target_score=24, scores=(21, 10)) == 3
    assert _raises(EnvitLevel.NONE, scores=(21, 10)) == (
        EnvitLevel.ENVIT,
        EnvitLevel.LA_FALTA,
    )


def test_envit_raises_drops_a_rung_tied_with_la_falta() -> None:
    """«Igual o inferior» exclou també l'empat: dos mes val 6, com la falta."""
    assert envit_value(EnvitLevel.LA_FALTA, target_score=24, scores=(18, 10)) == 6
    assert _raises(EnvitLevel.NONE, scores=(18, 10)) == (
        EnvitLevel.ENVIT,
        EnvitLevel.JO_ENVIT,
        EnvitLevel.LA_FALTA,
    )


def test_envit_raises_keeps_only_la_falta_when_it_is_worth_the_least() -> None:
    assert envit_value(EnvitLevel.LA_FALTA, target_score=24, scores=(23, 10)) == 1
    assert _raises(EnvitLevel.NONE, scores=(23, 10)) == (EnvitLevel.LA_FALTA,)


def test_envit_raises_caps_a_counter_raise_too() -> None:
    """El límit també s'aplica en respondre, no només en obrir la ronda."""
    assert _raises(EnvitLevel.ENVIT, scores=(21, 10)) == (EnvitLevel.LA_FALTA,)


def test_declined_envit_level_is_un_punt_only_for_the_first_proposal() -> None:
    assert declined_envit_level(EnvitLevel.NONE) is EnvitLevel.UN_PUNT
    assert declined_envit_level(EnvitLevel.ENVIT) is EnvitLevel.ENVIT
    assert declined_envit_level(EnvitLevel.DOS_MES) is EnvitLevel.DOS_MES


# --------------------------------------------------------------------------
# L'escala en si: taula de valors i graó següent.
# --------------------------------------------------------------------------


def test_the_ladder_matches_the_table_in_the_rules() -> None:
    """Transcripció literal de la taula d'«Apostes en el truc»."""
    assert TRUC_LADDER == (
        TrucLevel.NONE,
        TrucLevel.TRUC,
        TrucLevel.RETRUC,
        TrucLevel.VAL_NOU,
        TrucLevel.VAL_TOT,
    )
    assert TRUC_POINTS[TrucLevel.NONE] == 1
    assert TRUC_POINTS[TrucLevel.TRUC] == 3
    assert TRUC_POINTS[TrucLevel.RETRUC] == 6
    assert TRUC_POINTS[TrucLevel.VAL_NOU] == 9


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        (TrucLevel.NONE, TrucLevel.TRUC),
        (TrucLevel.TRUC, TrucLevel.RETRUC),
        (TrucLevel.RETRUC, TrucLevel.VAL_NOU),
        (TrucLevel.VAL_NOU, TrucLevel.VAL_TOT),
    ],
)
def test_next_truc_moves_one_rung_at_a_time(level: TrucLevel, expected: TrucLevel) -> None:
    assert next_truc(level) == expected


def test_next_truc_is_none_once_the_ladder_is_exhausted() -> None:
    assert next_truc(TrucLevel.VAL_TOT) is None


def test_val_tot_is_worth_the_target_score() -> None:
    assert truc_value(TrucLevel.VAL_TOT, target_score=24) == 24
    assert truc_value(TrucLevel.VAL_TOT, target_score=6) == 6


@pytest.mark.parametrize(
    ("level", "points"),
    [
        (TrucLevel.NONE, 1),
        (TrucLevel.TRUC, 3),
        (TrucLevel.RETRUC, 6),
        (TrucLevel.VAL_NOU, 9),
    ],
)
def test_truc_value_of_the_fixed_rungs_ignores_the_target_score(
    level: TrucLevel, points: int
) -> None:
    assert truc_value(level, target_score=24) == points
    assert truc_value(level, target_score=6) == points


# --------------------------------------------------------------------------
# legal_actions a Phase.TRUC_BETTING
# --------------------------------------------------------------------------


def test_a_pending_truc_offers_accept_decline_and_the_next_rung() -> None:
    # `envit_opener` ja assignat perquè la finestra d'envits (test_rules.py)
    # no s'interfereixi amb aquesta prova, centrada només en l'escala del truc.
    state = make_state(
        holdings=((_ONZE_BASTOS,), (_DEU_OROS,)),
        phase=Phase.TRUC_BETTING,
        pending_truc=TrucLevel.TRUC,
        truc_opener=0,
        last_truc_raiser=0,
        to_act=1,
        envit_opener=1,
    )
    assert set(legal_actions(state)) == {
        AcceptTruc(),
        DeclineTruc(),
        RaiseTruc(level=TrucLevel.RETRUC),
    }


def test_a_pending_truc_at_the_top_of_the_ladder_cannot_be_raised_further() -> None:
    state = make_state(
        holdings=((_ONZE_BASTOS,), (_DEU_OROS,)),
        phase=Phase.TRUC_BETTING,
        pending_truc=TrucLevel.VAL_TOT,
        truc_opener=0,
        last_truc_raiser=0,
        to_act=1,
    )
    assert set(legal_actions(state)) == {AcceptTruc(), DeclineTruc()}


# --------------------------------------------------------------------------
# Cantar i veure.
# --------------------------------------------------------------------------


def test_raising_moves_to_betting_and_passes_the_turn() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = apply_action(state, RaiseTruc(level=TrucLevel.TRUC))
    assert after.phase is Phase.TRUC_BETTING
    assert after.pending_truc is TrucLevel.TRUC
    assert after.truc_opener == 0
    assert after.last_truc_raiser == 0
    assert after.to_act == 1
    # Ningú no ha jugat cap carta encara: l'aposta no toca la mà de ningú.
    assert after.holdings == state.holdings


def test_accepting_raises_the_value_and_gives_the_turn_back_to_the_opener() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(state, RaiseTruc(level=TrucLevel.TRUC), AcceptTruc())
    assert after.phase is Phase.PLAYING
    assert after.truc_level is TrucLevel.TRUC
    assert after.pending_truc is None
    assert after.truc_opener is None
    assert after.to_act == 0
    # Qui ha cantat manté el bloqueig fins que l'altre pugi.
    assert after.last_truc_raiser == 0
    assert not any(isinstance(action, RaiseTruc) for action in legal_actions(after))


def test_the_opener_must_play_a_card_after_an_accept() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(state, RaiseTruc(level=TrucLevel.TRUC), AcceptTruc())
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
    assert RaiseTruc(level=TrucLevel.TRUC) in legal_actions(after)


# --------------------------------------------------------------------------
# Contrapujades i bloqueig d'alternança.
# --------------------------------------------------------------------------


def test_raises_must_be_gradual() -> None:
    """No es pot pujar a un graó que no sigui l'immediatament superior."""
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    with pytest.raises(IllegalActionError):
        apply_action(state, RaiseTruc(level=TrucLevel.RETRUC))


def test_a_counter_raise_hands_the_decision_back() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(state, RaiseTruc(level=TrucLevel.TRUC), RaiseTruc(level=TrucLevel.RETRUC))
    assert after.phase is Phase.TRUC_BETTING
    assert after.pending_truc is TrucLevel.RETRUC
    assert after.truc_opener == 0  # qui ha obert la ronda no canvia amb una contrapujada
    assert after.last_truc_raiser == 1
    assert after.to_act == 0


def test_whoever_raises_cannot_raise_again_until_the_other_does() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(state, RaiseTruc(level=TrucLevel.TRUC), AcceptTruc())
    assert after.to_act == 0
    assert not any(isinstance(action, RaiseTruc) for action in legal_actions(after))


def test_a_full_chain_of_counter_raises_reaches_val_tot() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    after = _apply(
        state,
        RaiseTruc(level=TrucLevel.TRUC),
        RaiseTruc(level=TrucLevel.RETRUC),
        RaiseTruc(level=TrucLevel.VAL_NOU),
        RaiseTruc(level=TrucLevel.VAL_TOT),
    )
    assert after.pending_truc is TrucLevel.VAL_TOT
    assert not any(isinstance(action, RaiseTruc) for action in legal_actions(after))


# --------------------------------------------------------------------------
# No veure: la mà s'acaba i es paga el graó ja acceptat.
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("truc_level", "pending_truc", "points"),
    [
        (TrucLevel.NONE, TrucLevel.TRUC, 1),
        (TrucLevel.TRUC, TrucLevel.RETRUC, 3),
        (TrucLevel.RETRUC, TrucLevel.VAL_NOU, 6),
        (TrucLevel.VAL_NOU, TrucLevel.VAL_TOT, 9),
    ],
)
def test_declining_pays_the_value_the_truc_had_before_the_unaccepted_raise(
    truc_level: TrucLevel, pending_truc: TrucLevel, points: int
) -> None:
    """`truc_level` és el graó ja acceptat; `pending_truc` és la pujada rebutjada."""
    state = make_state(
        holdings=((_ONZE_BASTOS,), (_DEU_OROS,)),
        phase=Phase.TRUC_BETTING,
        truc_level=truc_level,
        pending_truc=pending_truc,
        truc_opener=0,
        last_truc_raiser=0,
        to_act=1,
        scores=(0, 0),
    )
    after = apply_action(state, DeclineTruc())
    assert after.phase is Phase.HAND_OVER
    assert after.truc_winner == 0
    assert after.scores == (points, 0)


def test_declining_ends_the_hand_without_playing_the_remaining_cards() -> None:
    state = make_state(
        holdings=((_ONZE_BASTOS, _TRES_OROS), (_DEU_OROS, _TRES_COPES)),
        to_act=0,
        scores=(0, 0),
    )
    after = _apply(state, RaiseTruc(level=TrucLevel.TRUC), DeclineTruc())
    assert after.phase is Phase.HAND_OVER
    assert after.truc_winner == 0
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
    after = _apply(state, RaiseTruc(level=TrucLevel.TRUC), DeclineTruc())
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
        RaiseTruc(level=TrucLevel.TRUC),
        RaiseTruc(level=TrucLevel.RETRUC),
        RaiseTruc(level=TrucLevel.VAL_NOU),
        RaiseTruc(level=TrucLevel.VAL_TOT),
        AcceptTruc(),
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
    state = apply_action(state, RaiseTruc(level=TrucLevel.TRUC))
    state = apply_action(state, AcceptTruc())
    assert state.truc_level is TrucLevel.TRUC

    # Qui té el torn ha de jugar les tres cartes perquè la mà s'acabi de veres.
    while state.phase is Phase.PLAYING:
        playable = [a for a in legal_actions(state) if isinstance(a, PlayCard)]
        state = apply_action(state, playable[0])
    assert state.phase is Phase.HAND_OVER

    state = start_hand(state, rng)
    assert state.truc_level is TrucLevel.NONE
    assert state.pending_truc is None
    assert state.truc_opener is None
    assert state.last_truc_raiser is None


# --------------------------------------------------------------------------
# Immutabilitat.
# --------------------------------------------------------------------------


def test_applying_a_bet_action_does_not_mutate_the_state_it_receives() -> None:
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), to_act=0)
    before = state.model_dump()
    apply_action(state, RaiseTruc(level=TrucLevel.TRUC))
    assert state.model_dump() == before
