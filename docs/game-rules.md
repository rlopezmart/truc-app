# Regles del Truc Balear

> **Estat: complet per a la fita 4, incomplet en general.** Aquest document és la font de veritat de les regles: si el codi i aquest document discrepen, mana el document.
>
> El que hi ha especificat és la modalitat **1 contra 1**, amb les dues maneres de sumar punts: l'escala del truc i els envits. No hi ha encara modalitat 2 contra 2.
>
> Queda per especificar: la modalitat 2 contra 2.

## Modalitat 1 contra 1

Juguen 2 jugadors, un contra l'altre.

### Objectiu del joc

Per defecte, la puntuació objectiu són 24 punts, però és possible fer partides a un número diferent de punts (les partides han de ser configurables). Qui arriba a la puntuació objectiu guanya la partida.

### Baralla

Es juga amb una baralla espanyola sense dosos ni vuits ni nous. Aleshores ens queda una baralla de **36 cartes**:
 - 4 pals: bastos, espases, copes, oros
 - 9 números: as, tres, quatre, cinc, sis, set, deu, onze, dotze.

### Dinàmica del joc

Abans de cada mà es mesclen les cartes i es reparteixen 3 per cada jugador. El jugador que té el primer torn a la primera bassa va rotant a cada mà. A les següents basses té el primer torn el jugador que ha guanyat la bassa anterior i, si aquesta ha acabat en empat, comença el mateix jugador que ja començava la bassa empatada.

Dit d'una altra manera: **un empat no fa canviar mai qui comença**. Això també resol el cas de la primera bassa empatada, on encara no hi ha cap guanyador anterior: torna a començar el mateix jugador.

En el seu torn, un jugador pot jugar **qualsevol** de les cartes que li queden a la mà. No hi ha obligació de seguir el pal ni de superar la carta que hi ha damunt la taula.

### El truc

El truc és una de les dues maneres d'anar sumar punts per apropar-se a la victòria.

Conforme es juguen les basses, ens anem apropant a la resolució del guanyador del truc de la mà. Perquè un jugador guanyi el truc de la mà cal que es doni alguna d'aquestes condicions:
 - Guanyar dues basses.
 - Guanyar la primera bassa i empatar-ne una altra.
 - Empatar la primera bassa i guanyar-ne la segona.
 - Empatar les dues primeres basses i guanyar-ne la tercera.
 - Empatar les tres basses i haver començat a la primera.

Aquestes cinc condicions cobreixen totes les seqüències de basses possibles, sense buits ni solapaments.

La mà **s'acaba tan aviat com el resultat queda decidit**: no es juguen les basses que ja no poden canviar res. Per exemple, si un jugador guanya la primera bassa i empata la segona, ja ha guanyat la mà i la tercera bassa no es juga. Les cartes que quedin a la mà dels jugadors no es mostren.

#### Apostes en el truc

Per defecte, el guanyador del truc de la mà s'emporta un punt, però existeix un sistema d'apostes que pot fer augmentar aquest valor. Es resumeix amb la següent taula:

| Nom Aposta | Valor del truc |
|---|---|
|   | 1 |
| Truc | 3 |
| Retruc | 6 |
| Val Nou | 9 |
| Joc Fora / Val Tot | `puntuació objectiu` |

Si en una mà s'arriba a *Joc Fora* o *Val Tot*, el jugador que guanyi aquest truc guanya suma tants punts com la puntuació objectiu de la partida.

Les regles que regeixen la dinàmica de les apostes són les següents:
 - Un jugador pot decidir pujar l'aposta (per exemple de *Truc* a *Retruc*) en el seu torn i abans de jugar carta.
 - Quan un jugador puja l'aposta, l'oponent ha de decidir si accepta (*veu*) l'aposta, si no l'accepta (*no veu*) o si vol pujar-la (exemple: *Val Nou*). Si la puja, torna a tenir torn de decisió l'altre jugador, que es ara qui es veu en la tesitura d'haver de decidir si accepta/no o si puja l'aposta.
 - Si un jugador accepta una aposta, simplement augmenta el valor del truc i segueix la bassa/mà amb normalitat. El jugador que havia iniciat la ronda d'apostes ha de jugar carta.
 - Si en algun moment un jugador no accepta l'aposta, s'acaba la mà i l'altre jugador guanya els punts que valia el truc en aquell moment (l'aposta no ha estat acceptada, el valor no ha pujat).
 - Les pujades han de ser graduals. Per exemple, si ningú ha apostat no es pot anar directament a *Retruc*, primer s'ha de passar per *Truc*.
 - Quan un jugador puja l'aposta, no pot tornar a fer-ho fins que l'altre jugador no ho hagi fet. Per exemple, si un jugador diu truc, no pot dir retruc; ha d'esperar a que l'altre ho faci i, llavors, desbloqueja la opció de dir *Val Nou*.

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


