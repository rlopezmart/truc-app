# Protocol WebSocket

Missatges entre `referee` i els clients (humans i agents d'IA). **Els dos tipus de client fan servir exactament aquest mateix protocol.**

Els models es defineixen amb Pydantic a `referee/src/truc_referee/messages.py` i **són la font de veritat**; els tipus de TypeScript del frontend es generen a partir d'aquests. Tots els missatges són immutables i rebutgen els camps que no coneixen (`extra="forbid"`).

Cada missatge porta un camp `type` que el discrimina. Es transmeten com a JSON, un missatge per trama de text.

## Connexió

```
ws://<servidor>/ws/{game_id}
```

La partida es crea sola quan el primer jugador s'hi connecta. Els seients es reparteixen per ordre d'arribada: `0` i, després, `1`. No hi ha ni identitat ni lobby (decisió 003).

## Direcció client → servidor

| Missatge | `type` | Contingut | Notes |
|---|---|---|---|
| `JoinGame` | `join_game` | `game_id`, `player_name` (opcional), `target_score` (opcional, ≥ 1), `opponent` (opcional) | **Ha de ser el primer missatge.** Qualsevol altra cosa es rebutja i es tanca la connexió |
| `PlayerAction` | `player_action` | `action` | Ha de ser una de les de `PlayerView.legal_actions` |

`action` és una unió discriminada per `kind`: `play_card`, `raise_truc`, `accept_truc`, `decline_truc`, `raise_envit`, `accept_envit`, `decline_envit`.

```json
{"type": "player_action", "action": {"kind": "play_card", "card": {"rank": 11, "suit": "bastos"}}}
{"type": "player_action", "action": {"kind": "raise_truc", "level": "truc"}}
{"type": "player_action", "action": {"kind": "accept_truc"}}
{"type": "player_action", "action": {"kind": "decline_truc"}}
{"type": "player_action", "action": {"kind": "raise_envit", "level": "envit"}}
{"type": "player_action", "action": {"kind": "accept_envit"}}
{"type": "player_action", "action": {"kind": "decline_envit"}}
```

`raise_truc` porta el graó exacte al qual es puja (`truc`, `retruc`, `val_nou` o `val_tot`), sempre
el següent al que ja hi ha en joc: les pujades del truc han de ser graduals. `raise_envit` porta el
graó exacte al qual es puja (`envit`, `jo_envit`, `dos_mes` o `la_falta`; `un_punt` no es pot
cantar), però aquí **no cal que sigui el següent**: les pujades d'envits no han de ser graduals, es
pot saltar directament a qualsevol graó superior. En tots dos casos es porta explícit i no implícit
perquè el missatge s'entengui sense recalcular regles, i perquè el servidor rebutgi una acció
construïda sobre una vista antiga.

`target_score` només es té en compte quan `game_id` encara no existeix: el fixa qui crea
la partida. Si la partida ja hi és (per exemple, el segon jugador que hi seu), el valor
s'ignora. Un `target_score` inferior a 1 no valida i la connexió es tanca sense cap resposta,
igual que qualsevol altre `JoinGame` mal format.

`opponent` demana que el `referee` seu un agent del catàleg (`truc_ai.AGENT_CATALOG`, p. ex.
`dummy`) al seient que quedi lliure i el condueixi ell mateix, sense que calgui una segona
connexió (decisió 014). Només es té en compte si encara hi ha un seient lliure quan arriba
aquest `JoinGame`; si ja hi seuen dos humans, s'ignora en silenci. Un nom que no és al catàleg
es rebutja amb `ActionRejected` i tanca la connexió. L'agent rep exactament la mateixa
`PlayerView` que rebria un humà en aquell seient —el mateix `project()`, sense cap drecera— i
juga triant d'entre `legal_actions` com qualsevol altre client (invariant 3 de `CLAUDE.md`).

## Direcció servidor → client

| Missatge | `type` | Contingut | Notes |
|---|---|---|---|
| `Welcome` | `welcome` | `game_id`, `seat`, `player_name` | Resposta al `JoinGame`. Diu quin seient t'ha tocat |
| `PlayerView` | `player_view` | estat censurat del joc | Mai conté cartes ocultes |
| `GameEvent` | `game_event` | `kind`, `seat`, `card`, `winner`, `truc`, `envit`, `showdown`, `points`, `message` | Per animacions i historial |
| `ActionRejected` | `action_rejected` | `reason` | L'estat no s'ha mogut |

### `PlayerView`

| Camp | Tipus | Notes |
|---|---|---|
| `seat` | `Seat` | El seient de qui rep el missatge |
| `holding` | `tuple[Card, ...]` | **Només** les cartes de qui rep el missatge |
| `opponent_card_count` | `int` | Quantes cartes té l'altre. Mai quines |
| `current_trick` | `tuple[PlayedCard, ...]` | Públic: ja s'ha vist damunt la taula |
| `tricks` | `tuple[Trick, ...]` | Basses resoltes d'aquesta mà. Públic |
| `scores`, `target_score` | | Marcador |
| `hand_number`, `hand_leader`, `leader`, `to_act` | `Seat` / `int` | |
| `phase` | `playing` \| `truc_betting` \| `envit_betting` \| `hand_over` \| `game_over` | |
| `truc_level` | `TrucLevel` | El graó **acceptat** de l'escala del truc. Públic: s'ha cantat en veu alta |
| `pending_truc` | `TrucLevel \| None` | El graó proposat i encara sense resposta. `None` fora de `truc_betting` |
| `truc_value` | `int` | Els punts que val ara mateix el truc de la mà, segons `truc_level` |
| `pending_truc_value` | `int \| None` | Els punts que passaria a valer si s'accepta `pending_truc` |
| `envit_level` | `EnvitLevel` | El graó dels envits que es pagaria ara mateix. Públic un cop hi ha hagut una ronda |
| `pending_envit` | `EnvitLevel \| None` | El graó d'envit proposat i encara sense resposta. `None` fora de `envit_betting` |
| `envit_value` | `int` | Els punts que val ara mateix l'envit de la mà, segons `envit_level` |
| `pending_envit_value` | `int \| None` | Els punts que passaria a valer si s'accepta `pending_envit` |
| `envit_opener` | `Seat \| None` | Qui ha obert la ronda d'envits d'aquesta mà. `None` si encara no s'hi ha envidat |
| `envit_declined_by` | `Seat \| None` | Qui ha rebutjat la ronda d'envits d'aquesta mà. `None` si no se n'ha rebutjat cap (ni cantat, ni acceptada). Distingeix un envit acceptat d'un de rebutjat: tots dos deixen `pending_envit` a `null`, però només el segon encara deu els punts al tancament |
| `last_truc_raiser` | `Seat \| None` | Qui ha pujat el truc l'últim, a tota la mà. `None` si encara no s'ha cantat cap truc |
| `your_envit` | `EnvitPair` | La teva millor parella d'envit, calculada sobre les teves pròpies cartes repartides. Mai les de l'oponent |
| `your_turn` | `bool` | |
| `legal_actions` | `tuple[Action, ...]` | Buida si no és el teu torn |
| `truc_winner` | `Seat \| None` | Qui ha guanyat el truc de l'última mà resolta |
| `truc_points` | `int \| None` | Punts de truc realment atorgats. `0` si els envits ja havien decidit la mà |
| `envit_winner`, `envit_points` | `Seat \| None` / `int \| None` | Resultat dels envits de l'última mà resolta. `None` si no s'hi ha envidat |
| `envit_showdown` | `EnvitShowdown \| None` | Qui ha mostrat què al recompte. `None` si no s'hi ha envidat o si l'envit s'ha rebutjat |
| `game_winner` | `Seat \| None` | |

`TrucLevel` és `none`, `truc`, `retruc`, `val_nou` o `val_tot`, en aquest ordre. `EnvitLevel` és
`none`, `un_punt`, `envit`, `jo_envit`, `dos_mes` o `la_falta`; `un_punt` és fictici i no es pot
cantar, només s'hi arriba quan es rebutja la primera proposta d'envits.

`EnvitPair` és `{cards: Card[], value: int}`. `cards` en té dues quan la parella *lliga*; si no
lliga, només una —la de valor més alt, l'única que compta pel valor (game-rules.md, «Càlcul dels
envits»). `EnvitShowdown` és `{opener: Seat, opener_pair: Card[], opener_value: int,
responder_pair: Card[] | None, responder_value: int | None, winner: Seat}`: `responder_pair` i
`responder_value` només són `null` quan l'obridor guanya —el rival no ensenya res quan perd.

