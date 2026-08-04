# Enfocaments per construir agents d'IA — Truc Balear 1 contra 1

> **Estat:** document de disseny, no de decisió. Res d'això s'ha implementat encara.
> Quan se n'aprovi algun, la decisió va a [docs/decisions.md](../docs/decisions.md) i la
> feina a [docs/ROADMAP.md](../docs/ROADMAP.md).
>
> **Abast:** només 1 contra 1, que és l'única modalitat especificada a
> [docs/game-rules.md](../docs/game-rules.md). A la §8 hi ha una nota sobre què d'això
> sobreviu al 2 contra 2.

---

## 1. Per què comença amb mesures i no amb idees

La tria d'enfocament per a un joc d'informació imperfecta no es fa per gust: la decideix la
mida del joc. Abans d'escriure cap proposta he mesurat el joc que hi ha implementat avui a
`engine`, enumerant l'arbre amb `legal_actions()`/`apply_action()` de veritat. Els números
canvien la conversa sencera, i alguns són sorprenents.

### 1.1 Mides mesurades

| Magnitud | Valor | Com s'ha obtingut |
|---|---|---|
| Cartes de la baralla | 36 | `DECK` |
| Mans possibles d'un jugador | **7.140** | C(36,3) |
| Repartiments possibles (les dues mans) | **38.955.840** | C(36,3)·C(33,3) |
| Triples de força diferents | **588** | multiconjunts de `strength()` |
| Classes de mà sense pèrdua d'informació | **1.679** | (força de cada carta, valor de les 3 parelles), canonitzat per permutació |
| Valors d'envit diferents | **22** | de 0 a 7 i de 20 a 35 |
| Seqüències de la ronda d'envits | **30** | des d'una oportunitat d'obrir |
| Seqüències de la ronda de truc | **8** | des d'un primer *truc* |
| Nodes de decisió d'una mà, només jugant cartes | ~63 | mitjana per repartiment |
| Nodes de decisió d'una mà, cartes + truc | ~6.800 | mediana per repartiment |
| Nodes de decisió d'una mà, cartes + envits | ~3.900 | mediana per repartiment |
| Nodes de decisió d'una mà **sencera** | **~430.000** | mediana per repartiment (màx. mesurat 559k) |
| Conjunts d'informació del subjoc de només cartes | **5,1 milions** | record perfecte, història pública completa |
| Estats del solucionador de doble mort del joc de cartes | **2.299.342** | exhaustiu, 588×588 parells × 2 mans; 1 bit per estat ⇒ ~290 KB |
| Estats de marcador amb objectiu 24 | **1.152** | 24·24 marcadors × 2 (qui és mà) |
| Mans com a màxim en una partida | **47** | cada mà reparteix ≥1 punt |

### 1.2 Set coses que aquests números impliquen

**(a) El joc sencer es descompon exactament en subjocs d'una mà.** Cada mà reparteix com a
mínim un punt a algú (`truc_value(NONE) == 1`), i els punts mai baixen. Per tant el reticle de
marcadors és un **DAG**, no un graf cíclic: es pot resoldre per **inducció endarrere** des dels
marcadors propers a l'objectiu cap a (0,0), sense cap iteració de punt fix ni cap problema de
convergència. Això és una propietat forta i poc habitual, i és el que fa que l'opció A de la
§3 sigui realista.

**(b) La ronda d'envits és gairebé un joc separat, i és minúscula.** Passa abans de jugar cap
carta, es tanca per sempre («cap jugador torna a tenir paraula») i el que hi decideixes depèn
d'un sol escalar de 22 valors possibles. 22 valors × 30 seqüències ≈ **660 conjunts
d'informació per seient**. Això és més petit que el Kuhn poker amb tres cartes de sobres:
**es resol a equilibri exacte per programació lineal en mil·lisegons**. Qualsevol enfocament
que tracti els envits com «una acció més a aprendre» està cremant capacitat de model en un
subproblema que es pot regalar resolt.

**(c) El joc de cartes pur és tabulable sencer.** He resolt exhaustivament el subjoc de només
cartes amb informació perfecta (doble mort) per a **tots** els 588×588 parells de triples de
força i totes dues assignacions de mà: **2.299.342 estats en total**. Com que el resultat de
cada estat és un sol bit (quin seient guanya el truc), la taula sencera cap en **~290 KB**.
És a dir: l'equitat de doble mort és una **consulta a taula gratuïta** en temps d'execució.
Qualsevol agent, del més simple al més sofisticat, pot tenir-la com a característica sense
pagar-ne el càlcul.

**(d) Les apostes són el 99,98% del joc, no les cartes.** 63 nodes jugant cartes contra
~430.000 amb les dues escales. La decisió difícil del Truc Balear **no és quina carta jugues,
és quan cantes i quan no veus**. Un agent que jugui les cartes de manera òptima i les apostes
de manera ingènua serà molt més dolent que el contrari. Això inverteix la intuïció que ve dels
jocs de basses clàssics (bridge, botifarra) i s'assembla molt més al pòquer.

**(e) La mà és una desavantatge per al truc.** Amb doble mort i sobre 200.000 repartiments,
qui comença la primera basa guanya el truc el **45,4%** de les vegades. Jugar segon dins d'una
basa val ~4,6 punts percentuals, i la regla dels tres empats i el desempat d'envits a favor de
la mà no arriben a compensar-ho. És una asimetria estructural que qualsevol agent decent ha de
descobrir; val la pena verificar-la aviat perquè és un test d'humilitat barat.

