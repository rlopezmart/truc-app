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

## Estat

Interfície base i agent aleatori de referència fets. Falta l'agent MCTS. Vegeu
[docs/ROADMAP.md](../docs/ROADMAP.md).

## Enfocaments en estudi

[agent-approaches.md](agent-approaches.md) mesura la mida real del joc d'1 contra 1 i compara
sis maneres de construir-hi agents. És un document de disseny: encara no s'ha decidit res.