### `GameEvent.kind`

`card_played`, `trick_resolved`, `hand_resolved`, `hand_dealt`, `game_resolved`, `truc_raised`,
`truc_accepted`, `truc_declined`, `envit_raised`, `envit_accepted`, `envit_declined`,
`envit_resolved`.

`truc_raised`/`truc_accepted` porten el graó a `truc`; `envit_raised`/`envit_accepted` el porten a
`envit`. `envit_resolved` porta el `showdown` (pot ser `null` si l'envit s'ha rebutjat: llavors
ningú ensenya res) i els punts guanyats a `points`; `hand_resolved` i `game_resolved` també porten
punts/marcador. El camp `message` ja ve redactat en català i es pot mostrar tal qual.

## Cicle d'una partida

1. Els dos clients es connecten i envien `JoinGame`. Cadascú rep el seu `Welcome`.
2. **Fins que la taula no és plena no s'envia cap `PlayerView`**: abans no hi ha res a jugar, i així les dues connexions van acompassades. Una acció enviada abans d'hora es rebutja.
3. Quan seu el segon jugador, tots dos reben la seva vista.
4. A cada acció acceptada: primer els `GameEvent` que ha provocat, i després una `PlayerView` nova per a cada seient.
5. Quan un jugador puja el truc la partida passa a `Phase.TRUC_BETTING` i el torn passa a l'altre, que ha de veure'l, no veure'l, pujar-lo més o, si és la primera proposta de la mà, envidar abans de decidir. Si l'accepta, la partida torna a `Phase.PLAYING` i el torn torna a qui havia obert la ronda, que ha de jugar carta. Si no l'accepta, la mà s'acaba a l'acte amb els punts que valia el truc abans d'aquesta pujada (un cop resolts els envits que hi hagués en joc, si n'hi havia).
6. Un jugador pot envidar en el seu primer torn de la primera bassa, abans de jugar carta (o, com a excepció, abans de respondre al primer truc de la mà). La partida passa a `Phase.ENVIT_BETTING`; a diferència del truc, les pujades no han de ser graduals. Un cop resolta la ronda (acceptada o rebutjada), la partida torna a la fase d'on venia (`PLAYING` o `TRUC_BETTING` si hi havia un truc pendent) i el torn torna a qui havia obert la ronda. Rebutjar un envit **no acaba la mà**: els punts es paguen al tancament.
7. Quan s'acaba una mà —jugant les basses o per un truc no acceptat—, es resolen primer els envits (si n'hi havia en joc, amb un `envit_resolved`) i després el truc (`hand_resolved`): els envits tenen prioritat, i si ja fan guanyar la partida el truc no arriba a pagar-se. Acte seguit el servidor reparteix la mà següent tot sol i ho anuncia amb un `hand_dealt`. La partida no es queda mai aturada en una fase sense accions legals.
8. En arribar a la puntuació objectiu s'emet `game_resolved` i ja no s'accepten més accions.

## Invariant

`PlayerView` es genera sempre a `referee/projection.py`. Cap altre lloc del codi pot construir el que s'envia a un client.

Les proves de `referee/tests/test_server.py` i `referee/tests/test_projection.py` ho comproven llegint **el JSON que passa pel cable**, no l'estat intern: cap carta que sigui a la mà de l'oponent no hi pot aparèixer mai. Única excepció deliberada: les cartes que es mostren al recompte dels envits (`EnvitShowdown`) es fan públiques encara que no s'haguessin arribat a jugar.