**(f) La qualitat d'una mà per al truc està dominada per una sola carta.** Amb doble mort, la
probabilitat de guanyar el truc segons la millor carta que tens:

| Millor carta (posició a la jerarquia) | 1 | 2 | 3 | 4 | 5 | 6 | 7 (tresos) | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P(guanyar el truc) essent mà | .81 | .75 | .69 | .65 | .60 | .54 | .43 | .33 | .23 | .15 | .10 | .07 | .02 | .00 | .00 |
| Freqüència | .084 | .077 | .074 | .070 | .065 | .060 | .204 | .081 | .125 | .065 | .045 | .020 | .023 | .007 | .001 |

La posició 7 (els quatre tresos) és el 20% de les mans i el punt d'inflexió del joc. Una
característica escalar «millor carta» ja explica la major part de la variància; la segona i la
tercera carta corregeixen sobretot els empats i el joc de la tercera basa.

**(g) Els envits i el truc estan gairebé descorrelacionats… excepte per dues cartes.** El
valor d'envit el fa el pal i el número; la força la fa la jerarquia. Les úniques cartes que són
alhora dominants a les dues escales són l'**onze de bastos** (força 1, envit 8, lliga amb tot) i
el **deu d'oros** (força 2, envit 7, lliga amb tot). Tenir-ne una és el senyal més informatiu
del joc, i és exactament el senyal que un agent que canti sempre que pugui regala.

### 1.3 Distribució exacta del valor d'envit

Calculada exhaustivament sobre C(36,3)·C(33,3) = 38.955.840 repartiments (no és Monte Carlo).

