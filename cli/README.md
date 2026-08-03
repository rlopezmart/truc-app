# `cli` — client de terminal

Client per jugar una partida d'1 contra 1 **a la mateixa pantalla** (*hotseat*), sense navegador ni cap decisió d'stack de frontend.

Parla exactament el mateix protocol de WebSocket que qualsevol altre client: vegeu [docs/ws-protocol.md](../docs/ws-protocol.md).

## Com s'executa

Calen dues terminals:

```bash
uv run uvicorn truc_referee.server:app --reload    # el servidor
uv run python -m truc_cli                          # el client
```

Opcions: `--url`, `--game-id` i `--names NOM1 NOM2`.

## Per què obre dues connexions

Una per seient. Podria semblar més senzill obrir-ne una de sola i portar els dos jugadors des d'aquí, però aleshores el client tindria a la mà les cartes de tots dos i li tocaria decidir quines amaga.

Amb dues connexions, **cada seient rep del servidor la seva vista ja censurada** i el client no amaga mai res: només tria quina de les dues pinta. La censura continua sent responsabilitat exclusiva de `referee/projection.py` (invariant 4 de [CLAUDE.md](../CLAUDE.md)).

Entre torn i torn hi ha una pantalla de relleu que neteja el terminal i espera un Enter, perquè el jugador que entra no vegi la mà de qui surt.

## Què hi ha i què no

- `render.py` — funcions **pures** de `PlayerView` cap a text. Sense connexions, sense teclat i sense estat: es proven senceres sense aixecar el servidor.
- `main.py` — les connexions, el bucle de la partida i el relleu de pantalla.

El client **no aplica cap regla**. Les opcions que ofereix surten sempre de `PlayerView.legal_actions`, que ve del servidor; aquí no es calcula mai si una jugada val.

De `truc-engine` només se n'agafen els tipus del domini (`Card`, `Suit`, `Phase`) per pintar-los. No s'hi criden ni `legal_actions()` ni `apply_action()`.

## Abast

Fita 1: 1 contra 1, només humans, sense apostes. Qui guanya la mà suma 1 punt.

Quan hi hagi el sistema d'apostes, `choose_card()` haurà de separar les accions per `kind` i oferir el truc a part de les cartes.

## Estat

Funciona. S'hi pot jugar una partida sencera fins a la puntuació objectiu.
