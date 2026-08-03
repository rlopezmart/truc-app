"""Prova mínima de fumat: el paquet s'importa i està instal·lat al workspace."""

import truc_sim


def test_package_exposes_version() -> None:
    assert truc_sim.__version__ == "0.1.0"
