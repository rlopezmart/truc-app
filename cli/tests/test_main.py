"""Prova d'acceptació d'extrem a extrem: aixeca un `referee` de debò en un
port efímer i hi juga una partida sencera màquina contra màquina pel `cli`.

`main.py` no tenia cap prova fins ara. Dues connexions WebSocket de veritat
i un servidor `uvicorn` de veritat, no un doble: és l'única manera de
comprovar que `--player1`/`--player2`/`--target-score`/`--seed` arriben on
toca.
"""

import threading
import time
from collections.abc import Iterator
from random import Random

import pytest
import uvicorn

from truc_cli import main as cli_main
from truc_cli.main import main
from truc_engine.actions import Action
from truc_referee.messages import PlayerView
from truc_referee.server import create_app


@pytest.fixture
def server_url() -> Iterator[str]:
    """Un `referee` real, escoltant en un port efímer, en un fil a part."""
    app = create_app(rng_factory=lambda: Random(20260803))
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    port = server.servers[0].sockets[0].getsockname()[1]

    try:
        yield f"ws://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


@pytest.mark.slow
def test_two_dummy_agents_play_a_whole_game_to_the_target_score(server_url: str) -> None:
    exit_code = main(
        [
            "--url",
            server_url,
            "--game-id",
            "cli-e2e",
            "--player1",
            "dummy",
            "--player2",
            "dummy",
            "--target-score",
            "1",
            "--seed",
            "7",
        ]
    )
    assert exit_code == 0


@pytest.mark.slow
def test_opponent_plays_a_whole_game_over_a_single_connection(
    server_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`--opponent` obre una sola connexió: el `referee` seu el bot (decisió 014).

    Es fa passar per la primera acció legal —sempre `accept_*` si hi ha una
    aposta pendent, si no la primera carta (vegeu l'ordre de `legal_actions`
    a `engine/rules.py`)— per no dependre de teclat de veritat: la lectura de
    lletres i números ja té les seves pròpies proves a `test_choose_action.py`.
    """

    async def _first_legal_action(view: PlayerView) -> Action:
        return view.legal_actions[0]

    monkeypatch.setattr(cli_main, "choose_action", _first_legal_action)

    exit_code = main(
        [
            "--url",
            server_url,
            "--game-id",
            "cli-e2e-solo",
            "--opponent",
            "dummy",
            "--target-score",
            "1",
        ]
    )
    assert exit_code == 0
