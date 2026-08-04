# `cli` — client de terminal

Client per jugar una partida d'1 contra 1 **a la mateixa pantalla** (*hotseat*), sense navegador ni cap decisió d'stack de frontend.

Parla exactament el mateix protocol de WebSocket que qualsevol altre client: vegeu [docs/ws-protocol.md](../docs/ws-protocol.md).

## Com s'executa

Calen dues terminals:

```bash
uv run uvicorn truc_referee.server:app --reload    # el servidor
uv run python -m truc_cli                          # el client
```

Opcions: `--url`, `--game-id`, `--names NOM1 NOM2`, `--target-score` i, per seure una màquina,
`--player1`/`--player2` (`human` per defecte; el catàleg d'`ai` en dona la resta: `dummy` —a
l'atzar—, `policy` —política paramètrica calibrada, ai/agent-approaches.md §3-D— i
`policy-facil` —la mateixa, més tova). `--seed` fixa l'atzar dels agents, per repetir una
partida contra la màquina.

```bash
uv run python -m truc_cli --player2 dummy --target-score 4                    # contra l'atzar
uv run python -m truc_cli --player1 dummy --player2 dummy --seed 7            # màquina contra màquina
```

Sense cap humà a taula no es demana res per teclat: les jugades s'expliquen soles amb els
esdeveniments que ja envia el servidor. Amb un sol humà, tampoc surt la pantalla de relleu
— només té sentit quan hi ha dues persones compartint terminal.

### Jugar-hi tu sol contra la màquina: `--opponent`

```bash
uv run python -m truc_cli --opponent policy --target-score 12
```

Obre una **sola** connexió: és el `referee` qui seu l'agent i el condueix, sense que aquest
client n'hagi de saber res (decisió 014 de [docs/decisions.md](../docs/decisions.md)). Incompatible
amb `--player1`/`--player2` (el parser ho rebutja): amb `--opponent` només hi ha un seient per
triar, el de la persona que juga.

## Per què `--player1`/`--player2` obren dues connexions

Una per seient. Podria semblar més senzill obrir-ne una de sola i portar els dos jugadors des d'aquí, però aleshores el client tindria a la mà les cartes de tots dos i li tocaria decidir quines amaga.

Amb dues connexions, **cada seient rep del servidor la seva vista ja censurada** i el client no amaga mai res: només tria quina de les dues pinta. La censura continua sent responsabilitat exclusiva de `referee/projection.py` (invariant 4 de [CLAUDE.md](../CLAUDE.md)).

Entre torn i torn de dos humans hi ha una pantalla de relleu que neteja el terminal i espera un Enter, perquè el jugador que entra no vegi la mà de qui surt. Si algun seient és una màquina, aquesta pantalla no surt: no té sentit fer prémer Enter a ningú per un torn que no és seu.

`--opponent` no té aquest problema perquè no n'hi ha cap, de dilema: el bot no viu en aquest procés, hi seu directament el `referee`. `play_solo_game()` a `main.py` és el bucle equivalent per a aquest cas.

## Què hi ha i què no

- `render.py` — funcions **pures** de `PlayerView` cap a text. Sense connexions, sense teclat i sense estat: es proven senceres sense aixecar el servidor.
- `main.py` — les connexions, el bucle de la partida, qui seu a cada seient (humà o agent) i el relleu de pantalla.

El client **no aplica cap regla**. Les opcions que ofereix surten sempre de `PlayerView.legal_actions`, que ve del servidor; aquí no es calcula mai si una jugada val. Quan un seient és una màquina, qui hi seu és un `truc_ai.Agent`: `PlayerView` en compleix el `Protocol AgentView` per estructura, sense que `ai` hagi d'importar aquest paquet ni `referee` (decisió 008 de [docs/decisions.md](../docs/decisions.md)).

De `truc-engine` només se n'agafen els tipus del domini (`Card`, `Suit`, `Phase`, `TrucLevel`,
`EnvitLevel`) i les etiquetes de cada graó (`TRUC_LEVEL_LABEL`, `ENVIT_LEVEL_LABEL`) per
pintar-los. No s'hi criden ni `legal_actions()` ni `apply_action()`.

## Abast

Fita 4: 1 contra 1 amb el truc i els envits, més l'ampliació de la fita 3 (qualsevol dels dos
seients pot ser un humà o un agent del catàleg d'`ai`). Qui guanya el truc de la mà suma els
punts que valia l'aposta; qui guanya els envits, els seus, i es paguen primer.

`choose_action()` (a `main.py`) separa les accions de `legal_actions` per `kind`: numera les
cartes, ofereix el truc amb una lletra —`[t]`/`[r]` segons si s'obre la ronda o es respon— i els
envits amb una lletra pròpia per graó (`[e]` envit, `[j]` jo envit, `[d]` dos mes, `[f]` envit la
falta: les pujades d'envits no han de ser graduals, així que en poden sortir diverses alhora).
`[v]`/`[n]` per veure o no veure, compartits entre les dues escales perquè mai hi ha una aposta
de truc i una d'envits pendents de resposta a la vegada. `render.render_truc()` i
`render.render_envit()` ensenyen el valor en curs de cada escala i, si n'hi ha, l'aposta pendent
de resposta; `render_envit()` també ensenya sempre els envits propis del jugador.

## Estat

Funciona. S'hi pot jugar una partida sencera fins a la puntuació objectiu, amb truc i envits.
