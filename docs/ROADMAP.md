# Full de ruta

Estat actual i properes passes. Aquest fitxer canvia sovint: per això no viu a `CLAUDE.md`.

## Fet

- [x] Arbre de directoris
- [x] `CLAUDE.md` inicial
- [x] `pyproject.toml` arrel amb workspace d'`uv` (`engine`, `referee`, `ai`, `sim`)
- [x] Configuració de `ruff`, `mypy --strict` i `pytest`
- [x] Configuració de `pre-commit`, amb comprovació del missatge de commit
- [x] Workflows de GitHub Actions (`quick.yml` i `ci.yml`), decisió 004
- [x] `README.md` públic i README de cada component

## En curs

- [ ] Completar les regles a `docs/game-rules.md`
- [ ] Completar el glossari a `docs/glossary.md`

## Següent

- [ ] Tipus base d'`engine`: `Card`, `Suit`, `GameState`, `Action`
- [ ] `legal_actions()` i `apply_action()` amb proves
- [ ] Agent aleatori de referència
- [ ] Simulador bot contra bot
- [ ] Referee bàsic amb una partida 1 contra 1
- [ ] Frontend mínim
- [ ] Agent MCTS

## Decisions pendents

- Stack del frontend.
- Si s'implementen altres variants (Truc Valencià) i quan.
