# Decisions d'arquitectura

Una entrada per decisió: què es va decidir, per què, i què s'hi va renunciar. Serveix per no rediscutir el mateix d'aquí a sis mesos.

---

## 001 — Monorepo en lloc de múltiples repositoris

**Decisió:** un sol repositori amb paquets separats.

**Per què:** un sol desenvolupador. Separar en repositoris obliga a versionar i coordinar desplegaments entre components que canvien alhora. La separació de responsabilitats s'aconsegueix amb fronteres de paquet, no de repositori.

**Quan revisar-ho:** si entra més gent, si s'obre la plataforma a agents de tercers, o si algun component passa a tenir una cadència de release pròpia.

---

## 002 — L'IA és un client, no un servei privilegiat

**Decisió:** l'agent d'IA es connecta pel mateix protocol que un humà i rep la mateixa vista censurada.

**Per què:** si l'agent veu cartes ocultes no es pot avaluar si juga bé. A més, l'agent es converteix en la millor prova d'integració del protocol.

**Renúncia:** l'agent no pot fer cerca perfecta; ha de treballar amb determinització sobre informació parcial.

---

## 003 — `gateway` fusionat amb `referee` a l'inici

**Decisió:** no separar-los fins que el codi ho demani.

**Per què:** no hi ha cap raó d'escala ni d'equip que ho justifiqui ara.

**Quan revisar-ho:** quan la lògica de lobby i identitat sigui prou gran com per fer sorollós el fitxer de rutes del referee.

---

## 004 — La CI completa no s'executa a cada push a `develop`

**Decisió:** limitar l'execució completa del pipeline de GitHub Actions. El criteri concret és:

| Workflow | Quan s'executa | Què fa |
|---|---|---|
| `.github/workflows/quick.yml` | push a `develop` i PR cap a `develop` | `ruff check`, `ruff format --check`, `mypy` i `pytest -m "not slow"`, amb una sola versió de Python |
| `.github/workflows/ci.yml` | PR cap a `main` i execució manual | tot l'anterior amb matriu de versions, més les proves lentes i la porta de cobertura d'`engine` |

**Per què:** `develop` és el tronc de treball i s'hi integra sovint; una espera llarga a cada
push penalitza precisament el que volem fomentar, que és integrar sovint amb branques de vida
curta. Les proves cares són les simulacions de milers de partides, i no cal executar-les per
saber si un canvi puntual trenca res. `main` només rep merges per PR manual per fer una
release, així que és el punt natural per pagar el pipeline sencer.

**Renúncia:** un canvi pot viure a `develop` unes hores sense haver passat mai les proves
lentes. S'accepta: es descobrirà al PR cap a `main`, abans que arribi a una release.

**Quan revisar-ho:** si els PR cap a `main` comencen a fallar sovint per coses que la
comprovació ràpida hauria pogut detectar, o si la suite lenta baixa prou de temps com per
poder-la executar a `develop`.

---

## 005 — La porta de cobertura només s'aplica a `engine`

**Decisió:** exigir un 90% de cobertura a `engine` i cap llindar a la resta de paquets.

**Per què:** `engine` és pur i determinista, sense entrada/sortida ni estat global, així que
es pot cobrir sencer sense muntatges artificiosos. A més és on viuen les regles del joc, que
és el que realment ha de ser correcte. Un llindar global mitjanaria `engine` amb codi de
xarxa i d'interfície, i amagaria forats precisament a la part que importa.

**Renúncia:** `referee`, `ai` i `sim` poden tenir cobertura baixa sense que la CI en digui res.
Es compensa amb el fet que el simulador i l'agent d'IA són, de facto, la prova d'integració
del protocol (decisió 002).

**Quan revisar-ho:** quan `referee` tingui prou lògica pròpia com perquè valgui la pena
posar-hi un llindar propi.

---

## 006 — Un client de terminal (`cli`) com a primer client

