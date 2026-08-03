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

## Estat

Buit. L'ordre previst és: interfície base → agent aleatori (que serveix de referència per
mesurar la resta) → agent MCTS. Vegeu [docs/ROADMAP.md](../docs/ROADMAP.md).
