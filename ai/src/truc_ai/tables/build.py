"""Regenera els fitxers de dades a `ai/src/truc_ai/data/`.

    uv run python -m truc_ai.tables.build [envit|double-dummy|all]

Sense argument, `all`. No cal córrer això per fer servir les taules: els
fitxers ja hi són, versionats. Només cal si `engine` canvia una regla que
els afecti (la jerarquia, l'escala d'envits...).
"""

import sys
from collections.abc import Sequence

from truc_ai.tables import double_dummy, envit_equity

_TARGETS = ("envit", "double-dummy", "all")


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    target = args[0] if args else "all"
    if target not in _TARGETS:
        print(f"Objectiu desconegut «{target}». Tria entre: {', '.join(_TARGETS)}.")
        return 1

    if target in ("envit", "all"):
        print("Calculant la taula d'equitat d'envits...")
        path = envit_equity.build()
        print(f"  escrita a {path}")

    if target in ("double-dummy", "all"):
        print("Calculant la taula de doble mort...")
        path = double_dummy.build()
        print(f"  escrita a {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