**Decisió:** afegir un component `cli/` (paquet `truc_cli`) que juga una partida d'1 contra 1
a la mateixa pantalla, i deixar la decisió de l'stack del frontend per més endavant.

**Per què:** la primera fita és tenir una versió jugable d'extrem a extrem. Triar l'stack del
frontend és una decisió que costa de desfer i que no cal prendre per validar que el motor, el
protocol i la censura funcionen. Un client de terminal exercita exactament el mateix camí
(`engine` → `referee` → WebSocket → client) amb molta menys feina, i queda com a eina de
depuració fins i tot quan hi hagi web.

Això amplia el graf de dependències amb una aresta nova: `cli` → `referee`. El DAG segueix
sent un DAG i `engine` continua a la base. `cli` depèn de `referee` només pels models del
protocol, que en són la font de veritat, i de `engine` només pels tipus del domini que
pinta: no crida mai `legal_actions()` ni `apply_action()`.

**Renúncia:** els models del protocol viuen a `referee`, de manera que instal·lar el client
arrossega FastAPI i uvicorn, que no li fan cap falta.

**Quan revisar-ho:** quan hi hagi frontend web. Si aleshores molesta que el client
s'arrossegui el servidor, els models del protocol es poden extreure a un paquet propi.

---

## 007 — La jerarquia de cartes viu a `engine`, no a `content/`

**Decisió:** tenir l'ordre de força de les cartes com una constant de Python a
`engine/src/truc_engine/hierarchy.py`, i deixar `content/cards/` buit de moment.

**Per què:** la jerarquia és una **regla**, no una dada de configuració, i les regles viuen a
`engine`. A més, l'invariant 1 prohibeix que `engine` faci entrada/sortida, de manera que no
podria llegir-se un fitxer de `content/` ni que volgués: caldria que li ho injectés algú de
fora, i això és complexitat que ara mateix no compra res. Amb la jerarquia com a constant,
`hierarchy.py` es pot comparar línia a línia amb la taula de `docs/game-rules.md`.

**Renúncia:** afegir una variant amb una jerarquia diferent voldrà dir moure això a dades i
escriure el carregador, en lloc de només posar-hi un fitxer.

**Quan revisar-ho:** quan hi hagi una segona variant de debò (Truc Valencià, posem-hi).
Aleshores el carregador viu fora d'`engine` i la jerarquia entra per paràmetre.

---

## 008 — L'agent decideix, el client parla

**Decisió:** `ai` és lògica de decisió pura; qui parla pel WebSocket és `cli`. L'agent tria
d'entre `AgentView.legal_actions`, un `Protocol` estructural que `truc_referee.PlayerView`
compleix sense que `ai` l'hagi d'importar.

**Per què:** l'invariant 2 posa `engine` a la base del DAG i prohibeix que hi importi res del
projecte, però no diu res de si `ai` pot importar `referee`. Fer-ho igualment lligaria
l'agent a un client de xarxa concret just quan encara no en necessita cap: el `cli` ja obre
la connexió i ja sap distingir la vista pròpia. Amb un `Protocol` estructural, `ai` es queda
important només `engine` i guanya una aresta nova al graf, `cli` → `ai`, que segueix sent un
DAG.

**Renúncia:** l'agent encara no és literalment un client de WebSocket. Si el `referee` ha
d'asseure agents pel seu compte (per exemple, per jugar en absència d'un humà), caldrà una
peça addicional que faci de pont entre `Agent` i el protocol.

**Quan revisar-ho:** a la fita 3, si el `referee` ha de poder seure un agent sense passar pel
`cli`.

---

## 009 — La puntuació objectiu la fixa qui crea la partida

**Decisió:** `JoinGame` porta un camp opcional `target_score`. Es té en compte només quan
`game_id` encara no existeix; si la partida ja hi és, s'ignora.

