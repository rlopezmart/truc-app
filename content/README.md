# `content` — dades del joc

Definicions de cartes i variants de regles. **Dades, no codi.**

Per això aquest directori no és un paquet Python ni un membre del workspace d'`uv`: no hi ha
d'haver cap `.py` aquí dins. Qui llegeix aquestes dades és `engine`, que les valida amb els
seus models Pydantic.

## Estructura

| Directori | Contingut |
|---|---|
| `cards/` | Definició de la baralla espanyola de 36 cartes i la jerarquia de cada variant. |
| `variants/` | Paràmetres de cada variant de regles: puntuació objectiu, escala d'apostes, modalitats. |

## Format

Per decidir quan es fixin els tipus d'`engine`. El criteri: ha de ser un format que es pugui
validar amb Pydantic i que es llegeixi bé en una revisió de codi.

## Regla

Els valors d'aquests fitxers han de correspondre a [docs/game-rules.md](../docs/game-rules.md).
El document mana; aquestes dades en són la transcripció llegible per la màquina. Si canvia una
regla, primer es canvia el document.

## Estat

Buit, i de moment a posta. Mentre només hi hagi la variant balear, la jerarquia de cartes viu
com a constant dins d'`engine`: és una regla, no una dada de configuració, i `engine` no pot
llegir fitxers (invariant 1). Vegeu la decisió 007 a [docs/decisions.md](../docs/decisions.md).

Aquest directori s'omplirà el dia que hi hagi una segona variant, i aleshores serà algú de
fora d'`engine` qui carregui les dades i les hi injecti.
