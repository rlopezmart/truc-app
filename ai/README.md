# `ai` — agents d'IA

Interfície base, agent aleatori de referència i agent MCTS.

Paquet Python: `truc_ai`.

## Contracte

- **L'agent és un client més** (invariant 3). Es connecta pel mateix protocol que un humà
  i rep la mateixa vista censurada. No té accés privilegiat a l'estat complet.
- La dificultat es modula amb **profunditat de cerca i soroll**, mai amb informació extra.
- Com que treballa amb informació parcial, la cerca s'ha de fer amb determinització sobre
  els mons possibles, no amb les cartes reals de l'adversari.

La contrapartida d'aquesta decisió està anotada a [docs/decisions.md](../docs/decisions.md) 002.

## Posició al DAG

Importa `engine`. No importa `referee` ni `sim`.

`base.py` defineix `AgentView` com un `Protocol` estructural amb els mateixos camps que
`truc_referee.PlayerView` (menys `type` i `game_id`, que són transport). Així un `Agent` es
prova amb una vista falsa mínima, sense que `ai` hagi d'importar `referee` — decisió 008 de
[docs/decisions.md](../docs/decisions.md). Qui parla pel WebSocket és qui seu l'agent (avui,
`cli`), no aquest paquet.

## Què hi ha

- `base.py` — els `Protocol` `AgentView` i `Agent`.
- `random_agent.py` — `RandomAgent`: tria uniformement d'entre `view.legal_actions`. No mira
  mai de quin tipus és l'acció, així que ja tria per igual jugar carta, cantar, veure o no
  veure —del truc des de la fita 2, dels envits des de la fita 4— sense haver-lo tocat.
- `catalog.py` — `AGENT_CATALOG` i `build_agent(name, rng)`, perquè un client pugui triar un
  agent pel seu nom (`dummy` per ara) sense conèixer la classe.
- `tables/` — taules exactes precalculades (decisió 015 de
  [docs/decisions.md](../docs/decisions.md)):
  - `envit_equity.py` — `envit_win_probability(value, *, as_hand_leader)`: la probabilitat
    exacta de guanyar l'envit, per als 22 valors possibles. Exhaustiu sobre les C(36,3) mans
    possibles, sense Monte Carlo (ai/agent-approaches.md §1.3).
  - `double_dummy.py` — `double_dummy_winner(mine, theirs, *, mine_is_hand_leader)`: qui guanya
    el subjoc de només cartes amb informació perfecta, canonitzat per triple de força
    (`CANONICAL_TRIPLES`, 588). Validat amb una prova de conformitat contra
    `engine.apply_action()` de debò (ai/agent-approaches.md §1.2c).
  - `build.py` — `python -m truc_ai.tables.build [envit|double-dummy|all]` regenera els fitxers
    de `ai/src/truc_ai/data/`. No cal córrer-lo per fer-les servir: els fitxers ja hi són.
- `fasthand.py` — recorregut ràpid de l'arbre d'**una mà**, en Python pla (cartes com a enters,
  `HandState` amb `__slots__`, cap Pydantic pel mig): `new_hand()`, `legal_actions()`,
  `apply_action()`. Traducció línia a línia d'`engine.rules`, validada amb una prova de
  conformitat que la recorre en paral·lel amb `engine` de debò
  (`ai/tests/test_fasthand_conformance.py`).

  **Rendiment mesurat: ~4-5× més ràpid per acció que `engine`** (≈10 µs contra ≈45 µs),
  no les ≥50× que apuntava com a objectiu ai/agent-approaches.md §3-A: `GameState.model_copy()`
  de Pydantic v2 (Rust per sota) resulta ser més barat del que suposava l'estimació original,
  així que hi ha menys marge a guanyar evitant-lo del que semblava. El gruix del cost restant
  és construir un `HandState` nou a cada acció (`_clone()`, optimitzat amb `operator.attrgetter`
  precalculat en lloc de `dataclasses.replace()`, que és més lent perquè inspecciona els camps
  cada vegada). Conseqüència directa per a la fita 8: el bucle de calibratge (`sim.calibrate`)
  ha de comptar amb menys mostres de les que un 50× hauria permès, no amb l'ordre de milions
  d'iteracions que asumia el document de disseny.

## Estat

Interfície base, agent aleatori de referència, les dues taules exactes (equitat d'envits, doble
mort) i el recorregut ràpid d'una mà fets. Falta l'agent de política paramètrica. Vegeu
[docs/ROADMAP.md](../docs/ROADMAP.md).

## Enfocaments en estudi

[agent-approaches.md](agent-approaches.md) mesura la mida real del joc d'1 contra 1 i compara
sis maneres de construir-hi agents. És un document de disseny: encara no s'ha decidit res.
