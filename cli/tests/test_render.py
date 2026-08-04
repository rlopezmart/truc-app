"""Proves del dibuix de la taula.

Són funcions pures, així que no cal ni servidor ni connexió. La prova que més
importa és la darrera: el que es pinta no pot contenir res que no vingui de la
vista, perquè la vista ja arriba censurada.
"""

import re

from truc_cli import render
from truc_engine.actions import PlayCard
from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.cards import Card, Rank, Suit
from truc_engine.envit import EnvitPair
from truc_engine.state import Phase, PlayedCard, Trick
from truc_referee.messages import EventKind, GameEvent, PlayerView

_NAMES = ("Anna", "Bernat")

_ONZE_BASTOS = Card(rank=Rank.ONZE, suit=Suit.BASTOS)
_DEU_OROS = Card(rank=Rank.DEU, suit=Suit.OROS)
_TRES_COPES = Card(rank=Rank.TRES, suit=Suit.COPES)
_QUATRE_ESPASES = Card(rank=Rank.QUATRE, suit=Suit.ESPASES)

_DEFAULT_ENVIT = EnvitPair(cards=(_ONZE_BASTOS, _TRES_COPES), value=8)


def _view(
    *,
    seat: int = 0,
    holding: tuple[Card, ...] = (_ONZE_BASTOS, _TRES_COPES),
    current_trick: tuple[PlayedCard, ...] = (),
    tricks: tuple[Trick, ...] = (),
    your_turn: bool = True,
    phase: Phase = Phase.PLAYING,
    scores: tuple[int, int] = (3, 5),
    game_winner: int | None = None,
    truc_level: TrucLevel = TrucLevel.NONE,
    pending_truc: TrucLevel | None = None,
    truc_value: int = 1,
    pending_truc_value: int | None = None,
    envit_level: EnvitLevel = EnvitLevel.NONE,
    pending_envit: EnvitLevel | None = None,
    envit_value: int = 0,
    pending_envit_value: int | None = None,
    envit_declined_by: int | None = None,
    your_envit: EnvitPair = _DEFAULT_ENVIT,
) -> PlayerView:
    return PlayerView(
        game_id="taula",
        seat=seat,
        holding=holding,
        opponent_card_count=2,
        current_trick=current_trick,
        tricks=tricks,
        scores=scores,
        target_score=24,
        hand_number=7,
        hand_leader=0,
        leader=0,
        to_act=seat if your_turn else 1 - seat,
        phase=phase,
        truc_level=truc_level,
        pending_truc=pending_truc,
        truc_value=truc_value,
        pending_truc_value=pending_truc_value,
        envit_level=envit_level,
        pending_envit=pending_envit,
        envit_value=envit_value,
        pending_envit_value=pending_envit_value,
        envit_opener=None,
        envit_declined_by=envit_declined_by,
        last_truc_raiser=None,
        your_envit=your_envit,
        your_turn=your_turn,
        legal_actions=tuple(PlayCard(card=card) for card in holding) if your_turn else (),
        truc_winner=None,
        truc_points=None,
        envit_winner=None,
        envit_points=None,
        envit_showdown=None,
        game_winner=game_winner,
    )


def _view_with_opponent(count: int) -> PlayerView:
    return _view().model_copy(update={"opponent_card_count": count})


def test_a_card_renders_short_and_long() -> None:
    assert render.render_card(_ONZE_BASTOS) == "11b"
    assert render.render_card_long(_ONZE_BASTOS) == "11 de bastos"
    assert render.render_card(_DEU_OROS) == "10o"
    assert render.render_card_long(_QUATRE_ESPASES) == "4 d'espases"


def test_the_scoreboard_shows_both_names_and_the_target() -> None:
    line = render.render_scoreboard(_view(), _NAMES)
    assert "Anna 3 - 5 Bernat" in line
    assert "a 24" in line
    assert "mà 7" in line


def test_the_truc_line_shows_the_current_value() -> None:
    assert "El truc va a 3 punts." in render.render_truc(
        _view(truc_level=TrucLevel.TRUC, truc_value=3)
    )


