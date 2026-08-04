"""Client de terminal per jugar 1 contra 1 a la mateixa pantalla.

Amb `--player1`/`--player2` obre **dues** connexions, una per seient, i va
ensenyant la del jugador que té el torn. Podria semblar més senzill obrir-ne
una i portar els dos jugadors, però aleshores el client tindria a la mà les
cartes de tots dos i li tocaria amagar-ne unes quantes. Amb dues connexions,
cada seient rep del servidor la seva vista ja censurada i aquí no s'amaga res:
només es tria quina de les dues es pinta (invariant 4 de `CLAUDE.md`).

Amb `--opponent` n'hi ha prou amb **una sola** connexió: és el `referee` qui
seu el bot i el condueix (decisió 014), així que aquest client no en sap res
més que la seva pròpia vista.

    uv run uvicorn truc_referee.server:app --reload    # en una terminal
    uv run python -m truc_cli --opponent dummy          # en una altra
"""

import argparse
import asyncio
import contextlib
from collections.abc import Sequence
from dataclasses import dataclass, field
from random import Random

from pydantic import TypeAdapter, ValidationError
from websockets.asyncio.client import ClientConnection, connect

from truc_ai import AGENT_NAMES, Agent, build_agent
from truc_cli import render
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
from truc_engine.betting import ENVIT_LEVEL_LABEL, TRUC_LEVEL_LABEL, EnvitLevel
from truc_engine.state import NUM_SEATS, Phase, Seat
from truc_referee.messages import (
    ActionRejected,
    GameEvent,
    JoinGame,
    PlayerAction,
    PlayerView,
    ServerMessage,
    Welcome,
)

_HUMAN = "human"
"""Valor de `--player1`/`--player2` per a un seient jugat per una persona."""

_ENVIT_LETTER: dict[EnvitLevel, str] = {
    EnvitLevel.ENVIT: "e",
    EnvitLevel.JO_ENVIT: "j",
    EnvitLevel.DOS_MES: "d",
    EnvitLevel.LA_FALTA: "f",
}
"""Una lletra pròpia per graó: a diferència del truc, es pot saltar directament
a qualsevol graó superior, així que poden sortir diverses pujades d'envit alhora."""

_SERVER_MESSAGE = TypeAdapter[ServerMessage](ServerMessage)

_CLEAR = "\033[2J\033[H"
"""Neteja la pantalla i puja el cursor a dalt de tot."""


@dataclass
class Incoming:
    """El que ha arribat per una connexió des de l'última vista."""

    events: list[GameEvent] = field(default_factory=list)
    view: PlayerView | None = None
    rejection: str | None = None


async def read_until_view(socket: ClientConnection) -> Incoming:
    """Llegeix fins que arriba una vista nova o un rebuig.

    Els esdeveniments que passin pel camí es van acumulant per poder-los
    ensenyar tots junts.
    """
    incoming = Incoming()
    while True:
        raw = await socket.recv()
        try:
            message = _SERVER_MESSAGE.validate_json(raw)
        except ValidationError:
            continue

        match message:
            case GameEvent():
                incoming.events.append(message)
            case PlayerView():
                incoming.view = message
                return incoming
            case ActionRejected():
                incoming.rejection = message.reason
                return incoming
            case Welcome():
                continue


async def join(
    socket: ClientConnection,
    game_id: str,
    name: str,
    target_score: int | None,
    opponent: str | None = None,
) -> Seat:
    """Demana seient i espera el `Welcome` que diu quin ha tocat.

    `target_score` només es té en compte si encara no existeix la partida.
    `opponent` demana al `referee` que seu ell mateix un agent del catàleg al
    seient que quedi lliure (decisió 014); sense això calen dues connexions.
    """
    await socket.send(
        JoinGame(
            game_id=game_id, player_name=name, target_score=target_score, opponent=opponent
        ).model_dump_json()
    )
    while True:
        message = _SERVER_MESSAGE.validate_json(await socket.recv())
        if isinstance(message, Welcome):
            return message.seat
        if isinstance(message, ActionRejected):
            msg = f"El servidor no ens deixa seure: {message.reason}"
            raise RuntimeError(msg)


async def ask(prompt: str) -> str:
    """Llegeix del teclat sense encallar el bucle d'esdeveniments."""
    return await asyncio.to_thread(input, prompt)


