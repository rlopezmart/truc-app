# `engine` — motor de regles

El cor del projecte. Tipus del domini, accions legals, resolució de basses i puntuació.

Paquet Python: `truc_engine`.

## Contracte

Aquest paquet és **pur i determinista** (invariant 1 de [CLAUDE.md](../CLAUDE.md)):

- No fa entrada/sortida: ni fitxers, ni xarxa, ni `print`.
- No té estat global ni mòduls amb variables mutables.
- No genera aleatorietat pel seu compte. El generador s'injecta des de fora.
- No importa res del projecte (invariant 2). El linter ho comprova: `truc_referee`,
  `truc_ai` i `truc_sim` estan a la llista d'imports prohibits dins d'`engine/`.
- `apply_action` retorna un estat nou i no muta mai el que rep (invariant 5).

Mateix estat + mateixa acció + mateixa llavor → mateix resultat, sempre.

## Dependències

Només **Pydantic**. És l'única excepció admesa: qualsevol altra dependència externa
va contra les regles de [CLAUDE.md](../CLAUDE.md).

## Regles

La font de veritat de les regles és [docs/game-rules.md](../docs/game-rules.md), no el codi.
Si el codi i el document discrepen, mana el document. Els noms dels identificadors surten
de [docs/glossary.md](../docs/glossary.md) i no s'improvisen.

## Qualitat

És l'únic paquet amb porta de cobertura: **90%** (vegeu [docs/decisions.md](../docs/decisions.md) 005).
En ser pur i determinista, no hi ha excusa per no cobrir-lo sencer.

```bash
uv run pytest engine/
uv run pytest engine/ --cov=truc_engine --cov-report=term-missing
uv run mypy engine/src
```

## Estat

Complet per a la fita 1: 1 contra 1 sense apostes. Hi ha la baralla de 36 cartes, la
jerarquia balear, `legal_actions()`, `apply_action()`, la resolució de basses i de mans i la
puntuació d'1 punt per mà guanyada. Cobertura de branques al 100%.

La propera passa és el sistema d'apostes. `Action` ja és una unió preparada per créixer i
`PlayCard` ja porta el camp discriminant `kind`, de manera que `GameState` i les signatures
de `legal_actions()` i `apply_action()` no s'haurien de tocar.
Vegeu [docs/ROADMAP.md](../docs/ROADMAP.md).
