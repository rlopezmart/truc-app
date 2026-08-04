"""Proves de la sessió de partida."""

from random import Random

import pytest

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
from truc_engine.errors import IllegalActionError
from truc_engine.state import NUM_SEATS, Phase, opponent
from truc_referee.messages import EventKind, GameEvent
from truc_referee.session import GameFullError, GameSession


def _session(seed: int = 0, target_score: int = 4) -> GameSession:
    return GameSession("g", Random(seed), target_score=target_score)


def _play_one_legal_card(session: GameSession) -> tuple[EventKind, ...]:
    seat = session.state.to_act
    card = session.state.holdings[seat][0]
    return tuple(event.kind for event in session.submit(seat, PlayCard(card=card)))


# --------------------------------------------------------------------------
# Seients
# --------------------------------------------------------------------------


def test_seats_are_handed_out_in_order() -> None:
    session = _session()
    assert session.join("Anna") == 0
    assert session.join("Bernat") == 1
    assert session.is_full


def test_a_third_player_is_turned_away() -> None:
    session = _session()
    session.join()
    session.join()
    with pytest.raises(GameFullError):
        session.join()


def test_leaving_frees_the_seat_without_touching_the_game() -> None:
    session = _session()
    session.join("Anna")
    session.join("Bernat")
    state_before = session.state
    session.leave(0)
    assert not session.is_full
    assert session.join("Carles") == 0
    assert session.state == state_before


def test_players_without_a_name_get_a_default_one() -> None:
    session = _session()
    session.join()
    assert session.name_of(0) == "Jugador 1"


# --------------------------------------------------------------------------
# Accions
# --------------------------------------------------------------------------


def test_acting_out_of_turn_is_rejected_and_changes_nothing() -> None:
    session = _session()
    session.join("Anna")
    session.join("Bernat")
    waiting = opponent(session.state.to_act)
    card = session.state.holdings[waiting][0]
    before = session.state

    with pytest.raises(IllegalActionError, match="No és el torn"):
        session.submit(waiting, PlayCard(card=card))
    assert session.state == before


def test_playing_a_card_you_do_not_hold_is_rejected_and_changes_nothing() -> None:
    session = _session()
    seat = session.state.to_act
    stolen = session.state.holdings[opponent(seat)][0]
    before = session.state

    with pytest.raises(IllegalActionError):
        session.submit(seat, PlayCard(card=stolen))
    assert session.state == before


def test_playing_a_card_reports_it() -> None:
    session = _session()
    assert _play_one_legal_card(session) == (EventKind.CARD_PLAYED,)


def test_completing_a_trick_reports_the_trick() -> None:
    session = _session()
    _play_one_legal_card(session)
    kinds = _play_one_legal_card(session)
    assert kinds[0] is EventKind.CARD_PLAYED
    assert EventKind.TRICK_RESOLVED in kinds


def test_a_finished_hand_is_reported_and_the_next_one_dealt() -> None:
    session = _session()
    kinds: tuple[EventKind, ...] = ()
    while EventKind.HAND_RESOLVED not in kinds:
        kinds = _play_one_legal_card(session)

    assert EventKind.HAND_DEALT in kinds
    # La sessió deixa la partida a punt de jugar, no aturada.
    assert session.state.phase is Phase.PLAYING
    assert session.state.hand_number == 2
    assert sum(session.state.scores) == 1


def test_the_lead_rotates_between_hands() -> None:
    session = _session()
    first_leader = session.state.hand_leader
    kinds: tuple[EventKind, ...] = ()
    while EventKind.HAND_RESOLVED not in kinds:
        kinds = _play_one_legal_card(session)
    assert session.state.hand_leader == opponent(first_leader)


def test_a_game_runs_to_the_target_score_and_then_refuses_actions() -> None:
    session = _session(target_score=2)
    kinds: tuple[EventKind, ...] = ()
    while EventKind.GAME_RESOLVED not in kinds:
        kinds = _play_one_legal_card(session)

    assert session.state.phase is Phase.GAME_OVER
    assert session.state.game_winner is not None
    assert max(session.state.scores) == 2
    # Un cop acabada, la sessió no deixa jugar res més.
    assert EventKind.HAND_DEALT not in kinds
    with pytest.raises(IllegalActionError, match="no s'accepten accions"):
        _play_one_legal_card(session)


def test_events_carry_a_readable_message() -> None:
    session = _session()
    session.join("Anna")
    seat = session.state.to_act
    card = session.state.holdings[seat][0]
    events = session.submit(seat, PlayCard(card=card))
    assert events[0].message.endswith(f"juga {card}.")


def test_the_session_view_is_the_censored_one() -> None:
    session = _session()
    for seat in range(NUM_SEATS):
        view = session.view(seat)
        assert view.seat == seat
        assert view.holding == session.state.holdings[seat]
        assert set(view.holding) & set(session.state.holdings[opponent(seat)]) == set()


# --------------------------------------------------------------------------
# Apostes
# --------------------------------------------------------------------------


def test_raising_reports_a_bet_raised_event() -> None:
    session = _session()
    seat = session.state.to_act
    events = session.submit(seat, RaiseTruc(level=TrucLevel.TRUC))
    assert [event.kind for event in events] == [EventKind.TRUC_RAISED]
    assert events[0].seat == seat
    assert events[0].truc is TrucLevel.TRUC
    assert events[0].message.endswith("canta truc.")


def test_accepting_reports_a_bet_accepted_event_with_its_value() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseTruc(level=TrucLevel.TRUC))
    events = session.submit(opponent(seat), AcceptTruc())
    assert [event.kind for event in events] == [EventKind.TRUC_ACCEPTED]
    assert events[0].truc is TrucLevel.TRUC
    assert "3 punts" in events[0].message
    assert session.state.truc_level is TrucLevel.TRUC


