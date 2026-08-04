# `referee` — servidor autoritatiu de partida

Estat de la sessió, torns, temporitzadors i projecció de la vista per jugador.

Paquet Python: `truc_referee`.

## Contracte

- **No conté lògica de regles.** Si cal decidir si una jugada és legal, es pregunta a
  `engine`. El referee orquestra; no arbitra pel seu compte.
- **Projecta, no filtra** (invariant 4). El servidor no envia mai cartes ocultes al client.
  La censura és una frontera de seguretat, no una decisió de presentació. Des de la decisió
  013, la censura de debò —quina carta és pública, quina no— viu a `engine.project_seat()`;
  `projection.py` només hi afegeix `type` i `game_id`.
- `PlayerView` es construeix **només** a `projection.py`. Cap altre lloc del codi pot
  construir el que s'envia a un client.
- Els agents d'IA es connecten pel mateix protocol i reben exactament la mateixa vista
  censurada que un humà (invariant 3).

## Gateway

Identitat, sessions, lobby i emparellament viuen **dins d'aquest paquet** de moment.
És una decisió conscient: vegeu [docs/decisions.md](../docs/decisions.md) 003 i
[gateway/README.md](../gateway/README.md). S'extreurà quan la lògica de lobby faci
sorollós el fitxer de rutes.

## Protocol

Els missatges entre referee i clients estan a [docs/ws-protocol.md](../docs/ws-protocol.md).
Els models Pydantic d'aquest paquet són la font de veritat; els tipus de TypeScript del
frontend es generen a partir d'aquests.

## Executar

```bash
uv run uvicorn truc_referee.server:app --reload
```

## Seure un agent sense client (decisió 014)

`JoinGame.opponent` demana el nom d'un agent del catàleg d'`ai`
(`truc_ai.AGENT_CATALOG`). Si el seient que queda és lliure, el servidor l'hi
seu i el condueix ell mateix des de `bot_seat.py`: crida `session.view(seat)` i
`session.submit(seat, action)` exactament igual que faria una connexió
humana, així que el bot no té cap accés que un client no tingui (invariant 3).
Un sol humà connectat ja n'hi ha prou per jugar-hi una partida sencera.

## Estat

Funciona per a la fita 4. Hi ha els models del protocol, la projecció censurada, la sessió de
partida i el servidor de WebSocket, i s'hi pot jugar una partida sencera d'1 contra 1 amb el truc
i els envits, contra un altre humà o contra un agent seat directament pel `referee`. La projecció
ensenya l'aposta de truc en curs (`truc_level`, `pending_truc`, `truc_value`, `pending_truc_value`),
la d'envits (`envit_level`, `pending_envit`, `envit_value`, `pending_envit_value`, `envit_opener`)
i els envits propis del jugador (`your_envit`, calculat sobre les seves pròpies cartes
repartides). La sessió tradueix cada pujada, acceptació i rebuig al seu `GameEvent` propi, i emet
`envit_resolved` amb el recompte abans de `hand_resolved`: els envits es paguen primer.

Tot viu en memòria: no hi ha ni persistència, ni reconnexió, ni temporitzadors, ni lobby.
Vegeu [docs/ROADMAP.md](../docs/ROADMAP.md).