**Per què:** la puntuació objectiu és una propietat de la partida, no del servidor. Fixar-la
amb una variable d'entorn o un paràmetre de `create_app` obligaria a reiniciar el servidor
per canviar-la, i totes les partides que hi visquessin a sobre haurien de compartir el mateix
valor. Passar-la pel protocol la deixa triar a qui obre la taula, com qualsevol altra opció
de partida, sense tocar el servidor.

**Renúncia:** el segon jugador no pot triar una puntuació diferent de la que ja ha fixat el
primer; si ho intenta, se l'ignora en silenci. Amb dos seients i cap lobby que ho negociï
abans, no hi ha cap altra banda raonable de decidir un conflicte.

**Quan revisar-ho:** quan hi hagi lobby (fora de `gateway`, decisió 003) i calgui negociar les
opcions de partida abans de crear-la.

---

## 010 — La ronda d'apostes és una `Phase`, i `RaiseBet` porta el graó

**Decisió:** afegir `Phase.BETTING` a `engine.state.Phase` en lloc de codificar la ronda
d'apostes dins de `Phase.PLAYING` amb un camp a part. I fer servir una sola acció `RaiseBet(level=...)`
per pujar l'aposta, tant per obrir l'escala com per contrapujar, en lloc de les quatre que
apuntava el ROADMAP (`CallTruc`, `Accept`, `Decline`, `RaiseBet`).

**Per què:** «cantar truc» i «pujar a retruc» són la mateixa transició —passar `pending_bet`
al graó següent i canviar el torn de decisió— en graons diferents de la mateixa escala.
Separar-ho en `CallTruc` i `RaiseBet` hauria duplicat aquesta transició en dos camins de codi
gairebé idèntics. Portar `level` explícit al missatge —sempre `next_bet()` del graó en
joc— fa que el protocol s'entengui sense recalcular regles al client, i que `apply_action()`
rebutgi tot sol una acció construïda sobre una vista antiga (la comprovació `action in
legal_actions(state)` ja ho cobreix).

Fer-ho amb una `Phase` pròpia, en lloc d'un booleà o un camp opcional sobre `Phase.PLAYING`,
manté `legal_actions()` com un simple `if phase is ...` per branca, i deixa que
`referee.projection.your_turn` es continuï calculant amb una comprovació de fase, ara sobre
`ACTIVE_PHASES = {PLAYING, BETTING}` en lloc d'una sola fase.

**Renúncia:** `Phase` és part del protocol servit per `PlayerView.phase`, i els missatges són
`extra="forbid"`: afegir-hi un membre és un canvi trencador per a qualsevol client que encara
no el conegui (el `cli` d'aquest mateix repositori n'és el primer a actualitzar-se). El ROADMAP
de la fita 2 assumia que `GameState` no calia tocar-lo; això només era cert per a les
*signatures* de `legal_actions()`/`apply_action()`, no pel contingut de l'estat: calen quatre
camps nous (`bet_level`, `pending_bet`, `bet_opener`, `last_raiser`) que `deal.start_hand()`
ha de reinicialitzar a cada mà.

**Quan revisar-ho:** a la fita 4, quan arribin els envits. Si acaben necessitant el seu propi
enclavament de torn, caldrà decidir si hi entren com una altra `Phase` o si BETTING es
generalitza per cobrir totes dues coses.

---

## 011 — Els envits tenen la seva pròpia `Phase`, escala i camps d'estat