async def choose_action(view: PlayerView) -> Action:
    """Pregunta quina acció es fa, fins que en digui una de vàlida.

    Les opcions surten de `view.legal_actions`, que ve del servidor: el client
    no calcula mai per si mateix què és legal. Les cartes es numeren, les
    pujades del truc es trien amb una lletra i les dels envits amb una lletra
    pròpia per graó (poden sortir-ne diverses alhora: les pujades d'envits no
    han de ser graduals). Veure i no veure comparteixen `[v]`/`[n]`: mai hi ha
    una aposta de truc i una d'envits pendents de resposta alhora.
    """
    playable = [action for action in view.legal_actions if isinstance(action, PlayCard)]
    raise_truc = next((a for a in view.legal_actions if isinstance(a, RaiseTruc)), None)
    raise_envits = [a for a in view.legal_actions if isinstance(a, RaiseEnvit)]
    accept = next((a for a in view.legal_actions if isinstance(a, AcceptTruc | AcceptEnvit)), None)
    decline = next(
        (a for a in view.legal_actions if isinstance(a, DeclineTruc | DeclineEnvit)), None
    )

    options: dict[str, Action] = {str(index): card for index, card in enumerate(playable, 1)}
    hints = [f"[1-{len(playable)}] jugar carta"] if playable else []

    if raise_truc is not None:
        label = TRUC_LEVEL_LABEL[raise_truc.level]
        letter, verb = ("r", "puja a") if view.phase is Phase.TRUC_BETTING else ("t", "canta")
        options[letter] = raise_truc
        hints.append(f"[{letter}] {verb} {label}")
    for raise_envit in raise_envits:
        label = ENVIT_LEVEL_LABEL[raise_envit.level]
        letter = _ENVIT_LETTER[raise_envit.level]
        verb = "puja a" if view.phase is Phase.ENVIT_BETTING else "canta"
        options[letter] = raise_envit
        hints.append(f"[{letter}] {verb} {label}")
    if accept is not None:
        options["v"] = accept
        hints.append("[v] veure")
    if decline is not None:
        options["n"] = decline
        hints.append("[n] no veure")

    prompt = f"Què fas? {'   '.join(hints)} "
    while True:
        answer = (await ask(prompt)).strip().lower()
        if answer in options:
            return options[answer]
        print("  Tria una de les opcions.")


async def first_views(sockets: dict[Seat, ClientConnection]) -> dict[Seat, PlayerView]:
    """La primera vista de cada seient, que el servidor envia en omplir-se la taula."""
    views: dict[Seat, PlayerView] = {}
    for seat, socket in sockets.items():
        incoming = await read_until_view(socket)
        assert incoming.view is not None
        views[seat] = incoming.view
    return views


async def play_game(
    sockets: dict[Seat, ClientConnection],
    names: tuple[str, str],
    agents: dict[Seat, Agent],
) -> None:
    """El bucle de la partida, amb el relleu de pantalla entre torn i torn.

    La pantalla de relleu només surt si els dos seients són humans: amb un
    sol humà a taula, fer-lo prémer Enter a cada torn no té cap sentit. Sense
    cap humà (màquina contra màquina) no es demana res per teclat i els
    esdeveniments es van imprimint a mesura que arriben, en lloc d'esperar un
    torn humà que no arribarà mai.
    """
    views = await first_views(sockets)
    pending: list[GameEvent] = []
    hotseat = not agents
    headless = len(agents) == NUM_SEATS

    while True:
        seat = render.whose_turn(views)
        if seat is None:
            break

        agent = agents.get(seat)
        if agent is None:
            if hotseat:
                print(_CLEAR + render.render_handover(names[seat]))
                await ask("")

            print(_CLEAR + render.render_view(views[seat], names))
            if pending:
                print("El que ha passat:")
                for event in pending:
                    print(render.render_event(event))
                print()
                pending = []

            action = await choose_action(views[seat])
        else:
            # `PlayerView` compleix `AgentView` per estructura (invariant 2).
            action = agent.choose_action(views[seat])

        await sockets[seat].send(PlayerAction(action=action).model_dump_json())

        rejected = False
        for other, socket in sockets.items():
            incoming = await read_until_view(socket)
            if incoming.rejection is not None:
                print(f"  El servidor ha rebutjat la jugada: {incoming.rejection}")
                rejected = True
                break
            assert incoming.view is not None
            views[other] = incoming.view
            # Els esdeveniments arriben iguals per totes dues connexions:
            # només cal quedar-se'n una còpia. S'acumulen perquè no es perdin
            # entre dues jugades de màquina consecutives.
            if other == seat:
                pending.extend(incoming.events)
        if rejected:
            continue

        if headless:
            for event in pending:
                print(render.render_event(event))
            pending = []

        if render.is_over(views[seat]):
            break

    final = views[0]
    if not headless:
        print(_CLEAR)
    for event in pending:
        print(render.render_event(event))
    print(render.render_result(final, names))


