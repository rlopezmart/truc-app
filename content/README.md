# `content` — dades del joc

Definicions de cartes i variants de regles. **Dades, no codi.**

Per això aquest directori no és un paquet Python ni un membre del workspace d'`uv`: no hi ha
d'haver cap `.py` aquí dins. Qui llegeix aquestes dades és `engine`, que les valida amb els
seus models Pydantic.

## Estructura

| Directori | Contingut |
|---|---|
| `cards/` | Definició de la baralla espanyola de 40 cartes i la jerarquia de cada variant. |
| `variants/` | Paràmetres de cada variant de regles: puntuació objectiu, escala d'apostes, modalitats. |

## Format

Per decidir quan es fixin els tipus d'`engine`. El criteri: ha de ser un format que es pugui
validar amb Pydantic i que es llegeixi bé en una revisió de codi.

## Regla

Els valors d'aquests fitxers han de correspondre a [docs/game-rules.md](../docs/game-rules.md).
El document mana; aquestes dades en són la transcripció llegible per la màquina. Si canvia una
regla, primer es canvia el document.

## Estat

Buit. Depèn de completar les regles i la jerarquia de cartes de la variant balear.
