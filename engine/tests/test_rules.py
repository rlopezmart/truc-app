"""Proves de `legal_actions()` i `apply_action()`.

Les mans es munten a mà, amb cartes triades, per poder provocar cada situació
de les regles sense dependre de cap llavor.
"""

import pytest
from engine.tests.conftest import card, make_state

from truc_engine.actions import (
    AcceptEnvit,
    AcceptTruc,
    DeclineEnvit,
    DeclineTruc,
    PlayCard,
    RaiseEnvit,
    RaiseTruc,
)
from truc_engine.betting import EnvitLevel, TrucLevel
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
    # A banda de les cartes, sempre es pot cantar truc si ningú ho ha fet
    # encara: vegeu test_betting.py per a les proves de l'escala en si.
    # `envit_opener` tanca la finestra d'envits (test_rules.py més avall) perquè
    # no s'hi interfereixi.
    state = make_state(
        holdings=((_ONZE_BASTOS, _TRES_OROS, _QUATRE_OROS), (_DEU_OROS,)),
        envit_opener=0,
    )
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
    state = make_state(holdings=((_ONZE_BASTOS,), (_DEU_OROS,)), hand_leader=1, envit_opener=1)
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


# --------------------------------------------------------------------------
# La finestra d'envits.
# --------------------------------------------------------------------------

# Una mà completa i coneguda: seient 0 guanya el truc a la segona bassa
# (mateixa seqüència que `test_a_hand_stops_as_soon_as_it_is_decided`).
# Els envits d'aquestes mateixes cartes: seient 0 en fa 35 (onze de bastos +
# deu d'oros, totes dues manilles), seient 1 en fa 29 (quatre de copes + cinc
# de copes, lliguen de pal).
_HOLDINGS_0 = (_ONZE_BASTOS, _DEU_OROS, _CINC_OROS)
_HOLDINGS_1 = (_QUATRE_OROS, _QUATRE_COPES, _CINC_COPES)


def _decided_hand(
    *,
    to_act: int | None = None,
    scores: tuple[int, int] = (0, 0),
    target_score: int = 24,
    phase: Phase = Phase.PLAYING,
    pending_truc: TrucLevel | None = None,
    truc_opener: int | None = None,
    envit_opener: int | None = None,
    envit_level: EnvitLevel = EnvitLevel.NONE,
) -> GameState:
    """L'estat de partida a punt de començar, amb la mà de dalt repartida."""
    return make_state(
        holdings=(_HOLDINGS_0, _HOLDINGS_1),
        dealt=(_HOLDINGS_0, _HOLDINGS_1),
        hand_leader=0,
        to_act=to_act,
        scores=scores,
        target_score=target_score,
        phase=phase,
        pending_truc=pending_truc,
        truc_opener=truc_opener,
        envit_opener=envit_opener,
        envit_level=envit_level,
    )


def test_the_window_is_open_on_the_leaders_first_turn() -> None:
    state = _decided_hand()
    assert RaiseEnvit(level=EnvitLevel.ENVIT) in legal_actions(state)


def test_the_window_stays_open_for_the_other_seat_after_the_first_plays() -> None:
    """Encara no ha jugat cap carta seva: és el seu primer torn."""
    state = _decided_hand()
    state = apply_action(state, PlayCard(card=_ONZE_BASTOS))
    assert RaiseEnvit(level=EnvitLevel.ENVIT) in legal_actions(state)


def test_the_window_closes_from_the_second_trick_onward() -> None:
    state = _decided_hand()
    state = _play(state, _ONZE_BASTOS, _QUATRE_OROS)
    assert len(state.tricks) == 1
    assert not any(isinstance(a, RaiseEnvit) for a in legal_actions(state))


def test_the_window_closes_once_a_truc_is_accepted() -> None:
    state = _decided_hand(to_act=0)
    state = apply_action(state, RaiseTruc(level=TrucLevel.TRUC))
    state = apply_action(state, AcceptTruc())
    assert not any(isinstance(a, RaiseEnvit) for a in legal_actions(state))


def test_the_exception_lets_the_responder_envidar_before_answering_the_first_truc() -> None:
    """L'exemple literal de game-rules.md: el jugador 2 pot envidar abans de
    decidir què fa amb el truc que li acaben de cantar."""
    state = _decided_hand(to_act=0)
    state = apply_action(state, RaiseTruc(level=TrucLevel.TRUC))
    assert state.phase is Phase.TRUC_BETTING
    assert RaiseEnvit(level=EnvitLevel.ENVIT) in legal_actions(state)


def test_the_exception_does_not_apply_to_a_counter_raised_truc() -> None:
    """Un cop el truc s'ha contrapujat a retruc, la finestra torna a tancar-se."""
    state = _decided_hand(to_act=0)
    state = apply_action(state, RaiseTruc(level=TrucLevel.TRUC))
    state = apply_action(state, RaiseTruc(level=TrucLevel.RETRUC))
    assert not any(isinstance(a, RaiseEnvit) for a in legal_actions(state))


