"""Proves de `choose_action`: quin número o lletra tria quina acció.

Simula el teclat substituint `ask()` per una funció que respon d'una llista
fixa, sense aixecar cap fil de veritat.
"""

import asyncio
from collections.abc import Sequence

import pytest

from truc_cli import main as cli_main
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
from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.cards import Card, Rank, Suit
from truc_engine.envit import EnvitPair
from truc_engine.state import Phase
from truc_referee.messages import PlayerView

_ONZE_BASTOS = Card(rank=Rank.ONZE, suit=Suit.BASTOS)
_TRES_COPES = Card(rank=Rank.TRES, suit=Suit.COPES)
_DEFAULT_ENVIT = EnvitPair(cards=(_ONZE_BASTOS, _TRES_COPES), value=8)


def _view(
    *,
    legal_actions: tuple[Action, ...],
    phase: Phase = Phase.PLAYING,
    pending_truc: TrucLevel | None = None,
    pending_envit: EnvitLevel | None = None,
) -> PlayerView:
    return PlayerView(
        game_id="taula",
        seat=0,
        holding=(_ONZE_BASTOS, _TRES_COPES),
        opponent_card_count=3,
        current_trick=(),
        tricks=(),
        scores=(0, 0),
        target_score=24,
        hand_number=1,
        hand_leader=0,
        leader=0,
        to_act=0,
        phase=phase,
        truc_level=TrucLevel.NONE,
        pending_truc=pending_truc,
        truc_value=1,
        pending_truc_value=None if pending_truc is None else 3,
        envit_level=EnvitLevel.NONE,
        pending_envit=pending_envit,
        envit_value=0,
        pending_envit_value=None if pending_envit is None else 4,
        envit_opener=None,
        envit_declined_by=None,
        last_truc_raiser=None,
        your_envit=_DEFAULT_ENVIT,
        your_turn=True,
        legal_actions=legal_actions,
        truc_winner=None,
        truc_points=None,
        envit_winner=None,
        envit_points=None,
        envit_showdown=None,
        game_winner=None,
    )


def _choose(monkeypatch: pytest.MonkeyPatch, answers: Sequence[str], view: PlayerView) -> Action:
    """Simula el teclat amb `answers`, una resposta per pregunta feta."""
    responses = iter(answers)

    async def fake_ask(prompt: str) -> str:
        return next(responses)

    monkeypatch.setattr(cli_main, "ask", fake_ask)
    return asyncio.run(cli_main.choose_action(view))


def test_a_number_picks_the_matching_card(monkeypatch: pytest.MonkeyPatch) -> None:
    legal = (PlayCard(card=_ONZE_BASTOS), PlayCard(card=_TRES_COPES))
    action = _choose(monkeypatch, ["2"], _view(legal_actions=legal))
    assert action == PlayCard(card=_TRES_COPES)


def test_the_letter_t_raises_the_bet_while_playing(monkeypatch: pytest.MonkeyPatch) -> None:
    legal = (PlayCard(card=_ONZE_BASTOS), RaiseTruc(level=TrucLevel.TRUC))
    action = _choose(monkeypatch, ["t"], _view(legal_actions=legal))
    assert action == RaiseTruc(level=TrucLevel.TRUC)


def test_the_letter_r_raises_the_bet_while_responding(monkeypatch: pytest.MonkeyPatch) -> None:
    legal = (AcceptTruc(), DeclineTruc(), RaiseTruc(level=TrucLevel.RETRUC))
    view = _view(legal_actions=legal, phase=Phase.TRUC_BETTING, pending_truc=TrucLevel.TRUC)
    action = _choose(monkeypatch, ["r"], view)
    assert action == RaiseTruc(level=TrucLevel.RETRUC)


def test_v_and_n_accept_or_decline(monkeypatch: pytest.MonkeyPatch) -> None:
    legal = (AcceptTruc(), DeclineTruc())
    view = _view(legal_actions=legal, phase=Phase.TRUC_BETTING, pending_truc=TrucLevel.TRUC)
    assert _choose(monkeypatch, ["v"], view) == AcceptTruc()
    assert _choose(monkeypatch, ["n"], view) == DeclineTruc()


def test_an_unavailable_letter_is_rejected_and_asks_again(monkeypatch: pytest.MonkeyPatch) -> None:
    """`r` no és cap opció aquí: no hi ha cap pujada legal amb l'aposta a val tot."""
    legal = (AcceptTruc(), DeclineTruc())
    view = _view(legal_actions=legal, phase=Phase.TRUC_BETTING, pending_truc=TrucLevel.VAL_TOT)
    action = _choose(monkeypatch, ["r", "v"], view)
    assert action == AcceptTruc()


def test_invalid_input_is_rejected_and_asks_again(monkeypatch: pytest.MonkeyPatch) -> None:
    legal = (PlayCard(card=_ONZE_BASTOS),)
    action = _choose(monkeypatch, ["9", "abc", "1"], _view(legal_actions=legal))
    assert action == PlayCard(card=_ONZE_BASTOS)


def test_the_answer_is_case_insensitive(monkeypatch: pytest.MonkeyPatch) -> None:
    legal = (PlayCard(card=_ONZE_BASTOS), RaiseTruc(level=TrucLevel.TRUC))
    action = _choose(monkeypatch, ["T"], _view(legal_actions=legal))
    assert action == RaiseTruc(level=TrucLevel.TRUC)


# --------------------------------------------------------------------------
# Envits: una lletra pròpia per graó, perquè poden sortir-ne diverses alhora.
# --------------------------------------------------------------------------


def test_each_envit_rung_has_its_own_letter(monkeypatch: pytest.MonkeyPatch) -> None:
    legal = (
        PlayCard(card=_ONZE_BASTOS),
        RaiseEnvit(level=EnvitLevel.ENVIT),
        RaiseEnvit(level=EnvitLevel.JO_ENVIT),
        RaiseEnvit(level=EnvitLevel.DOS_MES),
        RaiseEnvit(level=EnvitLevel.LA_FALTA),
    )
    view = _view(legal_actions=legal)
    assert _choose(monkeypatch, ["e"], view) == RaiseEnvit(level=EnvitLevel.ENVIT)
    assert _choose(monkeypatch, ["j"], view) == RaiseEnvit(level=EnvitLevel.JO_ENVIT)
    assert _choose(monkeypatch, ["d"], view) == RaiseEnvit(level=EnvitLevel.DOS_MES)
    assert _choose(monkeypatch, ["f"], view) == RaiseEnvit(level=EnvitLevel.LA_FALTA)


def test_v_and_n_accept_or_decline_an_envit(monkeypatch: pytest.MonkeyPatch) -> None:
    legal = (AcceptEnvit(), DeclineEnvit())
    view = _view(legal_actions=legal, phase=Phase.ENVIT_BETTING, pending_envit=EnvitLevel.ENVIT)
    assert _choose(monkeypatch, ["v"], view) == AcceptEnvit()
    assert _choose(monkeypatch, ["n"], view) == DeclineEnvit()


def test_envidar_is_available_alongside_playing_a_card(monkeypatch: pytest.MonkeyPatch) -> None:
    """L'excepció i el primer torn normal tenen en comú que envidar convivia
    amb altres opcions: aquí amb jugar carta."""
    legal = (
        PlayCard(card=_ONZE_BASTOS),
        PlayCard(card=_TRES_COPES),
        RaiseEnvit(level=EnvitLevel.ENVIT),
    )
    action = _choose(monkeypatch, ["e"], _view(legal_actions=legal))
    assert action == RaiseEnvit(level=EnvitLevel.ENVIT)