**Decisió:** afegir `Phase.ENVIT_BETTING` com a fase pròpia, independent de `Phase.TRUC_BETTING`
(no una generalització d'una `BETTING` compartida, tal com deixava obert la decisió 010), i
renombrar simètricament tot el que abans es deia «bet» a seques: `BetLevel` → `TrucLevel`,
`bet_level` → `truc_level`, `RaiseBet`/`Accept`/`Decline` → `RaiseTruc`/`AcceptTruc`/`DeclineTruc`,
etc. Els envits guanyen la seva pròpia escala (`EnvitLevel`), les seves pròpies accions
(`RaiseEnvit`/`AcceptEnvit`/`DeclineEnvit`) i camps nous a `GameState`: `dealt`, `envit_level`,
`pending_envit`, `envit_opener`, `envit_declined_by`, `envit_winner`, `envit_points`,
`envit_showdown` i `truc_points`.

**Per què:** una ronda d'envits pot **niar-se dins** d'una ronda de truc pendent (l'excepció
d'envidar abans de respondre al primer *Truc* de la mà), així que en aquell moment hi ha
simultàniament un `pending_truc` sense resoldre i una decisió d'envit en curs: calen dos jocs de
camps independents, no un de compartit. Un cop es necessiten dues escales a la vegada, cap de les
dues es pot continuar dient «bet» sense ambigüitat, d'aquí el renom simètric.

`dealt` calia perquè `holdings` es buida en jugar cartes, però els envits es calculen sobre les
**tres cartes originals** i el recompte pot arribar després que ja se n'hagi jugat alguna.

Els envits es paguen al **tancament de la mà**, no a l'acte de rebutjar-los (a diferència del
truc, on no veure acaba la mà immediatament): així ho diu game-rules.md, i és l'única manera que
un truc encara en joc es pugui seguir jugant després que algú hagi dit que no a un envit.
D'aquí `envit_declined_by`, que marca qui ha rebutjat sense acabar res.

Al tancament, els envits es resolen **abans** que el truc perquè, si per si sols ja fan guanyar la
partida, el truc no ha d'arribar a pagar-se —altrament un truc en joc podria decidir la partida
en un moment en què, per l'ordre de prioritat que marca el document, ja l'havien decidit els
envits. D'aquí que `truc_points` existeixi com a camp separat de `truc_winner`: es continua sabent
qui ha guanyat el truc encara que quedi a 0 punts perquè els envits ja han tancat la partida.

Al recompte, el rival que guanya mostra la parella de valor **mínim** que li basta, no la seva
millor (`minimal_winning_pair()` a `engine/envit.py`): és el que fa un jugador real a la taula, i
revelar-ne menys de la que caldria seria trencar la censura sense necessitat.

**Renúncia:** el renom simètric va tocar la immensa majoria de fitxers del projecte (`engine`,
`referee`, `ai`, `cli` i els seus tests) en un sol pas mecànic, encara que no aportés cap
funcionalitat nova per si sol.

**Quan revisar-ho:** a la fita 7, quan arribi el 2 contra 2. Les senyes entre membres d'una
parella poden voler el seu propi cicle de fase, i caldrà decidir si hi encaixen com una variant
d'`ENVIT_BETTING` o com una cosa completament diferent.

---

## 012 — `envit_declined_by` i `last_truc_raiser` passen a `PlayerView`/`AgentView`

**Decisió:** afegir els dos camps a la projecció (`referee/projection.py`), a `PlayerView` i,
per estructura, a `AgentView`.

**Per què:** un forat detectat mesurant el joc per a
[ai/agent-approaches.md](../ai/agent-approaches.md) (§2). Comparant «seient 0 canta *envit*,
seient 1 puja, seient 0 no ho veu» amb «seient 0 canta *envit*, seient 1 ho veu», la projecció
d'abans era **idèntica** en tots dos casos un cop tancada la ronda: mateix `envit_level`, mateix
`pending_envit` (`None`), mateix `envit_opener`. Però a la primera seqüència els punts encara es
deuen al tancament de la mà i a la segona ja estan guanyats, i aquesta diferència és pública —a
la taula de veritat tothom ha sentit el «no la veig»— així que amagar-la no és censura, és un
error de projecció. `envit_declined_by` ja existia a `GameState` des de la decisió 011; només li
faltava travessar `projection.py`.

`last_truc_raiser` hi va a la vegada perquè, tot i ser derivable indirectament de
`legal_actions` (si `RaiseTruc` no hi surt i l'escala no s'ha exhaurit, l'últim que ha pujat ets
tu), fer-ho explícit estalvia que cada client —humà o agent— ho torni a deduir.

**Renúncia:** afegir camps obligatoris a `PlayerView` és un canvi trencador per a qualsevol client
que el desserialitzi amb un model igual d'estricte (`extra="forbid"`) i encara no els conegui,
com ja passava en afegir un membre a `Phase` (decisió 010). Aquí l'únic client és el `cli`
d'aquest mateix repositori, actualitzat en el mateix canvi; si mai n'hi ha un altre fora del
repositori (frontend, fita 5), caldrà donar-los valor per defecte o versionar el protocol.

**Quan revisar-ho:** no cal. Documentat aquí perquè és l'entrada del full de ruta (§Fita 4) que
tapa aquest forat abans de començar cap agent d'IA de veritat.

---

## 013 — La projecció de seient baixa a `engine`

**Decisió:** moure la censura de `referee/projection.py` a `engine/src/truc_engine/view.py`:
un model `SeatView` (frozen, els mateixos camps que `PlayerView` menys `type` i `game_id`) i
una funció pura `project_seat(state, seat) -> SeatView`. `referee/projection.py` queda com una
capa fina: `PlayerView(game_id=game_id, **project_seat(state, seat).model_dump())`, i continua
sent **l'únic lloc** on es construeix un `PlayerView` (invariant 4 intacte).

**Per què:** què és públic i què és ocult **és una regla del joc**, no una decisió de
transport. Fins ara vivia a `referee` perquè només calia per servir el WebSocket, però `sim`
(fita 4) necessita donar vistes censurades als agents sense arrossegar FastAPI/uvicorn ni
inventar-se una segona implementació de la censura que pogués divergir de la de veritat.
Amb `project_seat()` a `engine`, `sim` la crida directament i `ai` es prova amb `SeatView` en
lloc d'una vista falsa mínima.

**Renúncia:** `engine` guanya un mòdul que coneix `Action`/`legal_actions()` a més dels tipus
de domini; segueix sent Python pur amb Pydantic, cap dependència nova. El redactat de
l'invariant 4 de `CLAUDE.md` s'ha hagut de matisar: «el referee projecta» ara vol dir «crida
`engine.project_seat()`», no que la censura visqui allà.

**Quan revisar-ho:** no cal. És la base sobre la qual `sim` i els enfocaments d'IA de la fita 4
i posteriors donen vistes als agents.

---

## 014 — El `referee` pot seure un agent sense passar per cap client

**Decisió:** `JoinGame` guanya un camp opcional `opponent: str | None`. Quan hi és i el seient
que queda és lliure, el servidor construeix l'agent d'aquell nom (`truc_ai.build_agent`) i el
condueix ell mateix des de `referee/bot_seat.py`, cridant `GameSession.view()`/`submit()`
—el mateix camí que ja fa servir qualsevol connexió humana— cada vegada que li toca jugar.

**Per què:** fins ara qui seia un agent era el `cli` (decisió 008), que calia córrer com a
segon procés encara que ningú el mirés. Amb un sol humà connectat ja n'hi ha prou per jugar
contra la màquina, que és el que demana la fita 4. L'agent no guanya cap accés privilegiat:
`drive_bots()` només veu la `PlayerView` que `project()` li dona, exactament com un humà
(invariant 3).

**Alternatives descartades:** un transport de loopback que fes passar el bot pels mateixos
missatges del protocol sense socket real (més fidel a «l'IA és un client», però una capa
d'indirecció més per a poc guany, ja que `drive_bots()` ja crida els mateixos mètodes de
`GameSession` que un client de debò acaba desencadenant), i un procés client separat que es
connectés de veritat (converteix el bot en «un client més» de manera literal, però obliga a
aixecar un segon procés per jugar-hi sol, que és precisament el que aquesta decisió evita).

**Renúncia:** `referee` guanya una aresta nova al DAG, `referee` → `ai`, que no hi era prevista
a `CLAUDE.md` (només `cli` hi apuntava). Un nom d'agent que no és al catàleg es rebutja amb
`ActionRejected` i tanca la connexió humana també, no només la del bot que no s'ha pogut crear.

**Quan revisar-ho:** si mai cal seure més d'un bot a la mateixa taula sense cap humà (per
exemple, perquè `sim` vulgui fer-ho jugar per xarxa en lloc de cridar `engine` en procés), o si
el `gateway` (decisió 003) assumeix l'emparellament i aquesta decisió s'hi hagi de traslladar.

