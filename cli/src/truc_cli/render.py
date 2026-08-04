"""Com es dibuixa la taula a la terminal.

Tot el que hi ha aquí són funcions pures de `PlayerView` cap a text: no hi ha
cap connexió, cap entrada de teclat i cap estat. Així es poden provar sense
aixecar el servidor.

Aquest mòdul **no decideix mai què s'ensenya i què no**. Això ja ho ha decidit
`referee/projection.py`: aquí es pinta el que arriba, i prou (invariant 4).
"""

from truc_engine.betting import ENVIT_LEVEL_LABEL, TRUC_LEVEL_LABEL, EnvitLevel
from truc_engine.cards import Card, Suit
from truc_engine.state import Phase, Seat
from truc_referee.messages import GameEvent, PlayerView

_SUIT_SYMBOL = {
    Suit.OROS: "o",
    Suit.COPES: "c",
    Suit.ESPASES: "e",
    Suit.BASTOS: "b",
}

_WIDTH = 60


def render_card(card: Card) -> str:
    """Una carta en curt, per posar-ne moltes en una línia: `11b`, `1e`, `12o`."""
    return f"{card.rank.value}{_SUIT_SYMBOL[card.suit]}"


def render_card_long(card: Card) -> str:
    """Una carta escrita sencera: `11 de bastos`, `7 d'espases`."""
    return str(card)


def render_scoreboard(view: PlayerView, names: tuple[str, str]) -> str:
    """El marcador i en quina mà som."""
    return (
        f"{names[0]} {view.scores[0]} - {view.scores[1]} {names[1]}"
        f"   (a {view.target_score})   mà {view.hand_number}"
    )


def render_truc(view: PlayerView) -> str:
    """El valor del truc en joc i, si n'hi ha, l'aposta pendent de resposta.

    Qui ha de respondre ho veu com una pregunta; qui l'ha cantada, com una
    espera: `to_act` ho diferencia sense que aquest mòdul calculi cap regla.
    """
    line = f"El truc va a {view.truc_value} {'punt' if view.truc_value == 1 else 'punts'}."
    if view.pending_truc is not None:
        level = TRUC_LEVEL_LABEL[view.pending_truc]
        if view.to_act == view.seat:
            line += f" T'han cantat {level}: {view.pending_truc_value} punts si el veus."
        else:
            line += f" Has cantat {level}: esperant resposta."
    return line


def render_envit(view: PlayerView) -> str:
    """Els teus propis envits i, si s'hi ha envidat, l'estat de l'aposta.

    Els teus envits es calculen sobre les teves cartes repartides: sempre es
    poden mostrar, encara que ja n'hagis jugat alguna (`your_envit` ve fet des
    de `projection.py`, aquest mòdul no en calcula res). Si la teva millor
    parella no lliga, `your_envit.cards` en té només una: l'altra no hi ha
    comptat per a res.

    Un cop tancada la ronda (`pending_envit` és `None`), cal distingir-la
    d'una d'acceptada: `envit_declined_by` diu si el que hi ha en joc encara
    s'ha de pagar al tancament de la mà, en lloc de donar-ho per fet.
    """
    cards = " + ".join(render_card_long(card) for card in view.your_envit.cards)
    lines = [f"Els teus envits: {view.your_envit.value} ({cards})."]
    if view.envit_level is not EnvitLevel.NONE or view.pending_envit is not None:
        unit = "punt" if view.envit_value == 1 else "punts"
        line = f"Els envits van a {view.envit_value} {unit}."
        if view.pending_envit is not None:
            level = ENVIT_LEVEL_LABEL[view.pending_envit]
            if view.to_act == view.seat:
                line += f" T'han cantat {level}: {view.pending_envit_value} punts si el veus."
            else:
                line += f" Has cantat {level}: esperant resposta."
        elif view.envit_declined_by is not None:
            line += " No s'ha vist: es paguen al tancament de la mà."
        lines.append(line)
    return "\n".join(lines)


def render_tricks(view: PlayerView, names: tuple[str, str]) -> str:
    """Les basses ja jugades d'aquesta mà."""
    if not view.tricks:
        return "Encara no s'ha jugat cap bassa."

    lines = []
    for number, trick in enumerate(view.tricks, start=1):
        cards = "  ".join(
            f"{names[played.seat]}: {render_card(played.card)}" for played in trick.played
        )
        outcome = "empat" if trick.winner is None else f"guanya {names[trick.winner]}"
        lines.append(f"  Bassa {number}: {cards}   -> {outcome}")
    return "\n".join(lines)


def render_current_trick(view: PlayerView, names: tuple[str, str]) -> str:
    """El que hi ha damunt la taula ara mateix."""
    if not view.current_trick:
        return "Damunt la taula: res encara."
    cards = "  ".join(
        f"{names[played.seat]}: {render_card_long(played.card)}" for played in view.current_trick
    )
    return f"Damunt la taula: {cards}"


def render_opponent(view: PlayerView) -> str:
    """Quantes cartes li queden a l'altre. Mai quines: la vista no les porta."""
    count = view.opponent_card_count
    if count == 0:
        return "A l'altra banda: cap carta."
    return f"A l'altra banda: {count} {'carta' if count == 1 else 'cartes'}."


def render_holding(view: PlayerView) -> str:
    """Les cartes de qui mira la pantalla."""
    if not view.holding:
        return "No et queda cap carta."
    cards = "   ".join(
        f"[{index}] {render_card_long(card)}" for index, card in enumerate(view.holding, start=1)
    )
    return f"Les teves cartes:  {cards}"


def render_view(view: PlayerView, names: tuple[str, str]) -> str:
    """La pantalla sencera del jugador que té el torn."""
    you = names[view.seat]
    rule = "-" * _WIDTH
    parts = [
        rule,
        f" TRUC BALEAR - {you}".ljust(_WIDTH),
        rule,
        render_scoreboard(view, names),
        render_truc(view),
        render_envit(view),
        "",
        render_tricks(view, names),
        "",
        render_current_trick(view, names),
        render_opponent(view),
        "",
        render_holding(view),
        rule,
    ]
    return "\n".join(parts)


def render_event(event: GameEvent) -> str:
    """Un fet de la partida. El servidor ja el dona redactat."""
    return f"  · {event.message}"


def render_handover(next_player: str) -> str:
    """La pantalla que separa un torn de l'altre.

    És el que fa possible jugar dos a la mateixa pantalla: entremig no s'hi ha
    de poder llegir res de la mà anterior.
    """
    rule = "=" * _WIDTH
    return "\n".join(
        [
            rule,
            "",
            f"  Passa el teclat a {next_player}.",
            "  Quan hi sigui, prem Enter.",
            "",
            rule,
        ]
    )


def render_result(view: PlayerView, names: tuple[str, str]) -> str:
    """El final de la partida."""
    if view.game_winner is None:  # pragma: no cover - només es crida en acabar
        return "La partida encara no s'ha acabat."
    return "\n".join(
        [
            "=" * _WIDTH,
            f"  Guanya {names[view.game_winner]}!",
            f"  Resultat final: {view.scores[0]} - {view.scores[1]}",
            "=" * _WIDTH,
        ]
    )


def is_over(view: PlayerView) -> bool:
    """Si la partida s'ha acabat."""
    return view.phase is Phase.GAME_OVER


def whose_turn(views: dict[Seat, PlayerView]) -> Seat | None:
    """Quin seient té el torn, o `None` si cap."""
    for seat, view in views.items():
        if view.your_turn:
            return seat
    return None