| Valor | P(tenir-lo) | P(guanyar l'envit) essent mà | sense ser mà |
|---|---|---|---|
| 0–7 (no lliga) | **0,343** | ≤ 0,339 | ≤ 0,253 |
| 20 | 0,029 | 0,358 | 0,337 |
| 24 | 0,052 | 0,481 | 0,432 |
| 26 | 0,052 | 0,589 | 0,540 |
| 27 | 0,075 | 0,672 | 0,597 |
| 29 | 0,040 | 0,766 | 0,726 |
| 31 | 0,054 | 0,872 | 0,818 |
| 33 | 0,047 | 0,963 | 0,923 |
| 35 | 0,022 | 1,000 | 1,000 |

Tres lectures immediates:

- **Un terç de les mans no lliguen** i són pràcticament mortes a envits. Amb un 7 sol guanyes
  el 25%. La densitat d'aquest terç és el que fa que hi hagi espai real per fer *bluff*.
- El punt d'indiferència està entre **24 i 25**. Amb 25 essent mà ja ets favorit.
- Ser mà val entre 3 i 7 punts percentuals segons el valor, pel desempat. És prou perquè el
  llindar de cantar hagi de dependre del seient, cosa que un agent amb un sol llindar no pot
  representar.

Aquesta taula, sencera i per als 22 valors, és una **peça d'infraestructura** que hauria
d'existir com a mòdul de `ai` independentment de quin enfocament s'acabi triant.

---

## 2. Un forat a la projecció que s'ha de tapar abans de res (bug ja resolt)

Mesurant això n'he trobat un de gruixut, i afecta tant els agents com els humans.

**La vista no distingeix un envit acceptat d'una contrapujada rebutjada.** Comparant les dues
seqüències:

- A: seient 0 canta *envit*, seient 1 puja a *dos mes*, seient 0 **no ho veu**.
- B: seient 0 canta *envit*, seient 1 **ho veu**.

En tots dos casos la projecció que reben els dos jugadors és idèntica: `envit_level = envit`,
`pending_envit = None`, `envit_opener = 0`, `envit_value = 2`.

Però les situacions no s'assemblen gens. A A, el seient 1 **ja té 2 punts garantits** i no hi
haurà recompte. A B, els 2 punts encara estan per decidir al tancament. La decisió de si val la
pena cantar truc a la resta de la mà depèn directament d'aquesta diferència.

L'estat intern sí que ho sap (`envit_declined_by`), i a la taula de veritat tothom ha sentit el
«no la veig»: és informació **pública**, no censurable. Simplement no travessa
`referee/projection.py`.

**Cal afegir `envit_declined_by` a `PlayerView` i a `AgentView` abans de construir cap agent.**
Si no, tot agent —i tot humà al `cli`— juga la segona meitat de la mà a cegues sobre un punt
que no hauria de ser secret, i qualsevol política apresa aprendrà una mitjana entre dos móns
diferents. També hi falta `last_truc_raiser`; aquest sí que és derivable indirectament (si
`RaiseTruc` no surt a `legal_actions` i l'escala no s'ha exhaurit, l'últim que ha pujat ets tu),
però fer-ho explícit estalvia que cada agent ho torni a deduir.

Reproducció: `ai/` no té encara on posar-ho; el guió que ho demostra és de tres línies sobre
`project()` i `apply_action()`.

---

## 3. Els enfocaments

Cadascun segueix la mateixa plantilla: **idea**, **per què encaixa aquí**, **què s'ha de
construir**, **risc de no convergir**, **temps**, **qualitat esperada**, **cost per jugada**,
**com se'n fan nivells de dificultat** i **on falla**.

La qualitat esperada l'expresso en dues escales:

- **Explotabilitat** (mil·lipunts per mà que li pren la millor resposta). És l'única mesura
  absoluta i no depèn de contra qui juguis. 0 = equilibri de Nash.
- **Nivell humà** subjectiu, de «principiant» a «millor que qualsevol humà del bar».

---

### A — Solució exacta per inducció endarrere sobre el marcador, amb CFR+ a cada mà

**Idea.** Aprofitar 1.2(a): el reticle de marcadors és un DAG. Per a cada un dels 1.152 estats
`(punts_0, punts_1, qui_és_mà)`, resoldre el joc d'una mà com un joc de suma zero d'informació
imperfecta amb **CFR+** (*Counterfactual Regret Minimisation*), on el pagament terminal no és
«punts» sinó **la probabilitat de guanyar la partida des del marcador resultant**, que ja s'ha
calculat en estats posteriors del DAG. Es processen els marcadors en ordre topològic invers
(dels més avançats cap a (0,0)) i s'acaba amb una política tabulada per a tota la partida.

**Per què encaixa aquí.** És l'única proposta que dóna una **garantia**: CFR+ convergeix
monòtonament a l'equilibri del joc abstret, i la descomposició per marcador és **exacta**, no
una aproximació. A més resol de gratis dues coses que als altres enfocaments els costen molt:

- *La falta* i *val tot* valen coses diferents a cada marcador; aquí això és automàtic perquè
  cada marcador és un joc propi.
- El *bluff* apareix sol. No cal ensenyar-li a fer-ne: l'equilibri d'un joc amb un terç de mans
  mortes a envits **conté** una freqüència de bluff òptima, i CFR la troba.

**Què s'ha de construir.**

1. Un motor de recorregut de l'arbre d'una mà independent de `engine` per velocitat (`engine`
   fa `model_copy` de Pydantic a cada acció: ~50 µs per acció, massa per a 10⁹ recorreguts),
   amb una prova de **conformitat** que comprovi, sobre milers de repartiments aleatoris, que
   dóna exactament els mateixos `legal_actions` i estats terminals que `engine`. Això no viola
   cap invariant: `engine` continua sent la font de veritat i la prova ho vigila.
2. Una **abstracció**. Sense abstracció no cap: 5,1 M de conjunts d'informació només amb les
   cartes, multiplicats per ~300 contextos d'aposta i per 1.152 marcadors. Les tres reduccions
   que fan la feina:
   - **Mà → 1.679 classes** (§1.1). És sense pèrdua: `engine` només mira forces i valors de
     parella.
   - **Record imperfecte sobre les cartes vistes.** En comptes de la història pública sencera,
     guardar-ne un resum: resultats de les basses (13 combinacions), carta damunt la taula (16),
     i quantes cartes per damunt de cada llindar de força queden per veure. Passa de 5,1 M a
     ~10⁵.
   - **Agrupació de marcadors.** 1.152 → ~60 representants (per exemple, per `la falta` i per
     `min(punts restants)`), interpolant entremig. Aquesta és l'única aproximació realment
     grollera de tot el pla i és on s'ha de mesurar la pèrdua.
3. Un **calculador de millor resposta** per mesurar explotabilitat. És la peça més valuosa de
   tot el document: sense ella, «l'agent B guanya l'agent A» no vol dir res perquè les relacions
   de força en jocs així **no són transitives**.

**Risc de no convergir.** Pràcticament nul, i és el punt fort. CFR+ té una cota
O(1/T) sobre el regret mitjà i a la pràctica baixa molt més de pressa. El que sí que pot passar
és **convergir bé a un joc equivocat**: si l'abstracció perd informació rellevant, l'agent és
òptim en un joc que no és el Truc Balear i un humà que exploti la diferència el batrà. Aquest
risc es mesura (jugant la política abstreta al joc real i calculant-ne l'explotabilitat sense
abstracció), que és molt millor que no poder-lo mesurar.

**Temps.** El desenvolupament domina, no el càlcul: **3–6 setmanes** de feina per a algú que ja
sap què és CFR, la meitat en l'abstracció i les proves de conformitat. El càlcul, un cop fet:
**1–3 dies de CPU** per a la passada sencera dels ~60 marcadors representants amb l'abstracció
de dalt, i és vergonyosament paral·lel (un procés per marcador). Amb 8 nuclis, una nit.

**Qualitat esperada.** La més alta de totes en absolut. Explotabilitat esperada per sota de
**10–20 mil·lipunts/mà** amb una abstracció decent. **Cap humà no li guanya a llarg termini**, i
—cosa que importa més— no se li pot trobar una debilitat repetible: no és batible amb un truc.

**Cost per jugada.** Una consulta a taula. **Microsegons.** L'artefacte final és un fitxer de
política d'entre 100 MB i uns quants GB segons l'abstracció; comprimit amb quantització a 8 bits
i eliminant les accions de probabilitat ~0, molt menys.

**Nivells de dificultat.** Interpolant la política d'equilibri amb la uniforme:
`π_τ = (1−τ)·π* + τ·uniforme`, o resolent amb menys iteracions de CFR. Totes dues palanques són
contínues i no requereixen tornar a entrenar. Compleix l'invariant 3 de `CLAUDE.md` (dificultat
per soroll, mai per informació extra) de manera literal.

**On falla.** El disseny de l'abstracció és artesania i és on es perd el temps. El fitxer de
política és gran i incòmode de versionar (git-lfs o generar-lo a la CI). I no s'adapta: juga
igual de bé contra un principiant que contra un expert i no explota els errors de ningú —vegeu
l'opció F, que és exactament el pedaç d'això.

---

### B — PIMC amb taula de doble mort precomputada i filtre de partícules

**Idea.** *Perfect Information Monte Carlo*: mostrejar N mans possibles de l'oponent
consistents amb tot el que s'ha vist, resoldre cada món com si fos d'informació perfecta, i
votar. La troballa de §1.2(c) el fa gairebé gratuït: la solució de doble mort del subjoc de
cartes **cap sencera en una taula de ~290 KB**, així que «resoldre cada món» és una
consulta, no una cerca.

La part que normalment es fa malament, i que aquí sí que val la pena fer bé, és la
**inferència**: mantenir un núvol de partícules (mans candidates de l'oponent) amb pesos
bayesians actualitzats a cada acció seva, `w ← w · P(acció | mà, política_model)`. La bonica
del Truc Balear és que el senyal és boníssim: **cantar envit és una declaració quasi directa
sobre el valor d'envit**, que restringeix moltíssim els pals i els números.

**Per què encaixa aquí.** Dóna el 70–80% de la qualitat de l'opció A amb el 10% de la feina, i
els seus components (taula de doble mort, taula d'equitat d'envits, filtre de partícules) són
peces que l'opció A i l'opció E també volen. És l'agent que has de tenir a la setmana 2, no al
mes 3.

**Què s'ha de construir.** La taula de doble mort (mig dia). El filtre de partícules (dos
dies). Un model d'oponent inicial —hi serveix qualsevol política raonable de la §D— per pesar
les partícules. I la política d'aposta, que **no** pot sortir del PIMC (vegeu més avall) i que
convé treure de la taula de §1.3 més un càlcul d'EV sobre la distribució posterior.

**Risc de no convergir.** No n'hi ha: no hi ha entrenament. Però té dues patologies
**estructurals** i conegudes, i totes dues piquen exactament on aquest joc fa mal:

- **Fusió d'estratègies**: PIMC assumeix que jugarà òptimament a cada món per separat, i per
  tant sobreestima les seves pròpies opcions. En un joc on cal jugar la mateixa carta a tots els
  móns, això vol dir sobrevalorar les mans marginals.
- **No pot fer bluff, i no pot detectar-lo.** PIMC promitja sobre móns on ja sap la veritat, i
  en cap d'aquests móns té sentit cantar amb una mà morta. Un agent PIMC pur **mai** cantarà
  *envit la falta* amb un 6, i un humà que se n'adoni el desmuntarà en tres mans.

La conseqüència de disseny és clara: **PIMC per a les cartes, una altra cosa per a les
apostes**. Donada §1.2(d), això vol dir que PIMC per si sol resol la part fàcil del joc.

**Temps.** **1–2 setmanes** en total. Sense entrenament.

**Qualitat esperada.** Joc de cartes gairebé perfecte. Apostes segons què hi posis a sobre.
Explotabilitat de l'ordre de **100–300 mil·lipunts/mà** amb apostes per llindars decents.
**Nivell de bon jugador de bar**: guanya la gran majoria d'humans ocasionals, perd contra un
expert que s'adoni que mai no fa bluff.

**Cost per jugada.** N consultes a taula amb N ≈ 100–1.000 partícules: **~1 ms**. Es pot jugar
en temps real sense pensar-hi.

**Nivells de dificultat.** Baixant N (menys partícules → més soroll) i degradant la
inferència (partícules uniformes en comptes de pesades). Molt natural i molt fàcil de calibrar.

**On falla.** El sostre. No arribarà mai al nivell de l'opció A perquè la seva limitació és
conceptual, no de còmput: llençar-hi 100× més partícules no li ensenya a fer bluff.

---

### C — IS-MCTS amb determinització i self-play

**Idea.** *Information Set MCTS*: un sol arbre les vores del qual són **conjunts
d'informació** (no estats), amb una determinització nova a cada iteració. Amb *smooth UCT* per
tenir estratègies mixtes en comptes de deterministes, que és el que evita la pega de PIMC de no
poder fer bluff. És l'enfocament que ja apunta [ai/README.md](README.md) i el ROADMAP.

**Per què encaixa aquí.** Amb ~430.000 nodes per mà, un IS-MCTS amb 10.000–50.000
simulacions cobreix una fracció significativa de l'arbre d'una mà, cosa que no passa a Go ni al
bridge. I la mida de l'arbre d'apostes (§1.2(d)) és precisament on la cerca aporta més: les
seqüències de cantada són curtes i el pagament s'hi avalua exactament.

**Què s'ha de construir.** L'arbre IS-MCTS, la determinització consistent amb la inferència
(reutilitzant el filtre de l'opció B: determinitzar **mostrejant del posterior**, no
uniformement — és la diferència entre un IS-MCTS mediocre i un de bo), i una política de
sortida per als nodes fulla (la taula de doble mort de §B com a avaluació terminal barata en
comptes de fer *rollouts* aleatoris, que estalvia un ordre de magnitud).

**Risc de no convergir.** Mitjà i subtil. IS-MCTS **no** convergeix a l'equilibri de Nash en
general; convergeix a alguna cosa raonable però no caracteritzada. Si a sobre s'hi posa
self-play per afinar el model d'oponent, es poden veure **cicles**: A explota B, B s'adapta i
explota A, i el nivell absolut no puja. Es detecta bé si es manté una **piscina d'oponents
congelats** i s'hi mesura contínuament en comptes de mirar només el darrer.

**Temps.** **2–4 setmanes** de desenvolupament. Si es fa self-play per ajustar el model
d'oponent i els hiperparàmetres, unes **hores o dies** de CPU. Es pot fer sense self-play i
funciona igual, només una mica pitjor.

**Qualitat esperada.** Explotabilitat de l'ordre de **50–150 mil·lipunts/mà**. Millor que PIMC
perquè sí que pot fer bluff; pitjor que A perquè no té garantia. **Nivell de jugador expert**,
prou per no avergonyir-se.

**Cost per jugada.** Amb 20.000 simulacions i avaluació per taula: **50–300 ms**. Còmode per a
un joc per torns, ajustable directament amb el pressupost de simulacions.

**Nivells de dificultat.** El pressupost de simulacions és una palanca de dificultat perfecta i
és exactament el que demana l'invariant 3 de `CLAUDE.md` («profunditat de cerca i soroll»).
Aquest enfocament és el que millor s'ajusta a la lletra del que ja hi ha escrit al projecte.

**On falla.** Molts hiperparàmetres i cap senyal clar de quan estàs a prop del sostre.
Sense el calculador de millor resposta de l'opció A, no sabràs mai si l'has afinat bé o si
només l'has afinat contra tu mateix.

---

### D — Política paramètrica compacta calibrada per regret, no per intuïció

**Idea.** Aquesta és la teva primera idea (característiques de probabilitat + llindars), amb un
canvi: **els llindars no els poses tu**. Es defineix una família de polítiques amb ~100–200
paràmetres —logits lineals o un arbre poc profund sobre les característiques— i s'hi ajusten
els paràmetres per **iteració de millor resposta** dins de la família (fictitious play
paramètric), o per CMA-ES contra una piscina d'oponents.

El canvi crític respecte de la versió manual: la política ha de sortir **estocàstica**
(softmax sobre logits, no `if valor > 27`). Amb llindars durs, la política és determinista i
**trivialment explotable**: un oponent que t'observi 30 mans dedueix el teu llindar i juga
perfectament contra teu per sempre. Amb softmax, la freqüència de bluff és un paràmetre més i
s'aprèn.

**Característiques que suggereixo** (totes calculables des d'`AgentView` en microsegons):

| Característica | D'on surt |
|---|---|
| `envit_value` propi (0–35) | `view.your_envit.value` |
| P(guanyar l'envit) exacta, condicionada a ser mà o no | taula de §1.3 |
| Força de la millor carta i de la segona | `strength()` |
| P(guanyar el truc) per doble mort | taula de §1.2(c), marginalitzada |
| Nombre de cartes més fortes que la meva millor que encara no s'han vist | comptatge |
| `la falta` pròpia i de l'oponent | `target_score − scores` |
| Punts en joc ara mateix (truc + envit) | `truc_value` + `envit_value` |
| Basses guanyades/empatades fins ara | `view.tricks` |
| Si l'oponent ha cantat, i a quin graó | `envit_level`, `truc_level` |
| Marcador relatiu normalitzat | `(scores[me] − scores[opp]) / target_score` |

**Per què encaixa aquí.** És **interpretable**. Podràs mirar els coeficients i dir «amb 26
essent mà, canta el 62% de les vegades», comparar-ho amb el que fas tu a la taula, i discutir-ho.
Cap altre enfocament d'aquest document et dóna això. I és la millor manera de fer nivells de
dificultat *creïbles*: un agent fàcil no ha de ser un agent que jugui a l'atzar, ha de ser un
agent que jugui com un principiant, i «com un principiant» és un punt concret de l'espai de
paràmetres, no soroll.

**Què s'ha de construir.** Les taules de característiques (que ja les vols per a tot). El bucle
de millor resposta. Un mòdul de simulació a `sim/` que jugui 10⁵–10⁶ partides ràpid.

**Risc de no convergir.** Baix però real: la iteració de millor resposta dins d'una família
paramètrica **pot ciclar** perquè la família no és convexa. Es mitiga amb *fictitious play*
(jugar contra la mitjana històrica, no contra l'últim) i mesurant sempre contra una piscina
congelada. Al pitjor dels casos et quedes amb el millor punt trobat, que ja és útil.

**Temps.** **1 setmana** de desenvolupament. **Hores** de còmput. És, de llarg, el millor
rendiment per hora invertida.

**Qualitat esperada.** Explotabilitat de **300–800 mil·lipunts/mà**. **Nivell de jugador de bar
sòlid.** No és un agent fort en termes absoluts, però és un **excel·lent oponent de referència**
i un magnífic model d'oponent per a les opcions B, C i F.

**Cost per jugada.** Un producte escalar. **Nanosegons.** Es pot executar dins del bucle
d'entrenament de qualsevol altra cosa sense notar-ho.

**On falla.** El sostre és la família de característiques. Si hi falta una interacció
important (per exemple, que el llindar d'envit depengui de si tens l'onze de bastos *i* del
marcador), la política no la pot representar per bé que la calibris. Es diagnostica comparant-la
amb l'opció A al mateix conjunt de situacions.

---

### E — Deep CFR o NFSP (i per què **no** Deep Q-Learning)

**Idea.** Substituir la taula de l'opció A per xarxes neuronals. **Deep CFR** aproxima el
regret contrafactual amb una xarxa i mostreja l'arbre; **NFSP** (*Neural Fictitious
Self-Play*) manté dues xarxes, una de millor resposta i una de política mitjana, i juga la
mitjana. Totes dues tenen garanties de convergència a l'equilibri en el límit.

**Avís important sobre la teva llista.** *Deep Q-Learning* i, en general, l'RL de millor
resposta **no convergeix** en jocs de suma zero d'informació imperfecta. Q-learning aprèn una
política **determinista** (argmax de Q), i en aquest joc la política òptima és necessàriament
**mixta**: si sempre cantes *envit la falta* amb ≥30 i mai amb menys, ja he après a jugar
perfectament contra teu. El que veuràs a la pràctica és exactament això: la corba
d'aprenentatge puja, l'agent bat el seu antecessor, i **no puja el nivell absolut** —cicla.
És un mode de fallada tan clàssic com difícil de veure si només mires «guanya el 55% al
checkpoint anterior», i per això la piscina d'oponents congelats i la mesura d'explotabilitat
no són opcionals.

Si vols RL de política, PPO amb regularització d'entropia i *self-play* contra una lliga és
molt menys dolent que DQN, però continua sense garanties. **Deep CFR és l'opció correcta
d'aquesta família.**

**Per què encaixa aquí… i per què potser no cal.** Deep CFR existeix per a jocs massa grans per
tabular. El Truc Balear 1 contra 1, després de l'abstracció de §A, **no ho és**. Fer Deep CFR
aquí és portar un canó a una baralla de carrer: pagaràs setmanes de GPU i inestabilitat per
arribar més o menys on t'hauria portat una taula.

**On sí que val la pena:** com a **pas cap al 2 contra 2** (§8), on el joc creix uns quants
ordres de magnitud i la tabulació deixa de ser viable. Fer-ho ara en 1 contra 1, amb l'opció A
com a **referència exacta contra la qual validar-lo**, és una inversió raonable si l'objectiu
real és el 2 contra 2.

**Risc de no convergir.** Alt en la pràctica, encara que la teoria digui que sí. Els problemes
típics: la xarxa de regret col·lapsa a mesura que els regrets creixen sense fita, la memòria de
reproducció es desequilibra, i el mostreig d'accions externes té una variància brutal a
l'escala d'apostes on hi ha graons de valor molt diferent (`la falta` contra `envit`).

**Temps.** **4–8 setmanes** de desenvolupament i depuració. **Dies o setmanes de GPU** per a
un entrenament que valgui la pena. Amb molta diferència, el més car de tot el document.

**Qualitat esperada.** Si surt bé, explotabilitat comparable a l'opció A
(**20–80 mil·lipunts/mà**). Si surt malament, indistingible de l'opció D però després de dues
setmanes de GPU. La variància del *resultat del projecte* és el que el fa arriscat, no la del
gradient.

**Cost per jugada.** Una passada endavant: **~1 ms** en CPU. El model són uns quants MB, molt
més manejable que la taula de l'opció A.

**Nivells de dificultat.** Barrejant amb la uniforme, o guardant *checkpoints* d'entrenament
(el de la iteració 100 és un principiant, el de la 10.000 un expert). Aquesta segona palanca és
elegant i dóna un espectre de dificultat molt natural.

**On falla.** El cost, la depuració, i la temptació de creure't les corbes d'entrenament. Sense
la mesura d'explotabilitat de l'opció A, un Deep CFR mal entrenat és indistingible d'un de ben
entrenat.

---

### F — Capa d'explotació amb model bayesià de l'oponent

**Idea.** Aquesta **no és una alternativa a les anteriors, és una capa a sobre**, i la poso
perquè és la que més diferència farà quan hi juguis tu.

Un agent d'equilibri (A, E) està dissenyat per no perdre contra el pitjor oponent possible. Un
humà real **no** és el pitjor oponent possible: és sistemàticament esbiaixat, i sempre en les
mateixes direccions (no veu massa sovint els envits alts, canta massa poc amb mans mitjanes,
paga *retruc* amb massa freqüència a la tercera basa). Un agent d'equilibri deixa tots aquests
punts damunt la taula.

La construcció: definir un conjunt petit d'**arquetips** de comportament (`tímid`, `agressiu`,
`equilibri`, `mai fa bluff`, `sempre paga`), precalcular la **millor resposta** contra cadascun
—amb la maquinària de l'opció A ja construïda, això és gairebé de franc—, mantenir un
**posterior de Dirichlet** sobre quin arquetip és l'oponent actual, i jugar una barreja de les
millors respostes ponderada pel posterior.

**Explotació segura.** El perill obvi és que un oponent intel·ligent t'enganyi el model i
t'exploti la millor resposta. Es controla limitant quant es permet allunyar-se de l'equilibri:
`π = (1−λ)·π_equilibri + λ·π_millor_resposta`, amb λ que creix amb la confiança del posterior i
amb una cota dura que garanteix que mai no perds més de ε contra ningú. És un resultat
conegut de la literatura de pòquer i encaixa exactament aquí.

**Per què encaixa aquí.** El Truc Balear és un joc de **lectura**, i un agent que no llegeix
l'oponent falla el que el joc realment demana. A més, en 1 contra 1 les sessions són llargues
(fins a 47 mans per partida, i moltes partides seguides), així que hi ha dades de sobres per
identificar l'arquetip.

**Què s'ha de construir.** Els arquetips (els pots escriure tu a mà en una tarda: en saps
prou). L'actualització bayesiana. Les millors respostes precalculades. La barreja segura.

**Risc de no convergir.** No n'hi ha —no hi ha entrenament. El risc és **d'identificació**:
si els arquetips no cobreixen l'oponent real, el posterior es queda plantat en el més semblant
i l'explotació no serveix de res. Es mitiga amb un arquetip «desconegut» que sigui l'equilibri
pur i que reculli tota la massa de probabilitat quan cap altre no encaixa.

**Temps.** **1–2 setmanes** un cop existeix qualsevol de les opcions A, C o D com a base.

**Qualitat esperada.** Explotabilitat **més alta** que la base (per definició: t'allunyes de
l'equilibri a canvi de guanyar contra qui no hi és). Però **guanys reals contra humans molt més
grans**: contra un humà mitjà, l'esperaria a **1,5–3× el marge de victòria** de la mateixa base
sense la capa. És la diferència entre un agent que et guanya i un agent que sembla que et
llegeixi el pensament.

**Cost per jugada.** Una barreja de polítiques: **microsegons**.

**Nivells de dificultat.** λ **és** el comandament de dificultat, i és el més satisfactori de
tots: λ=0 és un rival correcte i impersonal; λ alt és un rival que se n'adona que sempre pagues
els envits i comença a canta'ls-te.

**On falla.** Contra un oponent que juga a enganyar el model, i contra un oponent que canvia
d'estil (cal una finestra que oblidi el passat llunyà). Cap dels dos és un problema greu si la
barreja segura està ben posada.

---

## 4. Comparativa

| | A — CFR exacte | B — PIMC + inferència | C — IS-MCTS | D — Política paramètrica | E — Deep CFR | F — Capa d'explotació |
|---|---|---|---|---|---|---|
| **Desenvolupament** | 3–6 set. | 1–2 set. | 2–4 set. | **1 set.** | 4–8 set. | 1–2 set. (sobre una base) |
| **Còmput** | 1–3 dies CPU | cap | hores–dies CPU | hores CPU | **dies–set. GPU** | cap |
| **Convergència** | **garantida** | n/a | no caracteritzada | pot ciclar | teòrica, fràgil a la pràctica | n/a |
| **Explotabilitat (mp/mà)** | **10–20** | 100–300 | 50–150 | 300–800 | 20–80 (si surt bé) | pitjor que la base, a posta |
| **Nivell contra humans** | imbatible | bo | expert | bar sòlid | imbatible o mediocre | **el que més guanya** |
| **Sap fer bluff** | **sí, òptim** | **no** | sí | sí (si és estocàstica) | sí | hereta la base |
| **Temps per jugada** | µs | ~1 ms | 50–300 ms | ns | ~1 ms | µs |
| **Mida de l'artefacte** | 0,1–5 GB | ~5 MB | ~5 MB | ~10 KB | ~10 MB | + arquetips |
| **Interpretable** | no | parcialment | no | **sí** | no | **sí** |
| **Escala a 2v2** | no | sí | sí | sí | **sí** | sí |
| **Palanca de dificultat** | barreja amb uniforme | nombre de partícules | **simulacions** | paràmetres | *checkpoints* | **λ** |

---

## 5. Ruta que recomanaria

No són alternatives excloents: comparteixen infraestructura i cadascuna fa millor la següent.

**Passa 0 — tapar el forat.** `envit_declined_by` (i `last_truc_raiser`) a `PlayerView` i
`AgentView`. Mig dia. Bloqueja tota la resta. (bug ja resolt)

**Passa 1 — la infraestructura compartida** (~1 setmana). Val per a *tots* els enfocaments:

- `sim/` de veritat: jugar N partides entre dos agents, amb llavor, ràpid. (fet: `match.py`,
  `arena.py`)
- Taula exacta d'equitat d'envits (§1.3) i taula de doble mort del joc de cartes (§1.2(c)). (fet:
  `ai/tables/envit_equity.py`, `ai/tables/double_dummy.py`, decisió 015)
- Un recorregut ràpid de l'arbre d'una mà amb prova de conformitat contra `engine`. (fet:
  `ai/fasthand.py`; mesurat ~4-5× més ràpid, no les ≥50× d'aquesta secció — vegeu ai/README.md)
- **Repartiments duplicats** per avaluar: jugar cada repartiment dues vegades amb els seients
  intercanviats. Redueix la variància de la comparació entre agents en un factor de ~4 i és el
  primer que has de tenir si vols mesurar res amb pocs milers de partides. (fet:
  `sim.match.play_duplicate`)

**Passa 2 — l'opció D** (~1 setmana). Et dóna de seguida un oponent decent al `cli`, un model
d'oponent per a la inferència, un punt d'ancoratge d'Elo i una base de comparació interpretable.
(fet: `ai/features.py`, `ai/policy.py`, `ai/policy_agent.py`, catàleg `policy`/`policy-facil`.
Calibrat amb `sim.calibrate` — pujada de turó des d'un prior interpretable, no el *fictitious
play* complet d'aquesta secció; decisió 016. Resultat: ~62-65% contra `dummy`, validat fora de
mostra — un oponent de bar decent, no el «bar sòlid» de 300-800 mil·lipunts/mà que apuntava
aquesta taula; pujar-hi el sostre amb *fictitious play* de debò queda per a la fita 6.)

**Passa 3 — l'opció B** (~1–2 setmanes). Puja molt el nivell amb poca feina i construeix el
filtre de partícules, que és la peça que després reutilitzen C i F.

**Passa 4 — bifurcació.** Aquí es decideix segons què vols de debò:

- Si vols **el millor agent possible en 1 contra 1** i un oracle per mesurar-ho tot: **opció A**.
- Si vols **un agent fort ja i preparar el 2 contra 2**: **opció C**, que és a més el que ja diu
  el ROADMAP.
- Si el 2 contra 2 és l'objectiu real i a curt termini: **opció E**, però amb l'opció A feta
  abans per tenir contra què validar-la.

**Passa 5 — l'opció F**, sobre el que hi hagi. És la que farà que jugar-hi sigui divertit.

---

## 6. Com mesurar-ho, que és la meitat de la feina

Aquesta secció no és opcional. En jocs així, mesurar malament costa més temps que implementar
malament.

**Explotabilitat, no percentatge de victòries.** Les relacions de força **no són transitives**:
és perfectament possible que A guanyi B, B guanyi C i C guanyi A. Un agent que millora al
*round robin* pot estar empitjorant en absolut. L'única mesura absoluta és quant li pren la
millor resposta, i per això el calculador de millor resposta és la peça de més valor de tot el
projecte d'IA —fins i tot si no acabes fent l'opció A.

**Repartiments duplicats sempre.** Jugar cada repartiment dues vegades amb els seients
intercanviats elimina la major part de la variància de les cartes. Sense això, distingir dos
agents que es porten 20 mil·lipunts/mà demana ~10⁶ partides; amb això, ~10⁵.

**Piscina d'oponents congelats.** Mesurar contra `RandomAgent`, contra la política de la §D,
contra versions antigues d'un mateix, i contra tu. Mai només contra l'últim *checkpoint*: és
així com els cicles passen desapercebuts durant setmanes.

**Ancoratge d'Elo.** `RandomAgent` fixat a Elo 0 com a referència immòbil, perquè els números
de dues sessions d'entrenament diferents siguin comparables.

**Intervals de confiança.** Amb 10.000 partides duplicades, el marge d'error d'una diferència de
percentatge de victòries és de ±1 punt aproximadament. Molta comparació d'agents es fa amb
menys partides que això i acaba mesurant soroll.

---

## 7. Encaix amb els invariants del projecte

| Invariant de `CLAUDE.md` | Com el respecten aquestes propostes |
|---|---|
| 1. El motor és pur i determinista | Cap agent modifica `engine`. El recorregut ràpid de l'arbre (§A) és codi de `ai`, amb prova de conformitat contra `engine` |
| 2. DAG amb `engine` a la base | Tot això viu a `ai`, que només importa `engine`. Les taules precalculades són artefactes de dades, generats per un guió de `sim` |
| 3. L'IA és un client més | Totes les característiques de la §D surten d'`AgentView`. Cap enfocament necessita `GameState`. **Excepció: cal ampliar `AgentView` amb informació que ja és pública** (§2) |
| 3b. Dificultat per cerca i soroll | Cada enfocament té la seva palanca a la taula de §4; cap no passa per donar informació extra |
| 4. El referee projecta | La §2 és precisament un canvi a `projection.py`, no un filtre al client |
| 5. Estat immutable | Sense conseqüències: la cerca copia estats, no els muta |
| Sense dependències externes a `engine` | Les xarxes neuronals (§E) viurien a `ai`, mai a `engine` |

Una nota sobre l'invariant 3 i la decisió 002: la restricció que l'agent només vegi la vista
censurada és **exactament el que fa interessant** aquest problema, i no costa gens de complir
en cap dels sis enfocaments. La determinització (§B, §C) i la inferència bayesiana existeixen
precisament per treballar amb informació parcial; l'única cosa que sí que cal és que la vista
contingui tot el que és **públic** de veritat, que ara mateix no passa.

---

## 8. Què d'això sobreviu al 2 contra 2

Encara no hi ha regles escrites per al 2 contra 2, així que això és especulatiu, però condiciona
la tria d'ara:

- **Deixa de ser un joc de suma zero de dos jugadors.** Passa a ser d'equip amb informació
  imperfecta i comunicació implícita (i senyes, si n'hi ha). CFR continua aplicant-se al joc
  d'equip amb els dos membres com un sol jugador d'informació imperfecta, però la mida explota.
- **L'opció A deixa de ser viable per tabulació**, gairebé segur. El seu valor passa a ser el de
  **referència exacta** en el subjoc de 1 contra 1.
- **Les opcions B, C, D i F s'hi generalitzen** sense canvis conceptuals; només creix el nombre
  de mans a inferir (dues d'ocultes en comptes d'una).
- **L'opció E és la que hi escala de veritat**, i és l'argument principal per fer-la abans
  encara que en 1 contra 1 no calgui.

Si el 2 contra 2 és un objectiu ferm, la ruta de la §5 no canvia, però la bifurcació de la
passa 4 s'ha d'inclinar cap a E amb A com a validador.
