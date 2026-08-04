"""El servidor de partida.

Un WebSocket per jugador. Humans i agents d'IA s'hi connecten igual i reben
exactament el mateix (invariant 3 de `CLAUDE.md`).

De moment tot viu en memòria i no hi ha ni identitat ni lobby: la partida es
crea sola quan el primer jugador s'hi connecta, i els seients es reparteixen per
ordre d'arribada. El `gateway` continua buit a posta (decisió 003).
"""

import asyncio
from collections.abc import Callable, Iterable
from contextlib import suppress
from random import Random
from typing import TYPE_CHECKING

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, TypeAdapter, ValidationError

from truc_engine.errors import IllegalActionError
from truc_engine.state import DEFAULT_TARGET_SCORE, Phase, Seat
from truc_referee.bot_seat import bot_display_name, build_bot, drive_bots
from truc_referee.messages import (
    ActionRejected,
    ClientMessage,
    GameEvent,
    JoinGame,
    PlayerAction,
    Welcome,
)
from truc_referee.session import GameFullError, GameSession

if TYPE_CHECKING:
    from truc_ai import Agent

_CLIENT_MESSAGE = TypeAdapter[ClientMessage](ClientMessage)


class _Table:
    """Una partida, les connexions que hi seuen i els bots que hi seuen sense connexió."""

    def __init__(self, session: GameSession) -> None:
        self.session = session
        self.sockets: dict[Seat, WebSocket] = {}
        self.bots: dict[Seat, Agent] = {}
        self.lock = asyncio.Lock()


def create_app(
    *,
    rng_factory: Callable[[], Random] = Random,
    target_score: int = DEFAULT_TARGET_SCORE,
) -> FastAPI:
    """Construeix el servidor.

    `rng_factory` s'injecta perquè les proves puguin fixar la llavor i repartir
    sempre les mateixes cartes. El motor no genera aleatorietat pel seu compte
    (invariant 1): l'atzar entra per aquí.
    """
    app = FastAPI(title="Truc Balear — referee")
    tables: dict[str, _Table] = {}

    def table_for(game_id: str, requested: int | None) -> _Table:
        """La taula d'aquesta partida, creant-la si cal.

        `requested` només es té en compte quan la taula es crea; si ja
        existeix, s'ignora. Una taula acabada (`Phase.GAME_OVER`) i sense cap
        socket connectat es reemplaça per una de nova: si no, el mateix
        `game_id` no es podria tornar a jugar mai més.
        """
        existing = tables.get(game_id)
        if existing is not None:
            if existing.sockets or existing.session.state.phase is not Phase.GAME_OVER:
                return existing
            del tables[game_id]

        session = GameSession(
            game_id,
            rng_factory(),
            target_score=requested if requested is not None else target_score,
        )
        new_table = _Table(session)
        tables[game_id] = new_table
        return new_table

    async def send(socket: WebSocket, message: BaseModel) -> None:
        """Envia un model del protocol. Si la connexió ja ha caigut, calla."""
        with suppress(RuntimeError, WebSocketDisconnect):
            await socket.send_text(message.model_dump_json())

    async def broadcast_events(table: _Table, events: Iterable[GameEvent]) -> None:
        for event in events:
            for socket in list(table.sockets.values()):
                await send(socket, event)

    async def broadcast_views(table: _Table) -> None:
        """Cada seient rep **la seva** projecció, mai la de l'altre."""
        for seat, socket in list(table.sockets.items()):
            await send(socket, table.session.view(seat))

    @app.get("/health")
    async def health() -> dict[str, object]:
        return {"status": "ok", "games": len(tables)}

    @app.websocket("/ws/{game_id}")
    async def play(websocket: WebSocket, game_id: str) -> None:
        await websocket.accept()
        table: _Table | None = None
        seat: Seat | None = None

        try:
            join = await _await_join(websocket)
            if join is None:
                return
            table = table_for(game_id, join.target_score)
            seat = await _seat_the_player(websocket, table, join)
            if seat is None:
                return
            # Ningú no rep una vista fins que la taula és plena: abans no hi ha
            # res a jugar, i així les dues connexions van sempre acompassades.
            if table.session.is_full:
                async with table.lock:
                    events = drive_bots(table.session, table.bots)
                await broadcast_events(table, events)
                await broadcast_views(table)
            await _serve(websocket, table, seat)
        except WebSocketDisconnect:
            pass
        finally:
            if table is not None and seat is not None:
                table.sockets.pop(seat, None)
                table.session.leave(seat)

    async def _await_join(websocket: WebSocket) -> JoinGame | None:
        """Espera el primer missatge i el valida com a `JoinGame`.

        Retorna `None` si no s'ha pogut: la connexió ja queda tancada.
        """
        message = await _receive(websocket)
        if message is None:
            await websocket.close()
            return None
        if not isinstance(message, JoinGame):
            await send(websocket, ActionRejected(reason="El primer missatge ha de ser JoinGame."))
            await websocket.close()
            return None
        return message

    async def _seat_the_player(websocket: WebSocket, table: _Table, join: JoinGame) -> Seat | None:
        """Asseu qui ja ha enviat el `JoinGame` i li diu quin seient té.

        Si porta `opponent`, també seu el bot al seient que quedi lliure —
        decisió 014. Retorna `None` si no s'ha pogut asseure ningú; la
        connexió ja queda tancada.
        """
        async with table.lock:
            try:
                seat = table.session.join(join.player_name)
            except GameFullError as error:
                await send(websocket, ActionRejected(reason=str(error)))
                await websocket.close()
                return None
            table.sockets[seat] = websocket

            if join.opponent is not None and not table.session.is_full:
                bot_seat = table.session.join(bot_display_name(join.opponent))
                try:
                    table.bots[bot_seat] = build_bot(join.opponent, rng_factory())
                except ValueError as error:
                    table.session.leave(bot_seat)
                    await send(websocket, ActionRejected(reason=str(error)))
                    await websocket.close()
                    return None

        await send(
            websocket,
            Welcome(
                game_id=table.session.game_id,
                seat=seat,
                player_name=table.session.name_of(seat),
            ),
        )
        return seat

    async def _serve(websocket: WebSocket, table: _Table, seat: Seat) -> None:
        """Bucle principal: rep accions, les aplica i n'explica el resultat."""
        while True:
            message = await _receive(websocket)
            if message is None:
                await send(websocket, ActionRejected(reason="Missatge no reconegut."))
                continue
            if not isinstance(message, PlayerAction):
                await send(websocket, ActionRejected(reason="Ja seus en aquesta partida."))
                continue
            if not table.session.is_full:
                await send(websocket, ActionRejected(reason="S'espera l'altre jugador."))
                continue

            async with table.lock:
                try:
                    events = table.session.submit(seat, message.action)
                except IllegalActionError as error:
                    await send(websocket, ActionRejected(reason=str(error)))
                    continue
                events = (*events, *drive_bots(table.session, table.bots))

            await broadcast_events(table, events)
            await broadcast_views(table)

    return app


async def _receive(websocket: WebSocket) -> ClientMessage | None:
    """Llegeix i valida un missatge. `None` vol dir que no s'entén."""
    raw = await websocket.receive_text()
    try:
        return _CLIENT_MESSAGE.validate_json(raw)
    except ValidationError:
        return None


app = create_app()
"""El servidor que arrenca `uvicorn truc_referee.server:app`."""
