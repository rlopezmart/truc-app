## Què fa

<!-- Una o dues línies. Què canvia i per què. -->

## Tipus

- [ ] `feat` — funcionalitat nova
- [ ] `fix` — correcció
- [ ] `refactor` — canvi intern sense canvi de comportament
- [ ] `docs` — documentació
- [ ] `test` — proves
- [ ] `chore` — manteniment, eines, dependències

## Comprovacions

- [ ] `uv run pre-commit run --all-files` passa net
- [ ] `uv run pytest` passa
- [ ] Si toca `engine/`: la cobertura segueix per sobre del 90%
- [ ] Si introdueix terminologia del domini: està a [docs/glossary.md](../docs/glossary.md)
- [ ] Si canvia una regla del joc: [docs/game-rules.md](../docs/game-rules.md) ja ho reflecteix
- [ ] Si pren una decisió d'arquitectura: està anotada a [docs/decisions.md](../docs/decisions.md)

## Invariants

<!-- Marca només si el canvi els podia afectar. -->

- [ ] `engine` segueix sent pur i determinista, i no importa res del projecte
- [ ] Cap camí nou envia cartes ocultes al client
- [ ] L'agent d'IA no ha guanyat cap accés que un humà no tingui
