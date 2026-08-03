"""Prova mínima de fumat: el paquet s'importa i està instal·lat al workspace."""

import truc_ai


def test_package_exposes_version() -> None:
    assert truc_ai.__version__ == "0.1.0"