---

## 015 — Les taules precalculades d'IA són artefactes versionats de `ai`

**Decisió:** els generadors de les taules exactes (equitat d'envits, doble mort del joc de
cartes) viuen a `ai/src/truc_ai/tables/`, no a `sim` com apuntava la primera lectura d'
[ai/agent-approaches.md](../ai/agent-approaches.md) §7. Els fitxers de sortida es versionen a
`ai/src/truc_ai/data/` (`envit_equity.json`, ~3 KB; `double_dummy.json`, ~190 KB) i
`python -m truc_ai.tables.build [envit|double-dummy|all]` els regenera.

**Per què:** és `ai` qui carrega i fa servir aquestes taules (agents i, més endavant, el
calculador de millor resposta); posar-hi el generador a `sim` obligaria `ai` a dependre de qui
depèn d'ell (`sim` importa `ai`, no a l'inrevés) només per a un script de build. Les dues
taules juntes ocupen ~200 KB: cap de les dues demana git-lfs ni un pas de build fora del
repositori.

**Com es generen, en resum:**

- **Equitat d'envits** (`envit_equity.py`): exhaustiu sobre les C(36,3) = 7.140 mans possibles,
  sense Monte Carlo. Evita comparar cada mà contra les C(33,3) = 5.456 mans rivals una per una
  (32 milions de parells) calculant la distribució de valors del rival **per complement** —el
  total menys les mans que comparteixen alguna carta amb la pròpia—, gràcies a un índex
  carta → mans. Segons, no hores. Validat contra els valors publicats a
  ai/agent-approaches.md §1.3 (coincideixen a la tercera xifra decimal) i, per separat, contra
  el 45,4% de victòria de la mà que reporta §1.2e.
