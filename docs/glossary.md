# Glossari — català del joc ↔ identificadors del codi

Taula d'equivalències canònica. **Cap terme del domini es pot introduir al codi sense passar per aquí.**

La documentació fa servir el terme català; el codi fa servir l'identificador anglès.

| Català | Identificador | Notes |
|---|---|---|
| partida | `Game` | Fins a la puntuació objectiu |
| mà | `Hand` | Repartiment de 3 cartes i les seves basses |
| basa | `Trick` | Cada una de les 3 rondes dins d'una mà |
| carta | `Card` | |
| pal | `Suit` | oros, copes, espases, bastos |
| número de la carta | `Rank` | as, tres, quatre, cinc, sis, set, deu, onze, dotze |
| baralla | `Deck` | 36 cartes: sense dosos, vuits ni nous |
| repartidor | `dealer` | |
| jugador | `Player` | |
| parella | `Team` | Només en 2 contra 2 |
| cartes que té un jugador | `holding` | **No** `hand`: `Hand` ja és el repartiment sencer |
| seient | `seat` | Posició a la taula; identifica un jugador dins d'una partida |
| jerarquia de cartes | `HIERARCHY` | Constant d'`engine`, ordenada de més forta a més fluixa |
| força d'una carta | `strength` | Posició a la jerarquia. Menys és més fort |
| empat de bassa | `tie` | Dues cartes de la mateixa posició a la jerarquia |
| guanyador de la bassa | `trick_winner` | `None` si la bassa acaba en empat |
| qui comença la bassa | `leader` | Un empat no fa canviar mai qui comença |
| estat de la partida | `GameState` | Estat complet i autoritatiu. Immutable |
| fase de la mà | `phase` | En quin punt del cicle és la partida |
| acció | `Action` | Unió discriminada per `kind`: `play_card`, `raise_truc`, `accept_truc`, `decline_truc`, `raise_envit`, `accept_envit`, `decline_envit` |
| jugar una carta | `PlayCard` | |
| accions legals | `legal_actions` | Les úniques accions que `engine` accepta en un estat |
| puntuació objectiu | `target_score` | Per defecte 24, configurable |
| truc | `truc` | Es manté el terme català: no té equivalent anglès |
| envit | `envit` | Es manté el terme català. També és el nom d'un graó concret de l'escala d'envits |
| cantar | `call` | |
| veure l'aposta | `accept_truc` / `accept_envit` | Accions separades per escala: cap de les dues és «l'aposta» a seques |
| no veure l'aposta | `decline_truc` / `decline_envit` | |
| pujar l'aposta | `raise_truc` / `raise_envit` | `raise` és paraula reservada |
| punts | `points` | |
| aposta | `bet` | Terme genèric quan cal parlar-ne sense distingir escala |
| escala del truc | `TrucLevel` | Ordenada de menys a més: sense aposta, truc, retruc, val nou, val tot |
| retruc | `retruc` | Es manté el terme català |
| val nou | `val_nou` | |
| joc fora / val tot | `val_tot` | Val tants punts com la `target_score` |
| valor del truc | `truc_value` | Punts que val la mà ara mateix pel truc |
| qui obre la ronda de truc | `truc_opener` | Qui l'ha obert; és qui juga carta quan s'accepta |
| qui ha pujat l'últim al truc | `last_truc_raiser` | Bloqueig d'alternança: no pot tornar a pujar fins que l'altre ho faci |
| aposta de truc pendent de resposta | `pending_truc` | Nivell proposat, encara sense veure ni rebutjar |
| guanyador del truc de la mà | `truc_winner` | Qui compleix les cinc condicions de «El truc» |
| vista censurada | `PlayerView` | El que rep un client |
| agent d'IA | `Agent` | Interfície base d'un jugador automàtic |
| vista de l'agent | `AgentView` | `Protocol` estructural que `PlayerView` compleix sense que `ai` l'importi |
| triar una acció | `choose_action` | Mètode d'`Agent` |
| agent aleatori | `RandomAgent` | Tria uniformement d'entre `legal_actions`. Clau de catàleg `dummy` |
| catàleg d'agents | `AGENT_CATALOG` | Nom → constructor d'`Agent` |
| jugador humà | `human` | Valor per defecte d'un seient al `cli` |
| escala dels envits | `EnvitLevel` | Ordenada de menys a més: sense aposta, envit un punt (fictici), envit, jo envit, dos mes, envit la falta |
| envit un punt | `un_punt` | Graó fictici: no es pot cantar, només s'hi arriba en rebutjar la primera aposta d'envits |
| jo envit | `jo_envit` | |
| dos mes | `dos_mes` | |
| la falta | `la_falta` | Graó més alt de l'escala d'envits. El seu valor és `target_score` menys la puntuació de qui va guanyant |
| valor dels envits | `envit_value` | Punts que val ara mateix l'aposta d'envits en joc |
| qui obre la ronda d'envits | `envit_opener` | Persisteix tota la mà: també marca que la ronda ja s'ha jugat i és definitiva |
| envit pendent de resposta | `pending_envit` | Nivell proposat, encara sense veure ni rebutjar |
| qui no ha vist l'envit | `envit_declined_by` | A diferència del truc, no acaba la mà: els punts es paguen al tancament |
| lligar (dues cartes) | `matches` | Mateix pal, o que una de les dues sigui l'onze de bastos o el deu d'oros |
| parella d'envit | `EnvitPair` | Les cartes que fan un valor d'envit, i el valor que fan. Una sola carta si no lliguen |
| cartes que fan el valor d'una parella | `contributing_cards` | Dues si lliguen, una —la de valor més alt— si no |
| millor parella d'un jugador | `best_envit` | La de valor màxim entre les tres possibles d'una mà |
| parella mínima que guanya | `minimal_winning_pair` | La de valor més baix que encara supera (o iguala, si és la mà) el valor mostrat per l'obridor |
| cartes repartides a l'inici de la mà | `dealt` | Les 3 cartes originals de cada seient, calen per calcular envits encara que ja s'hagin jugat |
| resultat del recompte d'envits | `EnvitShowdown` | Qui ha mostrat què, i qui guanya |
| punts de truc realment pagats | `truc_points` | `0` si la mà ja s'ha acabat pels envits |
| vista censurada d'un seient | `SeatView` | Viu a `engine` (decisió 013): els mateixos camps que `PlayerView` menys `type` i `game_id` |
| censurar l'estat per a un seient | `project_seat` | Funció pura d'`engine` que calcula `SeatView`. `referee.project()` només hi afegeix el transport |
| bot demanat al referee | `opponent` | Camp de `JoinGame`: nom del catàleg d'un agent que el `referee` seu i condueix ell mateix (decisió 014) |
| conduir els bots d'una taula | `drive_bots` | A `referee/bot_seat.py`: fa jugar els bots mentre sigui el seu torn |
| taula precalculada | `table` | Artefacte de dades generat offline i versionat a `ai/src/truc_ai/data/` (decisió 015) |
| equitat d'envits | `envit_equity` | Probabilitat exacta de guanyar l'envit segons el valor propi i si s'és la mà |
| probabilitat de guanyar l'envit | `envit_win_probability` | `ai/tables/envit_equity.py`. 22 valors × 2 (ser mà o no) |
| doble mort | `double_dummy` | Subjoc de només cartes amb informació perfecta (les dues mans visibles), sense apostes |
| triple de força | `Triple` (`ai.tables.double_dummy`) | Les posicions a la jerarquia (1-15) de les tres cartes d'una mà, en ordre ascendent. Canonitza la mà pel doble mort |
| triples de força possibles | `CANONICAL_TRIPLES` | Els 588 multiconjunts de força que apareixen en alguna mà real de 3 cartes |
| guanyador del doble mort | `double_dummy_winner` | `ai/tables/double_dummy.py`. Jugant totes dues bandes de manera òptima |
| recorregut ràpid d'una mà | `fasthand` | `ai/fasthand.py`. Traducció d'`engine.rules` a Python pla, sense Pydantic, per a la cerca |
| estat ràpid d'una mà | `HandState` (`ai.fasthand`) | Àmbit d'una sola mà, no una partida sencera. `apply_action()` en retorna sempre un de nou |
| característiques d'una vista | `extract_features` | `ai/features.py`. ~14 valors barats d'`AgentView` per a la política paramètrica |
| política paramètrica | `PolicyParams` | `ai/policy.py`. Un logit lineal per categoria d'acció, amb softmax sobre `legal_actions` |
| categoria d'acció | `category_of` | `ai/policy.py`. A quina fila de `PolicyParams` pertany una acció (jugar la carta k-èsima, pujar a un graó...) |
| prior interpretable | `heuristic_prior` | `ai/policy.py`. Punt de partida triat a mà per calibrar, no coeficients apresos |
| agent de política paramètrica | `PolicyAgent` | `ai/policy_agent.py`. Catàleg `policy`/`policy-facil` (decisió 016) |
| calibrar la política | `calibrate` | `sim/calibrate.py`. Pujada de turó contra un oponent, no *fictitious play* complet (decisió 016) |
| piscina d'oponents | `pool` | `sim/fictitious_play.py`. Llista *append-only* de `PolicyParams`; la generació 0 és `heuristic_prior()` |
| generació | `generation` | `sim/fictitious_play.py`. Índex d'una entrada de la piscina; també el nom del fitxer que la desa |
| campió (d'una generació) | `champion` | `sim/fictitious_play.py`. El resultat de la cerca interna d'una generació |
| entrenar la política per fictitious play | `run` (`sim.fictitious_play`) | Represable: tornar a cridar-lo sobre el mateix `--pool-dir` hi continua |
| taula de classificació | `leaderboard` | `sim/fictitious_play.py`. `leaderboard.csv`: Elo i percentatges de victòria per generació |
| publicar una entrada de la piscina | `promote` | `sim/fictitious_play.py`. Tria per Elo (o per generació explícita) i la desa a `policy_d.json` |
