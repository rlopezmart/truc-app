# `frontend` — client web

> **Stack per decidir.** Aquest directori encara no té codi ni eines de construcció.

És una de les decisions pendents anotades a [docs/ROADMAP.md](../docs/ROADMAP.md). Fins que
no estigui triada no s'hi afegeix `package.json` ni cap configuració: no té sentit muntar
eines per a un stack que encara no existeix.

## El que sí que ja està decidit

- El client parla amb `referee` pel **protocol de [docs/ws-protocol.md](../docs/ws-protocol.md)**,
  el mateix que fan servir els agents d'IA.
- Els tipus de TypeScript **es generen** a partir dels models Pydantic del referee. No es
  mantenen a mà: si divergeixen, mana el backend.
- El client **no filtra res**. Rep una `PlayerView` ja censurada i la pinta tal com arriba.
  Amagar cartes a la interfície en comptes de al servidor va contra l'invariant 4 de
  [CLAUDE.md](../CLAUDE.md).

## Quan es trii l'stack

Cal anotar la decisió i el perquè a [docs/decisions.md](../docs/decisions.md), i afegir a la
CI un pas de construcció del frontend.
