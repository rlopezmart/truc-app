# Full de ruta

Estat actual i properes passes. Aquest fitxer canvia sovint: per això no viu a `CLAUDE.md`.

El full de ruta va **per fites jugables**, no per components. Cada fita ha de deixar alguna
cosa que es pugui provar d'extrem a extrem; val més tenir una llesca vertical prima que quatre
components a mitges.

---

## Fita 1 — 1 contra 1, només humans, sense apostes ✅

**Objectiu:** poder jugar una partida sencera de veritat, d'extrem a extrem.

- [x] Regles del joc especificades a [game-rules.md](game-rules.md) per a aquest abast
- [x] Glossari ampliat amb els termes que fa servir el motor
- [x] `engine`: tipus del domini, baralla de 36 cartes i jerarquia balear
- [x] `engine`: `legal_actions()`, `apply_action()`, resolució de basses i de mans
- [x] `referee`: models del protocol, projecció censurada i sessió de partida
- [x] `referee`: servidor de WebSocket
- [x] `cli`: client de terminal per jugar dos a la mateixa pantalla

**Com es prova:**

```bash
uv run uvicorn truc_referee.server:app --reload    # en una terminal
uv run python -m truc_cli                          # en una altra
```

**Fora d'abast a posta:** apostes, 2 contra 2, IA, simulador, frontend web.

---

## Fita 2 — El sistema d'apostes ✅

Les signatures de `legal_actions()` i `apply_action()` no s'han tocat, tal com es preveia, però
`GameState` sí: calen quatre camps nous (`bet_level`, `pending_bet`, `bet_opener`,
`last_raiser`) que no tenien on viure. Les accions van ser tres, no quatre: `RaiseBet(level=...)`,
`Accept` i `Decline` — «cantar truc» i «pujar a retruc» són la mateixa transició en graons
diferents de la mateixa escala, vegeu la decisió 010.

- [x] Especificar l'escala del truc a [game-rules.md](game-rules.md): qui pot cantar i quan, i
      quants punts val cada nivell tant si s'accepta com si es rebutja
- [x] Afegir els termes nous al [glossari](glossary.md)
- [x] `engine`: accions `RaiseBet`, `Accept` i `Decline`, i `Phase.BETTING` (decisió 010)
- [x] `engine`: puntuació de la mà segons l'aposta en joc, en lloc d'1 punt fix
- [x] `referee`: que la projecció ensenyi l'aposta en curs
- [x] `cli`: oferir el truc a banda de les cartes

## Fita 3 — Jugar-hi contra la màquina

- [x] `ai`: interfície base d'agent (`Agent`, `AgentView`) i agent aleatori de referència
      (`RandomAgent`, catàleg `dummy`)
- [x] `cli`: seure un agent del catàleg a qualsevol dels dos seients
      (`--player1`/`--player2`) i triar la puntuació objectiu (`--target-score`) en crear
      la partida. Avui qui asseu l'agent és el `cli`, no el `referee` — vegeu decisió 008
- [ ] `sim`: executar milers de partides per equilibrar regles i comparar agents
- [ ] Que el `referee` admeti seure un agent en un seient sense passar per cap client
- [ ] `ai`: agent MCTS amb determinització sobre la informació oculta

## Fita 4 — Els envits

- [ ] Especificar-los a [game-rules.md](game-rules.md)
- [ ] Implementar-los a `engine`, `referee` i els clients

## Fita 5 — Frontend web

- [ ] Triar l'stack i registrar-ho a [decisions.md](decisions.md)
- [ ] Generar els tipus de TypeScript a partir dels models Pydantic de `referee`
- [ ] Client web que parli el mateix protocol
- [ ] Pas de construcció del frontend a la CI

## Fita 6 — 2 contra 2

- [ ] Especificar-ho a [game-rules.md](game-rules.md), incloent-hi les senyes si n'hi ha
- [ ] Generalitzar `engine` a 4 seients i 2 parelles
- [ ] Emparellament a `referee`

---

## Decisions pendents

- Stack del frontend (fita 5).
- Si s'implementen altres variants (Truc Valencià) i quan. El dia que passi, la jerarquia
  haurà de sortir d'`engine` cap a `content/` (vegeu la decisió 007).
- Quan val la pena extreure el `gateway` de dins del `referee` (decisió 003).