- **Doble mort** (`double_dummy.py`): un minimax memoritzat sobre triples de força (les
  posicions a la jerarquia de les tres cartes d'una mà, no les cartes concretes: el resultat
  només depèn de la força). Els 588 triples possibles (`CANONICAL_TRIPLES`) surten d'enumerar
  les C(36,3) mans reals i quedar-se amb els multiconjunts de força que hi apareixen, no d'un
  raonament manual sobre quantes cartes hi ha a cada posició. Validat amb una prova de
  conformitat que compara cada resultat contra un minimax de debò sobre
  `engine.apply_action()`/`legal_actions()` (només `PlayCard`, sense apostes) amb cartes reals,
  i contra el mateix 45,4%.

**Renúncia:** `ai` guanya un subpaquet `tables/` que és, en essència, un parell de scripts
offline amb sortida de dades, no lògica d'agent; cal no confondre'l amb la resta del paquet en
llegir-lo.

**Quan revisar-ho:** si les taules creixen prou (per exemple, en generalitzar-se al 2 contra 2)
com perquè calgui un pas de build a la CI en lloc de fitxers versionats a mà.

---

## 016 — `sim.calibrate` fa pujada de turó des d'un prior interpretable, no *fictitious play*

**Decisió:** l'agent `policy` (opció D d'ai/agent-approaches.md §3-D) es calibra amb
`sim.calibrate.calibrate()`: una cerca local (*hill-climbing* amb pertorbacions gaussianes)
sobre els pesos de `truc_ai.PolicyParams`, partint d'`heuristic_prior()` —un punt fet a mà amb
els signes que el sentit comú dona a cada característica, no coeficients calibrats— i mesurant
cada candidat contra `dummy` amb `sim.match.play_duplicate`.

