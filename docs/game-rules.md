# Regles del Truc Balear

> **Estat: complet per a la fita 1, incomplet en general.** Aquest document és la font de veritat de les regles: si el codi i aquest document discrepen, mana el document.
>
> El que hi ha especificat és la modalitat **1 contra 1 sense apostes**: es juguen les basses i qui guanya la mà suma **1 punt**. No hi ha ni escala de truc ni envits. Això és exactament l'abast de la primera versió jugable d'extrem a extrem.
>
> Queda per especificar: el sistema d'apostes (truc, retruc i successius, amb el seu valor tant si s'accepten com si es rebutgen), els envits, la modalitat 2 contra 2 i les diferències respecte al Truc Valencià i al Truco Argentí.

## Modalitat 1 contra 1

Juguen 2 jugadors, un contra l'altre.

### Objectiu del joc

Per defecte, la puntuació objectiu són 24 punts, però és possible fer partides a un número diferent de punts (les partides han de ser configurables). Qui arriba a la puntuació objectiu guanya la partida.

### Dinàmica del joc

Abans de cada mà es mesclen les cartes i es reparteixen 3 per cada jugador. El jugador que té el primer torn a la primera bassa va rotant a cada mà. A les següents basses té el primer torn el jugador que ha guanyat la bassa anterior i, si aquesta ha acabat en empat, comença el mateix jugador que ja començava la bassa empatada.

Dit d'una altra manera: **un empat no fa canviar mai qui comença**. Això també resol el cas de la primera bassa empatada, on encara no hi ha cap guanyador anterior: torna a començar el mateix jugador.

En el seu torn, un jugador pot jugar **qualsevol** de les cartes que li queden a la mà. No hi ha obligació de seguir el pal ni de superar la carta que hi ha damunt la taula.

Conforme es juguen les basses, els jugadors van guanyat punts del truc de la mà. Per guanyar el truc de la mà cal que es doni alguna d'aquestes condicions:
 - Guanyar dues basses.
 - Guanyar la primera bassa i empatar-ne una altra.
 - Empatar la primera bassa i guanyar-ne la segona.
 - Empatar les dues primeres basses i guanyar-ne la tercera.
 - Empatar les tres basses i haver començat a la primera.

Aquestes cinc condicions cobreixen totes les seqüències de basses possibles, sense buits ni solapaments.

La mà **s'acaba tan aviat com el resultat queda decidit**: no es juguen les basses que ja no poden canviar res. Per exemple, si un jugador guanya la primera bassa i empata la segona, ja ha guanyat la mà i la tercera bassa no es juga. Les cartes que quedin a la mà dels jugadors no es mostren.

**Provisional**: En la versió implementada actualment, guanya un punt qui guanya la mà.

### Baralla

Es juga amb una baralla espanyola sense dosos ni vuits ni nous. Aleshores ens queda una baralla de **36 cartes**:
 - 4 pals: bastos, espases, copes, oros
 - 9 números: as, tres, quatre, cinc, sis, set, deu, onze, dotze.

#### Jerarquia de les cartes pel truc

De més forta a més fluixa. Les cartes que comparteixen posició són **igual de fortes entre elles**: si les dues cartes d'una bassa ocupen la mateixa posició, la bassa acaba en empat.

| Posició | Carta | Cartes |
|---|---|---|
| 1 | Onze de bastos | 1 |
| 2 | Deu d'oros | 1 |
| 3 | As d'espases | 1 |
| 4 | As de bastos | 1 |
| 5 | 7 d'espases | 1 |
| 6 | 7 d'oros | 1 |
| 7 | Tresos | 4 |
| 8 | As de copes i As d'oros | 2 |
| 9 | Dotzes | 4 |
| 10 | Onzes d'espases, copes i oros | 3 |
| 11 | Deus de bastos, espases i copes | 3 |
| 12 | Sets de bastos i copes | 2 |
| 13 | Sisos | 4 |
| 14 | Cincs | 4 |
| 15 | Quatres | 4 |

Les 15 posicions sumen exactament les **36 cartes** de la baralla. `engine` ho comprova amb una prova: cada carta de la baralla apareix una vegada i només una a la jerarquia.