def test_the_truc_line_uses_the_singular_for_one_point() -> None:
    assert "El truc va a 1 punt." in render.render_truc(_view())


def test_a_pending_truc_is_a_question_to_whoever_must_respond() -> None:
    view = _view(
        your_turn=True,
        phase=Phase.TRUC_BETTING,
        pending_truc=TrucLevel.RETRUC,
        pending_truc_value=6,
    )
    assert "T'han cantat retruc: 6 punts si el veus." in render.render_truc(view)


def test_a_pending_truc_is_a_wait_for_whoever_raised_it() -> None:
    view = _view(
        your_turn=False,
        phase=Phase.TRUC_BETTING,
        pending_truc=TrucLevel.TRUC,
        pending_truc_value=3,
    )
    assert "Has cantat truc: esperant resposta." in render.render_truc(view)


def test_the_envit_line_always_shows_your_own_value() -> None:
    view = _view(your_envit=EnvitPair(cards=(_ONZE_BASTOS, _DEU_OROS), value=35))
    text = render.render_envit(view)
    assert "Els teus envits: 35" in text
    assert "11 de bastos" in text
    assert "10 d'oros" in text


def test_the_envit_line_shows_a_single_card_when_the_pair_does_not_match() -> None:
    """Si la millor parella no lliga, `your_envit.cards` en té només una: no
    s'ha d'inventar-hi una segona carta ni un `+` fantasma."""
    view = _view(your_envit=EnvitPair(cards=(_DEU_OROS,), value=7))
    text = render.render_envit(view)
    assert "Els teus envits: 7 (10 d'oros)." in text
    assert "+" not in text


def test_the_envit_line_says_nothing_about_the_bet_if_nobody_has_envidat() -> None:
    text = render.render_envit(_view())
    assert "Els envits van a" not in text


def test_a_pending_envit_is_a_question_to_whoever_must_respond() -> None:
    view = _view(
        your_turn=True,
        phase=Phase.ENVIT_BETTING,
        pending_envit=EnvitLevel.DOS_MES,
        pending_envit_value=6,
    )
    text = render.render_envit(view)
    assert "T'han cantat dos mes: 6 punts si el veus." in text


def test_a_pending_envit_is_a_wait_for_whoever_raised_it() -> None:
    view = _view(
        your_turn=False,
        phase=Phase.ENVIT_BETTING,
        pending_envit=EnvitLevel.ENVIT,
        pending_envit_value=2,
    )
    text = render.render_envit(view)
    assert "Has cantat envit: esperant resposta." in text


def test_an_accepted_envit_shows_its_value_even_without_a_pending_one() -> None:
    view = _view(envit_level=EnvitLevel.ENVIT, envit_value=2)
    text = render.render_envit(view)
    assert "Els envits van a 2 punts." in text
    assert "No s'ha vist" not in text


def test_a_declined_envit_says_so_instead_of_looking_accepted() -> None:
    """Regression: `envit_level`/`pending_envit` per si sols no distingeixen un
    envit acceptat d'un de rebutjat (ai/agent-approaches.md §2). Sense
    `envit_declined_by` a la vista, aquest text seria idèntic al del test de
    dalt tot i que els punts encara no s'han pagat."""
    view = _view(envit_level=EnvitLevel.UN_PUNT, envit_value=1, envit_declined_by=1)
    text = render.render_envit(view)
    assert "Els envits van a 1 punt." in text
    assert "No s'ha vist: es paguen al tancament de la mà." in text


def test_an_empty_hand_says_so_rather_than_showing_nothing() -> None:
    assert "cap bassa" in render.render_tricks(_view(), _NAMES)
    assert "res encara" in render.render_current_trick(_view(), _NAMES)
    assert "cap carta" in render.render_holding(_view(holding=()))


def test_resolved_tricks_name_their_winner() -> None:
    tricks = (
        Trick(
            played=(
                PlayedCard(seat=0, card=_ONZE_BASTOS),
                PlayedCard(seat=1, card=_QUATRE_ESPASES),
            ),
            winner=0,
        ),
    )
    text = render.render_tricks(_view(tricks=tricks), _NAMES)
    assert "Bassa 1" in text
    assert "guanya Anna" in text