**Per què no *fictitious play*:** ai/agent-approaches.md §3-D proposava calibrar per iteració de
millor resposta contra la mitjana històrica d'oponents, per evitar els cicles típics de jugar
sempre contra l'últim. Implementar-ho de debò —mantenir la mitjana, iterar-hi a sobre— és una
peça d'enginyeria més gran que el que aquesta fita necessitava per tenir un primer oponent
jugable. La pujada de turó contra `dummy` sol és molt més senzilla i ja demostra que les
característiques d'`ai/features.py` porten senyal real.

**Per què partir d'`heuristic_prior()` i no de zero:** es va provar primer partint de tots els
pesos a zero (`default_params()`) i, amb un pressupost de desenes d'iteracions, la cerca no
convergia a res millor que l'atzar. Jugant `heuristic_prior()` tal qual —sense cap calibratge—
ja guanya ~62% contra `dummy`, cosa que confirma que el senyal hi és; el que falla és que la
pujada de turó pura és massa lenta per trobar-lo per si sola en un temps raonable. Partir del
prior interpretable i calibrar-ne els coeficients exactes és, de fet, exactament la proposta
original de l'opció D («característiques de probabilitat + llindars, però els llindars no els
poses tu»), no una desviació.

**L'error metodològic que calia evitar:** la primera versió de `calibrate()` reutilitzava el
mateix lot d'avaluació a totes les iteracions. Resultat: 0,625 de victòries sobre aquell lot
fix, però només 0,54 contra un lot independent —la cerca n'havia memoritzat les
particularitats, no après una estratègia que generalitzés. La versió final fa servir un lot
d'avaluació **nou a cada iteració** (el mateix per a `best` i `candidate` dins d'una iteració,
perquè la comparació sigui justa), que sí que generalitza: ~62-65% contra `dummy` tant en el
lot final de la cerca com en validacions independents de milers de partides.

