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

from truc_cli.main import main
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
