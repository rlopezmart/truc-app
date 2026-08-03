"""Proves de la sessió de partida."""

from random import Random

import pytest

from truc_engine.actions import PlayCard
from truc_engine.errors import IllegalActionError
from truc_engine.state import NUM_SEATS, Phase, opponent
from truc_referee.messages import EventKind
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