**Per què calibrar contra `engine` i no contra `ai.fasthand`:** a l'escala d'aquest calibratge
(desenes d'iteracions, desenes de repartiments duplicats cadascuna) `engine` ja és prou ràpid.
`fasthand` només gestiona una mà, no una partida sencera; integrar-lo aquí voldria dir
reconstruir el bucle de repartiment de mans que `sim.match.play_game` ja fa, per a un guany de
velocitat que aquesta escala no necessita.

**Renúncia:** l'agent resultant guanya ~62-65% contra `dummy`, molt per sota del >80% que
apuntava el pla original de la fita 4. És una millora real i validada fora de mostra, no soroll,
però el sostre d'aquest enfocament (cerca local senzilla, sense *fictitious play* ni model
d'oponent) és baix comparat amb qualsevol de les opcions B, C, E o F d'ai/agent-approaches.md.

**Quan revisar-ho:** a la fita 6, si cal pujar el sostre de força. El *fictitious play* complet,
una piscina d'oponents congelats més àmplia que només `dummy`, o canviar d'algorisme de cerca
(CMA-ES, per exemple) són les palanques òbvies. `heuristic_prior()`, `ai/features.py` i
`sim.match`/`sim.arena` ja hi són com a infraestructura reutilitzable.

---

## 017 — `sim.fictitious_play` substitueix la deferència de la decisió 016

**Decisió:** implementar el *fictitious play* de debò que la decisió 016 deferia a la fita 6,
a petició directa i amb un pressupost de còmput d'hores (fins a 24) en lloc dels minuts de
`sim.calibrate`. Viu a `sim/src/truc_sim/fictitious_play.py`, un mòdul nou; `sim/calibrate.py`
es queda tal com és, com a alternativa més senzilla i ja provada.

**Disseny, en resum:**

- **Piscina append-only com a única estructura.** La generació 0 és `heuristic_prior()` i les
  entrades ja fetes no es reescriuen mai: fan alhora de piscina d'entrenament (a qui s'enfronta
  cada candidat) i de referències congelades (`sim.arena.FROZEN_OPPONENTS`, generalitzat a tot
  l'historial). No calen dues estructures diferents.
- **Mostreig en lloc de mitjana de paràmetres.** Cada partida d'entrenament s'enfronta a
  `dummy` (amb probabilitat `--dummy-fraction`, per no oblidar mai a guanyar l'atzar pur) o a un
  membre uniforme a l'atzar de tot l'historial —l'aproximació estàndard de *fictitious play* per
  mostreig, que s'acosta en expectació a jugar contra l'estratègia mitjana sense haver de
  promitjar pesos (que no tindria cap sentit per a una política softmax).
- **(1+1)-ES isotròpica amb pas adaptatiu, no la mutació dispersa de `calibrate.py`.** Amb un
  pressupost d'hores, mutar totes les coordenades amb soroll gaussià petit i ajustar el pas per
  la regla clàssica del 1/5 de Rechenberg (puja si més d'1 de cada 5 candidats milloren, baixa
  si en milloren menys) convergeix millor que pertorbar 3 coordenades a l'atzar amb un pas fix.
- **Elo incremental + tres percentatges directes.** Cada generació nova s'enfronta a `dummy`
  (àncora fixa, Elo 0), a la generació 0 i a l'anterior, i actualitza el seu Elo amb la fórmula
  logística estàndard contra `dummy` més un parell de membres addicionals mostrejats amb Elo ja
  conegut. Es desa a `<pool-dir>/leaderboard.csv`, una fila per generació.
- **Persistent i represable de debò.** `<pool-dir>/pool/generation_NNNN.json`,
  `leaderboard.csv` i `manifest.json`, tots amb escriptura atòmica (fitxer temporal + `rename`).
  Interrompre l'entrenament (Ctrl-C, la màquina que es tanca) no deixa mai un fitxer a mig
  escriure; tornar a cridar `run` amb el mateix `--pool-dir` hi reprèn sol.
- **`ProcessPoolExecutor` compartit per a tota la cerca, no un de nou a cada avaluació.** El
  primer intent en creava un dins de cada crida a la funció que juga un lot de partides:
  funcionava, però el cost fix d'engegar processos, repetit milers de vegades, es menjava tot
  el guany de la paral·lelització (~35× més lent que la versió final amb el mateix pressupost
  de partides i el mateix nombre de treballadors). La versió final crea un únic executor a
  l'inici de `run()` i el reutilitza fins al final.
- **`engine`, no `ai.fasthand`.** Es manté el raonament de la decisió 016: `fasthand` només
  gestiona una mà, no una partida sencera amb marcador, i adaptar-hi les característiques seria
  una peça pròpia amb el seu propi risc de correctesa per a un guany que uns quants nuclis en
  paral·lel ja donen de franc.

**Renúncia:** no és el *fictitious play* més rigorós de la literatura (per exemple, no manté una
mitjana explícita de l'estratègia oponent ni fa iteració de millor resposta exacta dins de la
família), sinó una aproximació pràctica pensada per a una política lineal amb softmax i un
pressupost de còmput concret. L'Elo de cada generació es fixa en calcular-se i no es
retroactualitza quan generacions posteriors hi juguen: és una simplificació habitual en aquest
tipus de seguiment, no un Elo de torneig exacte.

**Quan revisar-ho:** quan es decideixi la fita 6. Si cal més rigor (mitjana d'estratègia
explícita, millor resposta exacta), aquesta infraestructura (piscina, Elo, persistència,
paral·lelització) hi és reutilitzable igualment.
