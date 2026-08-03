"""Client de terminal per jugar 1 contra 1 a la mateixa pantalla.

Obre **dues** connexions, una per seient, i va ensenyant la del jugador que
té el torn. Podria semblar més senzill obrir-ne una i portar els dos jugadors,
però aleshores el client tindria a la mà les cartes de tots dos i li tocaria
amagar-ne unes quantes. Amb dues connexions, cada seient rep del servidor la
seva vista ja censurada i aquí no s'amaga res: només es tria quina de les dues
es pinta (invariant 4 de `CLAUDE.md`).

    uv run uvicorn truc_referee.server:app --reload    # en una terminal
    uv run python -m truc_cli                          # en una altra
"""

import argparse
import asyncio
import contextlib
from collections.abc import Sequence
from dataclasses import dataclass, field

from pydantic import TypeAdapter, ValidationError
from websockets.asyncio.client import ClientConnection, connect

from truc_cli import render
from truc_engine.actions import PlayCard
from truc_engine.state import NUM_SEATS, Seat
from truc_referee.messages import (
    ActionRejected,
    GameEvent,
    JoinGame,
    PlayerAction,
    PlayerView,
    ServerMessage,
    Welcome,
)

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


async def join(socket: ClientConnection, game_id: str, name: str) -> Seat:
    """Demana seient i espera el `Welcome` que diu quin ha tocat."""
    await socket.send(JoinGame(game_id=game_id, player_name=name).model_dump_json())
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


async def choose_card(view: PlayerView) -> PlayCard:
    """Pregunta quina carta es juga, fins que en digui una de vàlida.

    Les opcions surten de `view.legal_actions`, que ve del servidor: el client
    no calcula mai per si mateix què és legal.
    """
    # Avui `Action` només té `PlayCard`. Quan hi hagi les accions d'aposta,
    # aquí caldrà separar-les per `kind` i oferir-les a part de les cartes.
    playable: list[PlayCard] = list(view.legal_actions)
    while True:
        answer = (await ask(f"Quina carta jugues? [1-{len(playable)}] ")).strip()
        if answer.isdigit() and 1 <= int(answer) <= len(playable):
            return playable[int(answer) - 1]
        print("  Tria un dels números de la llista.")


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
) -> None:
    """El bucle de la partida, amb el relleu de pantalla entre torn i torn."""
    views = await first_views(sockets)
    pending: list[GameEvent] = []
    while True:
        seat = render.whose_turn(views)
        if seat is None:
            break

        print(_CLEAR + render.render_handover(names[seat]))
        await ask("")

        print(_CLEAR + render.render_view(views[seat], names))
        if pending:
            print("El que ha passat:")
            for event in pending:
                print(render.render_event(event))
            print()
            pending = []

        action = await choose_card(views[seat])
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
            # només cal quedar-se'n una còpia.
            if other == seat:
                pending = incoming.events
        if rejected:
            continue

        if render.is_over(views[seat]):
            break

    final = views[0]
    print(_CLEAR)
    for event in pending:
        print(render.render_event(event))
    print(render.render_result(final, names))


async def run(url: str, game_id: str, names: tuple[str, str]) -> None:
    """Obre les dues connexions i juga."""
    async with contextlib.AsyncExitStack() as stack:
        sockets: dict[Seat, ClientConnection] = {}
        for index in range(NUM_SEATS):
            socket = await stack.enter_async_context(connect(f"{url}/ws/{game_id}"))
            seat = await join(socket, game_id, names[index])
            sockets[seat] = socket
        await play_game(sockets, names)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="truc_cli",
        description="Jugar una partida de Truc Balear d'1 contra 1 a la mateixa pantalla.",
    )
    parser.add_argument("--url", default="ws://127.0.0.1:8000", help="adreça del referee")
    parser.add_argument("--game-id", default="taula", help="identificador de la partida")
    parser.add_argument("--names", nargs=2, default=["Jugador 1", "Jugador 2"], metavar="NOM")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    names = (str(args.names[0]), str(args.names[1]))
    try:
        asyncio.run(run(args.url, args.game_id, names))
    except KeyboardInterrupt:  # pragma: no cover - depèn del teclat
        print("\nPartida deixada a mitges.")
        return 130
    except (OSError, RuntimeError) as error:  # pragma: no cover - depèn de la xarxa
        print(f"No s'ha pogut jugar: {error}")
        print("Que estigui arrencat `uv run uvicorn truc_referee.server:app`?")
        return 1
    return 0
