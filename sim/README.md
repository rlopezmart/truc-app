# `sim` — simulador

Executa milers de partides sense xarxa ni interfície, per equilibrar regles i avaluar agents.

Paquet Python: `truc_sim`.

## Per a què serveix

- Comprovar que una variant de regles no desequilibra el joc.
- Mesurar un agent nou contra l'agent aleatori de referència.
- Detectar estats impossibles o partides que no acaben.

## Posició al DAG

Importa `engine` i `ai`. És a dalt de tot: ningú l'importa.

## Motor de partides (`match.py`)

`play_game(agents, *, deal_rng, target_score, first_leader) -> GameResult` juga una partida
sencera cridant `engine` directament (`new_game`, `apply_action`, `start_hand`) i donant a cada
agent la vista censurada del seu seient amb `engine.project_seat()` (decisió 013): cap camí de
xarxa ni de sessió pel mig. `GameResult` porta el guanyador, el marcador final i un `HandOutcome`
per mà (qui s'ha endut el truc i els envits, i quants punts), útil per diagnosticar-hi coses més
fines que un simple percentatge de victòries.

`deal_rng` és l'**únic** generador que consumeix el repartiment; l'atzar propi de cada agent ha
de ser sempre un objecte `Random` separat, o els repartiments duplicats deixarien de ser-ho.

`play_duplicate(agent_a, agent_b, *, seed, ...)` juga el mateix repartiment dues vegades amb els
seients intercanviats (mateixa llavor de repartiment a totes dues crides): redueix la variància
de comparar dos agents en un factor d'~4 (ai/agent-approaches.md §6).

`MAX_HANDS = 47` és una guarda de seguretat, no una regla del joc: cap partida hauria de
superar-la mai (cada mà reparteix com a mínim un punt). Si hi arriba, `RunawayGameError` diu que
alguna cosa no tanca bé una mà, en lloc d'encallar-se en un bucle infinit.

## Executar

```bash
uv run python -m truc_sim.runner --games 1000
```

## Proves lentes

Les simulacions llargues es marquen amb `@pytest.mark.slow` i **no** s'executen a les
comprovacions ràpides de `develop`. Només corren a la CI completa, als PR cap a `main`
(vegeu [docs/decisions.md](../docs/decisions.md) 004).

```bash
uv run pytest -m slow          # només les lentes
uv run pytest -m "not slow"    # el que corre a cada push
```

## Estat

`match.py` fet: `play_game`/`play_duplicate` i el `GameResult`. Falta l'eina per mesurar la força
d'un agent per comparació (`arena.py`, la propera passa). Vegeu [docs/ROADMAP.md](../docs/ROADMAP.md).
