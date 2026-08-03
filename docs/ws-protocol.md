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
| `JoinGame` | `join_game` | `game_id`, `player_name` (opcional), `target_score` (opcional, ≥ 1) | **Ha de ser el primer missatge.** Qualsevol altra cosa es rebutja i es tanca la connexió |
| `PlayerAction` | `player_action` | `action` | Ha de ser una de les de `PlayerView.legal_actions` |

`action` és una unió discriminada per `kind`: `play_card`, `raise_bet`, `accept` i `decline`.

```json
{"type": "player_action", "action": {"kind": "play_card", "card": {"rank": 11, "suit": "bastos"}}}
{"type": "player_action", "action": {"kind": "raise_bet", "level": "truc"}}
{"type": "player_action", "action": {"kind": "accept"}}
{"type": "player_action", "action": {"kind": "decline"}}
```

`raise_bet` porta el graó exacte al qual es puja (`truc`, `retruc`, `val_nou` o `val_tot`), sempre
el següent al que ja hi ha en joc: les pujades han de ser graduals. Es porta explícit i no
implícit perquè el missatge s'entengui sense recalcular regles, i perquè el servidor rebutgi una
acció construïda sobre una vista antiga.

`target_score` només es té en compte quan `game_id` encara no existeix: el fixa qui crea
la partida. Si la partida ja hi és (per exemple, el segon jugador que hi seu), el valor
s'ignora. Un `target_score` inferior a 1 no valida i la connexió es tanca sense cap resposta,
igual que qualsevol altre `JoinGame` mal format.

## Direcció servidor → client

| Missatge | `type` | Contingut | Notes |
|---|---|---|---|
| `Welcome` | `welcome` | `game_id`, `seat`, `player_name` | Resposta al `JoinGame`. Diu quin seient t'ha tocat |
| `PlayerView` | `player_view` | estat censurat del joc | Mai conté cartes ocultes |
| `GameEvent` | `game_event` | `kind`, `seat`, `card`, `winner`, `bet`, `points`, `message` | Per animacions i historial |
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
| `phase` | `playing` \| `betting` \| `hand_over` \| `game_over` | |
| `bet_level` | `BetLevel` | El graó **acceptat** de l'escala. Públic: s'ha cantat en veu alta |
| `pending_bet` | `BetLevel \| None` | El graó proposat i encara sense resposta. `None` fora de `betting` |
| `bet_value` | `int` | Els punts que val ara mateix el truc de la mà, segons `bet_level` |
| `pending_bet_value` | `int \| None` | Els punts que passaria a valer si s'accepta `pending_bet` |
| `your_turn` | `bool` | |
| `legal_actions` | `tuple[Action, ...]` | Buida si no és el teu torn |
| `hand_winner`, `game_winner` | `Seat \| None` | |

`BetLevel` és `none`, `truc`, `retruc`, `val_nou` o `val_tot`, en aquest ordre.

### `GameEvent.kind`

`card_played`, `trick_resolved`, `hand_resolved`, `hand_dealt`, `game_resolved`, `bet_raised`,
`bet_accepted`, `bet_declined`.

`bet_raised` i `bet_accepted` porten el graó a `bet`; `hand_resolved` i `bet_declined` porten els
punts a `points`. El camp `message` ja ve redactat en català i es pot mostrar tal qual.

## Cicle d'una partida

1. Els dos clients es connecten i envien `JoinGame`. Cadascú rep el seu `Welcome`.
2. **Fins que la taula no és plena no s'envia cap `PlayerView`**: abans no hi ha res a jugar, i així les dues connexions van acompassades. Una acció enviada abans d'hora es rebutja.
3. Quan seu el segon jugador, tots dos reben la seva vista.
4. A cada acció acceptada: primer els `GameEvent` que ha provocat, i després una `PlayerView` nova per a cada seient.
5. Quan un jugador puja l'aposta la partida passa a `Phase.BETTING` i el torn passa a l'altre, que ha de veure-la, no veure-la o pujar-la més. Si l'accepta, la partida torna a `Phase.PLAYING` i el torn torna a qui havia obert la ronda, que ha de jugar carta. Si no l'accepta, la mà s'acaba a l'acte amb els punts que valia el truc abans d'aquesta pujada.
6. Quan s'acaba una mà —jugant les basses o per una aposta no acceptada—, el servidor reparteix la següent tot sol i ho anuncia amb un `hand_dealt`. La partida no es queda mai aturada en una fase sense accions legals.
7. En arribar a la puntuació objectiu s'emet `game_resolved` i ja no s'accepten més accions.

## Invariant

`PlayerView` es genera sempre a `referee/projection.py`. Cap altre lloc del codi pot construir el que s'envia a un client.

Les proves de `referee/tests/test_server.py` ho comproven llegint **el JSON que passa pel cable**, no l'estat intern: cap carta que sigui a la mà de l'oponent no hi pot aparèixer mai.