def test_the_window_closes_once_the_round_has_been_played() -> None:
    state = _decided_hand(to_act=0)
    state = apply_action(state, RaiseEnvit(level=EnvitLevel.ENVIT))
    state = apply_action(state, DeclineEnvit())
    assert not any(isinstance(a, RaiseEnvit) for a in legal_actions(state))


def test_resolving_a_nested_envit_returns_to_truc_betting() -> None:
    """Truc pendent -> envit (excepció) -> s'accepta -> torna a decidir el truc."""
    state = _decided_hand(to_act=0)
    state = apply_action(state, RaiseTruc(level=TrucLevel.TRUC))  # seient 0 canta truc
    opener = state.to_act  # seient 1, que respon
    state = apply_action(state, RaiseEnvit(level=EnvitLevel.ENVIT))  # seient 1 envida
    assert state.phase is Phase.ENVIT_BETTING
    assert state.pending_truc is TrucLevel.TRUC  # el truc segueix pendent, intacte
    state = apply_action(state, AcceptEnvit())
    assert state.phase is Phase.TRUC_BETTING
    assert state.to_act == opener  # qui havia envidat recupera el torn del truc


# --------------------------------------------------------------------------
# El tancament de la mà: envits abans que truc.
# --------------------------------------------------------------------------


def test_envit_points_are_added_before_truc_points() -> None:
    state = _decided_hand(
        scores=(0, 0), target_score=24, envit_opener=1, envit_level=EnvitLevel.ENVIT
    )
    after = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)

    assert after.phase is Phase.HAND_OVER
    assert after.truc_winner == 0
    assert after.truc_points == 1
    # El seient 1 ha obert l'envit (29); el seient 0 respon i el supera (32).
    assert after.envit_winner == 0
    assert after.envit_points == 2
    assert after.scores == (3, 0)

    showdown = after.envit_showdown
    assert showdown is not None
    assert showdown.opener == 1
    assert showdown.opener_value == 29
    assert showdown.winner == 0
    assert showdown.responder_value == 32
    assert showdown.responder_pair is not None


def test_envit_points_reaching_the_target_skip_the_truc_payout() -> None:
    state = _decided_hand(
        scores=(22, 0), target_score=24, envit_opener=1, envit_level=EnvitLevel.ENVIT
    )
    after = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)

    assert after.phase is Phase.GAME_OVER
    assert after.game_winner == 0
    assert after.envit_points == 2
    assert after.truc_winner == 0  # es continua sabent qui ha guanyat el truc...
    assert after.truc_points == 0  # ...però no s'arriba a pagar
    assert after.scores == (24, 0)


def test_declining_an_envit_does_not_end_the_hand() -> None:
    state = _decided_hand(to_act=0)
    state = apply_action(state, RaiseEnvit(level=EnvitLevel.ENVIT))  # seient 0 envida
    state = apply_action(state, DeclineEnvit())  # seient 1 no ho veu
    assert state.phase is Phase.PLAYING
    assert state.envit_declined_by == 1
    assert state.envit_level is EnvitLevel.UN_PUNT

    after = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)
    assert after.phase is Phase.HAND_OVER
    # Seient 0 ha cantat l'envit i seient 1 no l'ha vist: seient 0 s'emporta
    # l'envit un punt, a més del truc (ningú l'ha apostat: 1 punt).
    assert after.envit_winner == 0
    assert after.envit_points == 1
    assert after.truc_winner == 0
    assert after.truc_points == 1
    assert after.scores == (2, 0)


def test_declining_a_counter_raised_envit_pays_the_previous_rung() -> None:
    """L'exemple literal de game-rules.md: Envit, Dos Mes, no es veu -> es
    paguen els 2 punts de l'Envit, no els 6 del Dos Mes."""
    state = _decided_hand(to_act=0)
    state = apply_action(state, RaiseEnvit(level=EnvitLevel.ENVIT))  # seient 0 envida
    state = apply_action(state, RaiseEnvit(level=EnvitLevel.DOS_MES))  # seient 1 contrapuja
    state = apply_action(state, DeclineEnvit())  # seient 0 no ho veu

    assert state.phase is Phase.PLAYING
    assert state.envit_level is EnvitLevel.ENVIT

    after = _play(state, _ONZE_BASTOS, _QUATRE_OROS, _DEU_OROS, _QUATRE_COPES)
    assert after.envit_winner == 1
    assert after.envit_points == 2
    assert after.scores == (1, 2)


def test_declining_the_truc_still_pays_an_already_accepted_envit_first() -> None:
    state = _decided_hand(
        to_act=1,
        phase=Phase.TRUC_BETTING,
        pending_truc=TrucLevel.TRUC,
        truc_opener=0,
        envit_opener=1,
        envit_level=EnvitLevel.ENVIT,
    )
    after = apply_action(state, DeclineTruc())

    assert after.phase is Phase.HAND_OVER
    # Envit: seient 1 ha obert (29), seient 0 respon i el supera (32).
    assert after.envit_winner == 0
    assert after.envit_points == 2
    # Truc: seient 1 no ha vist la proposta, la guanya seient 0 al valor
    # anterior a la pujada (`TrucLevel.NONE`, 1 punt).
    assert after.truc_winner == 0
    assert after.truc_points == 1
    assert after.scores == (3, 0)
