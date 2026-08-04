"""Proves de la censura.

La propietat que importa és una: **la vista d'un seient no conté mai cap carta
de l'altre que encara sigui a la seva mà**. No es prova amb un parell d'estats
triats, sinó recorrent partides senceres i comprovant-la a cada pas.
"""

from random import Random

import pytest

from truc_engine.betting import envit_value, truc_value
from truc_engine.cards import Card
from truc_engine.deal import new_game, start_hand
from truc_engine.envit import best_envit
from truc_engine.rules import apply_action, legal_actions
from truc_engine.state import ACTIVE_PHASES, NUM_SEATS, GameState, Phase, opponent
from truc_referee.projection import project


def _seeded(seed: int) -> Random:
    return Random(seed)


def _states_of_a_whole_game(seed: int, target_score: int = 4) -> list[GameState]:
    """Tots els estats pels quals passa una partida jugada a l'atzar."""
    rng = _seeded(seed)
    state = new_game(rng, target_score=target_score)
    seen = [state]
    while state.phase is not Phase.GAME_OVER:
        if state.phase is Phase.HAND_OVER:
            state = start_hand(state, rng)
        else:
            state = apply_action(state, rng.choice(legal_actions(state)))
        seen.append(state)
    return seen


@pytest.mark.parametrize("seed", range(25))
def test_a_view_never_contains_a_card_still_in_the_opponents_hand(seed: int) -> None:
    for state in _states_of_a_whole_game(seed):
        for seat in range(NUM_SEATS):
            view = project(state, seat, game_id="g")
            hidden = set(state.holdings[opponent(seat)])
            leaked = hidden & set(view.holding)
            assert not leaked, f"la vista del seient {seat} filtra {leaked}"


def _revealed_at_showdown(state: GameState) -> set[Card]:
    """Les cartes que el recompte dels envits ja ha fet públiques, si n'hi ha.

    Excepció deliberada a la censura: si hi ha hagut un recompte acceptat, les
    cartes que s'hi mostren es fan públiques (game-rules.md, «El tancament de
    la mà»), encara que no s'haguessin arribat a jugar i seguissin, doncs, a
    `holdings`.
    """
    showdown = state.envit_showdown
    if showdown is None:
        return set()
    revealed = set(showdown.opener_pair)
    if showdown.responder_pair is not None:
        revealed.update(showdown.responder_pair)
    return revealed


@pytest.mark.parametrize("seed", range(25))
def test_the_serialised_view_never_mentions_a_hidden_card(seed: int) -> None:
    """La comprovació de debò: sobre el JSON que surt pel cable."""
    for state in _states_of_a_whole_game(seed):
        revealed = _revealed_at_showdown(state)
        for seat in range(NUM_SEATS):
            wire = project(state, seat, game_id="g").model_dump_json()
            for card in state.holdings[opponent(seat)]:
                if card in revealed:
                    continue
                assert card.model_dump_json() not in wire


@pytest.mark.parametrize("seed", range(25))
def test_a_lost_showdown_never_reveals_the_losing_pair(seed: int) -> None:
    """Si el rival perd l'envit, no n'ensenya la parella: `responder_pair` és `None`."""
    for state in _states_of_a_whole_game(seed):
        showdown = state.envit_showdown
        if showdown is None or showdown.winner != showdown.opener:
            continue
        assert showdown.responder_pair is None
        assert showdown.responder_value is None


def test_a_view_shows_your_own_cards_in_full() -> None:
    state = new_game(_seeded(1))
    for seat in range(NUM_SEATS):
        assert project(state, seat, game_id="g").holding == state.holdings[seat]


def test_a_view_shows_how_many_cards_the_opponent_holds() -> None:
    for state in _states_of_a_whole_game(2):
        for seat in range(NUM_SEATS):
            view = project(state, seat, game_id="g")
            assert view.opponent_card_count == len(state.holdings[opponent(seat)])


def test_only_the_seat_to_act_is_told_it_is_its_turn() -> None:
    """`Phase.PLAYING` i `Phase.TRUC_BETTING` són les úniques fases amb algú a qui li toca."""
    for state in _states_of_a_whole_game(3):
        turns = [project(state, seat, game_id="g").your_turn for seat in range(NUM_SEATS)]
        expected = 1 if state.phase in ACTIVE_PHASES else 0
        assert sum(turns) == expected


def test_legal_actions_are_only_sent_to_whoever_can_act() -> None:
    for state in _states_of_a_whole_game(4):
        for seat in range(NUM_SEATS):
            view = project(state, seat, game_id="g")
            if view.your_turn:
                assert set(view.legal_actions) == set(legal_actions(state))
            else:
                assert view.legal_actions == ()


def test_resolved_tricks_and_the_current_trick_are_public() -> None:
    """El que ja s'ha vist damunt la taula no es censura."""
    for state in _states_of_a_whole_game(5):
        for seat in range(NUM_SEATS):
            view = project(state, seat, game_id="g")
            assert view.tricks == state.tricks
            assert view.current_trick == state.current_trick


def test_public_scoreboard_fields_match_the_state() -> None:
    for state in _states_of_a_whole_game(6):
        view = project(state, 0, game_id="partida-x")
        assert view.game_id == "partida-x"
        assert view.scores == state.scores
        assert view.target_score == state.target_score
        assert view.hand_number == state.hand_number
        assert view.phase is state.phase
        assert view.game_winner == state.game_winner


def test_the_bet_in_play_is_public_to_both_seats() -> None:
    """El nivell de l'aposta i el que val no es censuren: s'han cantat en veu alta."""
    for state in _states_of_a_whole_game(7):
        for seat in range(NUM_SEATS):
            view = project(state, seat, game_id="g")
            assert view.truc_level is state.truc_level
            assert view.pending_truc is state.pending_truc
            assert view.truc_value == truc_value(state.truc_level, state.target_score)
            if state.pending_truc is None:
                assert view.pending_truc_value is None
            else:
                assert view.pending_truc_value == truc_value(state.pending_truc, state.target_score)


def test_the_envit_in_play_is_public_to_both_seats() -> None:
    """El nivell dels envits i el que valen no es censuren: s'han cantat en veu alta."""
    for state in _states_of_a_whole_game(9):
        for seat in range(NUM_SEATS):
            view = project(state, seat, game_id="g")
            assert view.envit_level is state.envit_level
            assert view.pending_envit is state.pending_envit
            assert view.envit_opener == state.envit_opener
            assert view.envit_value == envit_value(
                state.envit_level, state.target_score, state.scores
            )
            if state.pending_envit is None:
                assert view.pending_envit_value is None
            else:
                assert view.pending_envit_value == envit_value(
                    state.pending_envit, state.target_score, state.scores
                )


def test_your_envit_is_computed_from_your_own_dealt_cards_only() -> None:
    for state in _states_of_a_whole_game(11):
        for seat in range(NUM_SEATS):
            view = project(state, seat, game_id="g")
            assert view.your_envit == best_envit(state.dealt[seat])
            assert set(view.your_envit.cards) <= set(state.dealt[seat])


def test_hand_and_game_settlement_fields_match_the_state() -> None:
    for state in _states_of_a_whole_game(12):
        view = project(state, 0, game_id="g")
        assert view.truc_winner == state.truc_winner
        assert view.truc_points == state.truc_points
        assert view.envit_winner == state.envit_winner
        assert view.envit_points == state.envit_points
        assert view.envit_showdown == state.envit_showdown
