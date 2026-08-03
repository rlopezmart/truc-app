# Protocol WebSocket

Missatges entre `referee` i els clients (humans i agents d'IA). **Els dos tipus de client fan servir exactament aquest mateix protocol.**

Els models es defineixen amb Pydantic i són la font de veritat; els tipus de TypeScript del frontend es generen a partir d'aquests.

## Direcció client → servidor

| Missatge | Contingut | Notes |
|---|---|---|
| `JoinGame` | id de partida, id de jugador | |
| `PlayerAction` | acció triada | Ha de ser una de les retornades per `legal_actions` |

## Direcció servidor → client

| Missatge | Contingut | Notes |
|---|---|---|
| `PlayerView` | estat censurat del joc | Mai conté cartes ocultes |
| `GameEvent` | esdeveniment ocorregut | Per animacions i historial |
| `ActionRejected` | motiu del rebuig | |

> TODO: definir l'esquema concret de cada missatge un cop fixats els tipus d'`engine`.

## Invariant

`PlayerView` es genera sempre a `referee/projection.py`. Cap altre lloc del codi pot construir el que s'envia a un client.