### Els envits

Els envits son l'altra manera de sumar punts per apropar-se a la victòria.

Cada jugador, en base a les tres cartes que ha rebut per jugar la mà, té intrínseca una puntuació d'envits per la mà. A la primera bassa es quan es determina quin serà el valor de l'aposta a la que es jugarà a envits.

#### Apostes en els envits

L'aposta per defecte és nul·la, zero punts. Si cap dels jugadors decideix activament, en la primera bassa, apostar a envits, no es juga a envits en la mà.

| Nom Aposta | Valor dels envits |
|---|---|
|   | 0 |
| Envit un Punt | 1 |
| Envit | 2 |
| Jo Envit | 4 |
| Dos Mes | 6 |
| Envit la Falta | `la falta` |

El valor de l'aposta *Envit la Falta* és exactament la diferència entre la puntuació objectiu i els punts que porta el jugador que en té més. D'aquesta quantitat en diem *la falta*. Per exemple, si la puntuació objectiu són 24, un jugador té 12 punts i l'altre 5, aleshores *la falta* equival a 12 punts, ja que al jugador que va guanyant li falten 12 punts per arribar a la puntuació objectiu.

Com que *la falta* depèn del marcador, cap al final de la partida pot valer poc. Quan *la falta* val el mateix o menys que un altre graó de valor fix (*Jo Envit* o *Dos Mes*), aquell graó deixa de ser una opció: no té sentit poder pujar a una aposta que val tant o més que apostar-ho tot. Només queden disponibles els graons amb un valor estrictament inferior al de *la falta* en aquell moment, més *Envit la Falta* mateix, que sempre és una opció. Per exemple, si *la falta* val 3 punts, ni *Jo Envit* (4) ni *Dos Mes* (6) es poden cantar; només queden *Envit* (2) i *Envit la Falta* directament.

Les regles que regeixen la dinàmica de les apostes són les següents:
 - Si ningú aposta a envits, la mà segueix el seu curs i només es puntuarà a truc.
 - Un jugador pot decidir pujar l'aposta en el seu primer torn i abans de jugar carta, sempre i quan encara no hagi hagut una aposta de truc (per exemple: si el jugador 1, que comença la primera bassa, diu *truc* i el jugador 2 accepta, el jugador 2 ja no podrà envidar en el seu torn). Hi ha una excepció d'aquesta regla: si el jugador que comença la bassa diu *truc*, l'oponent pot, abans de decidir què fa amb la proposta d'aposta de truc, encetar una aposta d'envits. Aquesta excepció només val per a la **primera** proposta de *Truc* de la mà: si el truc ja ha estat contrapujat (per exemple a *Retruc*), qui ha de respondre ja no pot obrir una ronda d'envits.
 - Quan un aposta a envits, l'oponent ha de decidir si accepta (*veu*) l'aposta, si no l'accepta (*no veu*) o si vol pujar-la (exemple: *Jo Envit*). Si la puja, torna a tenir torn de decisió l'altre jugador, que es ara qui es veu en la tesitura d'haver de decidir si accepta/no o si puja l'aposta.
 - Si un jugador accepta una aposta, simplement augmenta el valor dels envits i segueix la bassa/mà amb normalitat. El jugador que havia iniciat la ronda d'apostes recupera el seu torn, en el que podrà apostar a truc i/o jugar carta.
 - Si en algun moment un jugador no accepta l'aposta, l'altre jugador guanyarà, al final de la mà, els punts que valien els envits en aquell moment. D'això hi ha una excepció: Quan la primera aposta (passem de valor dels envits 0 a valor X) és rebutjada, el valor dels envits passa a ser *Envit un Punt*, és a dir, qui ha volgut pujar l'aposta s'emporta un punt. D'aquesta manera es penalitza no acceptar l'aposta ja que, si no fos així si un jugador decidís sempre que no vol apostar a envits no s'acabaria sumant cap punt d'aquesta manera. És la manera d'evitar el valor zero sempre que algú activament vol apostar a envits.
   Quan la que es rebutja és una **contrapujada** (per exemple, el jugador 1 diu *Envit*, el jugador 2 respon *Dos Mes*, i el jugador 1 no ho veu), es paga el graó **anterior** de l'escala, el que ja estava en joc abans de la contrapujada: en aquest exemple, el jugador 2 s'emporta els 2 punts de l'*Envit*, no els 6 del *Dos Mes* que ha rebutjat. Això és diferent del truc, on rebutjar sempre paga el graó que ja s'havia acceptat abans, sense cap graó intermedi fictici: als envits, en canvi, la primera negativa té aquest graó fictici d'*Envit un Punt* perquè el punt de partida (0) no es pot pagar.
 - Les pujades no cal que siguin graduals. Tant el primer que decideix apostar com el jugador que ha de respondre poden pujar a qualsevol nivell d'aposta d'envits (excepte *Envit un Punt*, que és fictici). Exemples: Jugador 1 diu *Envit la Falta* directament, Jugador 1 diu *Envit* i Jugador 2 respon *Dos Mes*.
 - Un cop tancada l'aposta d'envits encetada per un jugador, aquesta és definitiva, cap jugador torna a tenir paraula sobre les apostes d'envits.