async def play_solo_game(socket: ClientConnection, names: tuple[str, str]) -> None:
    """El bucle de la partida amb una sola connexió.

    A l'altre seient hi pot haver un bot que ha assegut el `referee` (decisió
    014) o, si ja hi esperava, un altre client de debò: aquí no cal
    distingir-ho, perquè totes dues coses arriben pel mateix `PlayerView`. Mai
    hi ha relleu de pantalla: només hi ha un humà mirant aquesta terminal.
    Quan no és el nostre torn, ens limitem a esperar la propera vista —arribarà
    quan qui sigui a l'altre seient hagi jugat.
    """
    incoming = await read_until_view(socket)
    assert incoming.view is not None
    view = incoming.view
    pending = list(incoming.events)

    while not render.is_over(view):
        print(_CLEAR + render.render_view(view, names))
        if pending:
            print("El que ha passat:")
            for event in pending:
                print(render.render_event(event))
            print()

        if view.your_turn:
            action = await choose_action(view)
            await socket.send(PlayerAction(action=action).model_dump_json())

        incoming = await read_until_view(socket)
        if incoming.rejection is not None:
            print(f"  El servidor ha rebutjat la jugada: {incoming.rejection}")
            pending = []
            continue
        assert incoming.view is not None
        pending = incoming.events
        view = incoming.view

    print(_CLEAR + render.render_view(view, names))
    for event in pending:
        print(render.render_event(event))
    print(render.render_result(view, names))


async def run(
    url: str,
    game_id: str,
    names: tuple[str, str],
    seats: tuple[str, str],
    target_score: int | None,
    seed: int | None,
) -> None:
    """Obre les dues connexions, seu els agents que calgui, i juga."""
    rng = Random(seed)
    async with contextlib.AsyncExitStack() as stack:
        sockets: dict[Seat, ClientConnection] = {}
        agents: dict[Seat, Agent] = {}
        for index in range(NUM_SEATS):
            socket = await stack.enter_async_context(connect(f"{url}/ws/{game_id}"))
            seat = await join(socket, game_id, names[index], target_score)
            sockets[seat] = socket
            spec = seats[index]
            if spec != _HUMAN:
                agents[seat] = build_agent(spec, rng)
        await play_game(sockets, names, agents)


async def run_solo(
    url: str,
    game_id: str,
    name: str,
    opponent: str,
    target_score: int | None,
) -> None:
    """Una sola connexió: es demana al `referee` que segui ell mateix el bot (decisió 014)."""
    async with connect(f"{url}/ws/{game_id}") as socket:
        seat = await join(socket, game_id, name, target_score, opponent=opponent)
        bot_name = f"Màquina ({opponent})"
        names = (name, bot_name) if seat == 0 else (bot_name, name)
        await play_solo_game(socket, names)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    seat_choices = (_HUMAN, *AGENT_NAMES)
    parser = argparse.ArgumentParser(
        prog="truc_cli",
        description="Jugar una partida de Truc Balear d'1 contra 1 a la mateixa pantalla.",
    )
    parser.add_argument("--url", default="ws://127.0.0.1:8000", help="adreça del referee")
    parser.add_argument("--game-id", default="taula", help="identificador de la partida")
    parser.add_argument(
        "--player1", choices=seat_choices, default=_HUMAN, help="qui seu al primer seient"
    )
    parser.add_argument(
        "--player2", choices=seat_choices, default=_HUMAN, help="qui seu al segon seient"
    )
    parser.add_argument(
        "--opponent",
        choices=AGENT_NAMES,
        default=None,
        help="obre una sola connexió i demana al referee que segui aquest agent "
        "(decisió 014); incompatible amb --player1/--player2",
    )
    parser.add_argument(
        "--target-score",
        type=int,
        default=None,
        help="puntuació objectiu; si no es diu, mana el servidor",
    )
    parser.add_argument(
        "--seed", type=int, default=None, help="llavor dels agents, per repetir una partida"
    )
    parser.add_argument("--names", nargs=2, default=None, metavar="NOM")
    args = parser.parse_args(argv)
    if args.opponent is not None and (args.player1 != _HUMAN or args.player2 != _HUMAN):
        parser.error("--opponent no es pot combinar amb --player1/--player2.")
    return args


def _default_names(seats: tuple[str, str]) -> tuple[str, str]:
    """Un nom per defecte segons qui seu: `Jugador N` o `Màquina (agent)`."""

    def name(index: int, spec: str) -> str:
        return f"Jugador {index + 1}" if spec == _HUMAN else f"Màquina ({spec})"

    return (name(0, seats[0]), name(1, seats[1]))


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.opponent is not None:
            name = str(args.names[0]) if args.names is not None else "Jugador 1"
            asyncio.run(
                run_solo(args.url, args.game_id, name, str(args.opponent), args.target_score)
            )
            return 0

        seats = (str(args.player1), str(args.player2))
        names = (
            (str(args.names[0]), str(args.names[1]))
            if args.names is not None
            else _default_names(seats)
        )
        asyncio.run(run(args.url, args.game_id, names, seats, args.target_score, args.seed))
    except KeyboardInterrupt:  # pragma: no cover - depèn del teclat
        print("\nPartida deixada a mitges.")
        return 130
    except (OSError, RuntimeError) as error:  # pragma: no cover - depèn de la xarxa
        print(f"No s'ha pogut jugar: {error}")
        print("Que estigui arrencat `uv run uvicorn truc_referee.server:app`?")
        return 1
    return 0
