"""Proves de `parse_args`: `--opponent` i la seva incompatibilitat amb els seients."""

import pytest

from truc_cli.main import _HUMAN, parse_args


def test_opponent_defaults_to_none() -> None:
    args = parse_args([])
    assert args.opponent is None
    assert args.player1 == _HUMAN
    assert args.player2 == _HUMAN


def test_opponent_accepts_a_catalog_name() -> None:
    args = parse_args(["--opponent", "dummy"])
    assert args.opponent == "dummy"


def test_an_unknown_opponent_name_is_rejected() -> None:
    with pytest.raises(SystemExit):
        parse_args(["--opponent", "no-existeix"])


def test_opponent_cannot_be_combined_with_player1(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        parse_args(["--opponent", "dummy", "--player1", "dummy"])
    assert "--opponent" in capsys.readouterr().err


def test_opponent_cannot_be_combined_with_player2(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        parse_args(["--opponent", "dummy", "--player2", "dummy"])
    assert "--opponent" in capsys.readouterr().err