#### Càlcul dels envits

Cada jugador, en base a les tres cartes que ha rebut per jugar la mà, té intrínseca una puntuació d'envits per la mà. La puntuació es calcula com la màxima de les puntuacions entre totes les possibles parelles de les 3 cartes que ha rebut per jugar la mà (és a dir, 1-2, 1-3, 2-3). La puntuació d'una parella de cartes es calcula com a:
 - Si la parella de cartes no *lliga* ==> El valor d'envits de la carta que té màxim valor.
 - Si la parella de cartes *lliga* ==> 20 + la suma dels valors d'envits de les dues cartes de la parella.

Dues cartes *lliguen* si són del mateix pal, amb l'excepció de l'onze de bastos i del deu d'oros. L'onze de Bastos i el deu d'oros *lliguen* amb totes les cartes (i totes les cartes lliguen amb elles, *lligar* és una relació bidireccional).

A continuació, la taula resum dels valors d'envits de cada una de les cartes:

| Valor | Carta | Cartes |
|---|---|---|
| 8 | Onze de bastos | 1 |
| 7 | Deu d'oros | 1 |
| 7 | Sets | 4 |
| 6 | Sisos | 4 |
| 5 | Cincs | 4 |
| 4 | Quatres | 4 |
| 3 | Tresos | 4 |
| 1 | Asos | 4 |
| 0 | Dotzes | 4 |
| 0 | Onzes d'espases, copes i oros | 3 |
| 0 | Deus de bastos, espases i copes | 3 |

Exemples de mans i càlcul d'envits resultat:
 - As de bastos, 6 de bastos, 7 de copes ==> 27 (As de bastos i 6 de bastos = 20 + 6 + 1)
 - 6 d'oros, 6 de bastos, 6 de copes ==> 6 (qualsevol dels 3 = 6)
 - Onze de bastos, 10 de copes, 11 de copes ==> 28 (Onze de bastos i qualsevol dels altres = 20 + 8 + 0)
 - Deu d'oros, 10 de copes, 7 de copes ==> 34 (Deu d'oros i 7 de copes = 20 + 7 + 7)


### El tancament de la mà

Quan s'acaba la mà és el moment de resoldre els envits (si hi ha aposta acceptada en joc) i de sumar els punts.

La primera etapa és la resolució dels envits si hi ha aposta en joc:
 - El jugador que ha encetat l'aposta mostra la seva parella de cartes que fa màxims envits.
 - L'altre jugador, si supera i per tant guanya l'aposta, mostra una parella de cartes amb què superi el valor de la que ha mostrat el jugador que ha encetat l'aposta. No cal que mostri la seva millor parella: n'hi ha prou que en mostri una que superi el valor de l'obridor, i mostra la de valor més baix amb què ja li basta.
 - Si els dos jugadors arriben al mateix valor d'envits, **guanya qui té la mà** (`hand_leader`), independentment de qui hagi obert l'aposta.

Un cop resolt el guanyador dels envits, si és que hi havia aposta acceptada en joc, el guanyador reb els punts que li pertoquen.

És important establir aquest ordre, primer s'otorguen els punts d'envits i després els de truc. Si amb els punts d'envits un jugador ha guanyat la partida, la partida acaba en aquell moment. Aquesta metodologia dona prioritat als envits per sobre del truc, resolent possibles conflictes en situacions on, per exemple, als dos jugadors els falten 2 punts per guanyar i hi ha tant truc com envit en joc, i cada un guanya una de les dues apostes.

Un cop otorgats els punts d'envits (si és que s'havia de fer), s'otorguen els de truc.

Si no hi ha guanyador, seguim amb la següent mà.
