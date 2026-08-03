# Truc Balear

Implementació del **Truc Balear**, la variant de les Illes Balears del truc, jugat amb
baralla espanyola de 36 cartes. Modalitats 1 contra 1 i 2 contra 2, amb jugadors humans i
agents d'IA indistintament.

Projecte personal. No hi ha intenció de sortir al mercat de moment, ni desplegament remot:
tot s'executa en local.

## Requisits

- Python 3.13 (l'instal·la `uv`, no cal fer-ho a mà)
- [`uv`](https://docs.astral.sh/uv/) com a gestor de dependències i entorns

`uv` és l'única eina admesa per gestionar dependències. **No feu servir `pip` directament.**

## Posar-ho en marxa

```bash
uv sync                                                                   # entorn i dependències
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg   # hooks de qualitat
uv run pytest                                                             # comprovar que va
```

El segon pas cal fer-lo un cop per clon. Sense ell els hooks no s'executen i el commit
passa sense comprovar res.

## Comandes habituals

```bash
# Proves
uv run pytest                          # totes
uv run pytest engine/                  # només el motor de regles
uv run pytest -m "not slow"            # sense simulacions llargues

# Qualitat
uv run ruff check .
uv run ruff format .
uv run mypy
uv run pre-commit run --all-files

# Jugar una partida 1 contra 1 (calen dues terminals)
uv run uvicorn truc_referee.server:app --reload    # servidor de partida
uv run python -m truc_cli                          # client de terminal
```

## Components

| Directori | Què és |
|---|---|
| [`engine/`](engine/README.md) | Motor de regles pur i determinista. El cor del projecte. |
| [`referee/`](referee/README.md) | Servidor autoritatiu de partida. Inclou el gateway de moment. |
| [`gateway/`](gateway/README.md) | Identitat, sessions i lobby. Encara dins de `referee`. |
| [`ai/`](ai/README.md) | Agents d'IA. Es connecten com un client més. |
| [`sim/`](sim/README.md) | Simulador bot contra bot, sense xarxa ni interfície. |
| [`cli/`](cli/README.md) | Client de terminal. Dos jugadors a la mateixa pantalla. |
| [`frontend/`](frontend/README.md) | Client web. Stack per decidir. |
| [`content/`](content/README.md) | Dades del joc: cartes i variants. |
| [`docs/`](docs/) | Regles, glossari, protocol, decisions i full de ruta. |

Els paquets Python formen un workspace d'`uv` amb `engine` a la base del graf de
dependències: `engine` no importa res del projecte, `referee` i `ai` importen `engine`, `sim`
importa `engine` i `ai`, i `cli` importa `referee`.

**Estat:** s'hi pot jugar una partida sencera d'1 contra 1 entre dos humans, sense apostes.
Vegeu el [full de ruta](docs/ROADMAP.md).

## Documentació

- **[docs/game-rules.md](docs/game-rules.md)** — regles canòniques. És la font de veritat:
  si el codi i el document discrepen, mana el document.
- **[docs/glossary.md](docs/glossary.md)** — vocabulari català del joc ↔ identificadors anglesos.
- **[docs/ws-protocol.md](docs/ws-protocol.md)** — missatges entre `referee` i clients.
- **[docs/decisions.md](docs/decisions.md)** — decisions d'arquitectura i el seu perquè.
- **[docs/ROADMAP.md](docs/ROADMAP.md)** — estat actual i properes passes.
- **[CLAUDE.md](CLAUDE.md)** — convencions de treball i invariants d'arquitectura.

## Com es treballa

`main` (protegida, només releases) i `develop` (tronc de treball). Les branques de feina
surten de `develop` i hi tornen: `feat/...`, `fix/...`, `chore/...`, `docs/...`, `refactor/...`.
`main` només rep merges des de `develop` per PR manual.

Els missatges de commit segueixen [Conventional Commits](https://www.conventionalcommits.org/)
i un hook els comprova. La documentació va en català i el codi en anglès; els detalls són a
[CLAUDE.md](CLAUDE.md).
