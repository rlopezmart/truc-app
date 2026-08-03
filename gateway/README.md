# `gateway` — identitat, sessions, lobby i emparellament

> **Aquest directori no conté codi encara, i és a posta.**

Per la decisió [003](../docs/decisions.md), el gateway arrenca **fusionat amb `referee`**:
no hi ha cap raó d'escala ni d'equip que justifiqui separar-lo ara. El codi d'identitat,
sessions, lobby i emparellament viu de moment dins de [`referee/`](../referee/README.md),
i per això `gateway/` no és un membre del workspace d'`uv` ni té `pyproject.toml`.

## Quan s'extreu

Quan la lògica de lobby i identitat sigui prou gran com per fer sorollós el fitxer de rutes
del referee. En aquell moment:

1. Es crea `gateway/pyproject.toml` amb el paquet `truc_gateway`.
2. S'afegeix `gateway` als membres de `[tool.uv.workspace]` a l'arrel.
3. S'afegeix `gateway/src` i `gateway/tests` a `files` de `[tool.mypy]`, i `gateway/tests`
   a `testpaths` de `[tool.pytest.ini_options]`.
4. S'anota el canvi a `docs/decisions.md` revisant la decisió 003.

Fins llavors, aquest fitxer és tot el que hi ha d'haver aquí.