def test_last_truc_raiser_is_visible_to_both_seats() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseTruc(level=TrucLevel.TRUC))
    session.submit(opponent(seat), AcceptTruc())
    for watcher in range(NUM_SEATS):
        assert session.view(watcher).last_truc_raiser == seat


def test_only_the_responder_can_act_while_a_bet_is_pending() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseTruc(level=TrucLevel.TRUC))
    before = session.state
    with pytest.raises(IllegalActionError, match="No és el torn"):
        session.submit(seat, AcceptTruc())
    assert session.state == before


def test_declining_reports_a_bet_declined_event_and_ends_the_hand() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseTruc(level=TrucLevel.TRUC))
    events = session.submit(opponent(seat), DeclineTruc())
    kinds = [event.kind for event in events]
    assert kinds[0] is EventKind.TRUC_DECLINED
    assert EventKind.HAND_RESOLVED in kinds
    assert EventKind.HAND_DEALT in kinds

    resolved = next(event for event in events if event.kind is EventKind.HAND_RESOLVED)
    assert resolved.winner == seat
    assert resolved.points == 1
    assert resolved.message.endswith("suma 1 punt (1-0).") or resolved.message.endswith(
        "suma 1 punt (0-1)."
    )


def test_hand_resolved_reports_the_actual_points_won_with_a_bet_in_play() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseTruc(level=TrucLevel.TRUC))
    session.submit(opponent(seat), AcceptTruc())

    events: tuple[GameEvent, ...] = ()
    while not any(event.kind is EventKind.HAND_RESOLVED for event in events):
        card = session.state.holdings[session.state.to_act][0]
        events = session.submit(session.state.to_act, PlayCard(card=card))

    resolved = next(event for event in events if event.kind is EventKind.HAND_RESOLVED)
    assert resolved.points == 3
    assert "suma 3 punts" in resolved.message
    assert sum(session.state.scores) == 3


# --------------------------------------------------------------------------
# Envits
# --------------------------------------------------------------------------


def test_raising_an_envit_reports_an_envit_raised_event() -> None:
    session = _session()
    seat = session.state.to_act
    events = session.submit(seat, RaiseEnvit(level=EnvitLevel.ENVIT))
    assert [event.kind for event in events] == [EventKind.ENVIT_RAISED]
    assert events[0].seat == seat
    assert events[0].envit is EnvitLevel.ENVIT
    assert events[0].message.endswith("canta envit.")


def test_accepting_an_envit_reports_an_envit_accepted_event_with_its_value() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseEnvit(level=EnvitLevel.ENVIT))
    events = session.submit(opponent(seat), AcceptEnvit())
    assert [event.kind for event in events] == [EventKind.ENVIT_ACCEPTED]
    assert events[0].envit is EnvitLevel.ENVIT
    assert "2 punts" in events[0].message
    assert session.state.envit_level is EnvitLevel.ENVIT


def test_declining_an_envit_reports_declined_and_does_not_end_the_hand() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseEnvit(level=EnvitLevel.ENVIT))
    events = session.submit(opponent(seat), DeclineEnvit())
    assert [event.kind for event in events] == [EventKind.ENVIT_DECLINED]
    assert session.state.phase is Phase.PLAYING
    assert session.state.envit_declined_by == opponent(seat)


def test_a_declined_envit_stays_visible_to_both_seats_for_the_rest_of_the_hand() -> None:
    """Regression: ai/agent-approaches.md §2. Sense `envit_declined_by` a la
    vista, la resta de la mà es juga a cegues sobre si els punts de l'envit ja
    estan guanyats o encara es deuen al tancament."""
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseEnvit(level=EnvitLevel.ENVIT))
    session.submit(opponent(seat), DeclineEnvit())

    for watcher in range(NUM_SEATS):
        assert session.view(watcher).envit_declined_by == opponent(seat)

    session.submit(session.state.to_act, RaiseTruc(level=TrucLevel.TRUC))
    for watcher in range(NUM_SEATS):
        assert session.view(watcher).envit_declined_by == opponent(seat)


def test_an_accepted_envit_is_resolved_before_the_hand_when_it_closes() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseEnvit(level=EnvitLevel.ENVIT))
    session.submit(opponent(seat), AcceptEnvit())

    events: tuple[GameEvent, ...] = ()
    while not any(event.kind is EventKind.HAND_RESOLVED for event in events):
        card = session.state.holdings[session.state.to_act][0]
        events = session.submit(session.state.to_act, PlayCard(card=card))

    kinds = [event.kind for event in events]
    assert kinds.index(EventKind.ENVIT_RESOLVED) < kinds.index(EventKind.HAND_RESOLVED)

    resolved = next(event for event in events if event.kind is EventKind.ENVIT_RESOLVED)
    assert resolved.points == 2
    assert resolved.winner is not None
    assert resolved.showdown is not None
    assert resolved.showdown.opener_value >= 0


def test_a_declined_envit_is_paid_when_the_hand_eventually_closes() -> None:
    session = _session()
    seat = session.state.to_act
    session.submit(seat, RaiseEnvit(level=EnvitLevel.ENVIT))
    session.submit(opponent(seat), DeclineEnvit())

    events: tuple[GameEvent, ...] = ()
    while not any(event.kind is EventKind.HAND_RESOLVED for event in events):
        card = session.state.holdings[session.state.to_act][0]
        events = session.submit(session.state.to_act, PlayCard(card=card))

    resolved = next(event for event in events if event.kind is EventKind.ENVIT_RESOLVED)
    assert resolved.winner == seat
    assert resolved.points == 1  # primera proposta rebutjada: envit un punt
    assert resolved.showdown is None  # rebutjada: ningú ensenya res