def test_a_tied_trick_is_shown_as_a_tie() -> None:
    tricks = (
        Trick(
            played=(
                PlayedCard(seat=0, card=_TRES_COPES),
                PlayedCard(seat=1, card=Card(rank=Rank.TRES, suit=Suit.OROS)),
            ),
            winner=None,
        ),
    )
    assert "empat" in render.render_tricks(_view(tricks=tricks), _NAMES)


def test_the_current_trick_shows_who_played_what() -> None:
    trick = (PlayedCard(seat=1, card=_DEU_OROS),)
    text = render.render_current_trick(_view(current_trick=trick), _NAMES)
    assert "Bernat" in text
    assert "10 d'oros" in text


def test_the_opponent_card_count_agrees_in_number() -> None:
    assert render.render_opponent(_view_with_opponent(0)) == "A l'altra banda: cap carta."
    assert render.render_opponent(_view_with_opponent(1)) == "A l'altra banda: 1 carta."
    assert render.render_opponent(_view_with_opponent(3)) == "A l'altra banda: 3 cartes."


def test_your_cards_are_numbered_for_picking() -> None:
    text = render.render_holding(_view())
    assert "[1] 11 de bastos" in text
    assert "[2] 3 de copes" in text


def test_the_whole_screen_names_the_player_looking_at_it() -> None:
    screen = render.render_view(_view(seat=1), _NAMES)
    assert "Bernat" in screen
    assert "TRUC BALEAR" in screen


def test_the_handover_screen_names_who_is_next() -> None:
    text = render.render_handover("Bernat")
    assert "Bernat" in text
    assert "Enter" in text


def test_an_event_is_shown_as_the_server_worded_it() -> None:
    event = GameEvent(kind=EventKind.CARD_PLAYED, seat=0, message="Anna juga 11 de bastos.")
    assert "Anna juga 11 de bastos." in render.render_event(event)


def test_the_result_announces_the_winner() -> None:
    view = _view(phase=Phase.GAME_OVER, game_winner=1, scores=(20, 24))
    text = render.render_result(view, _NAMES)
    assert "Guanya Bernat" in text
    assert "20 - 24" in text


def test_a_game_is_only_over_in_the_game_over_phase() -> None:
    assert not render.is_over(_view())
    assert render.is_over(_view(phase=Phase.GAME_OVER))


def test_whose_turn_finds_the_seat_that_can_act() -> None:
    views = {0: _view(seat=0, your_turn=False), 1: _view(seat=1, your_turn=True)}
    assert render.whose_turn(views) == 1


def test_whose_turn_is_none_when_nobody_can_act() -> None:
    views = {0: _view(seat=0, your_turn=False), 1: _view(seat=1, your_turn=False)}
    assert render.whose_turn(views) is None


def test_the_screen_never_shows_a_card_that_is_not_in_the_view() -> None:
    """El client no pot inventar-se cartes: només pinta el que li han donat.

    `your_envit` també és informació pròpia que la vista ja porta —no oculta,
    perquè és sobre les cartes repartides al mateix jugador— així que les
    seves cartes també compten com a «donades», encara que ja no siguin a
    `holding`.
    """
    envit = EnvitPair(cards=(_ONZE_BASTOS, _TRES_COPES), value=8)
    view = _view(
        holding=(_ONZE_BASTOS,),
        current_trick=(PlayedCard(seat=1, card=_DEU_OROS),),
        your_envit=envit,
    )
    screen = render.render_view(view, _NAMES)

    visible = {_ONZE_BASTOS, _DEU_OROS, *envit.cards}
    for rank in Rank:
        for suit in Suit:
            card = Card(rank=rank, suit=suit)
            if card in visible:
                continue
            # Amb frontera de paraula: «1 de bastos» és dins d'«11 de bastos»
            # i una cerca de subcadena donaria un fals positiu.
            pattern = rf"\b{re.escape(render.render_card_long(card))}"
            assert not re.search(pattern, screen), f"la pantalla ensenya {card}"
