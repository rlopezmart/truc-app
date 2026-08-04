# CLAUDE.md — Truc Balear

Document d'entrada del projecte. Es carrega en context a cada sessió, així que ha de ser **curt i estable**.

> **Criteri d'inclusió:** si una cosa canvia més d'un cop al mes, no va en aquest fitxer. Va al `README.md` del component corresponent o a [docs/ROADMAP.md](docs/ROADMAP.md).

---

## Regla d'idiomes (obligatòria)

| Àmbit | Idioma |
|---|---|
| Documentació, fitxers Markdown, comentaris explicatius llargs | **Català** |
| Codi, identificadors, noms de carpetes, noms de fitxers | **Anglès** |
| Missatges de commit | **Anglès** (Conventional Commits) |
| Termes del domini dins del codi | Vegeu [docs/glossary.md](docs/glossary.md) |

El vocabulari del Truc és en català (*truc*, *envit*, *basa*, *mà*...) però els identificadors del codi han d'anar en anglès. La taula d'equivalències canònica és a [docs/glossary.md](docs/glossary.md) i **no es pot improvisar**: si un terme no hi surt, s'hi afegeix abans d'utilitzar-lo.

---

## Què és aquest projecte

Implementació del joc de cartes **Truc Balear**, la variant de les Illes Balears del truc, jugat amb baralla espanyola.

- Modalitats **1 contra 1** i **2 contra 2** (parelles enfrontades).
- Admet **jugadors humans i agents d'IA** indistintament.
- Projecte personal. **No hi ha intenció de sortir al mercat** de moment.

### El joc en dues línies

Es reparteixen 3 cartes per jugador. Es disputen fins a 3 basses per mà. En paral·lel al joc de cartes hi ha un sistema d'apostes (*truc* i *envits*) que augmenta els punts en joc. Guanya la partida qui arriba abans a la puntuació objectiu.

Les regles canòniques i completes són a **[docs/game-rules.md](docs/game-rules.md)**. Aquest fitxer és l'única font de veritat sobre les regles: si el codi i aquest document discrepen, el document té raó.

---

## Com es treballa

### Control de versions

- **Branques:** `main` (protegida, només releases) i `develop` (tronc de treball).
- Les branques de feina surten de `develop` i hi tornen: `feat/...`, `fix/...`, `chore/...`, `docs/...`, `refactor/...`.
- Integració freqüent a `develop`: branques de vida curta, res de branques que visquin setmanes.
- `main` només rep merges des de `develop` mitjançant PR manual, per generar una release.
- **Conventional Commits** obligatoris (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`).

### Qualitat abans del commit

- **pre-commit** configurat a l'arrel. Executa formatador, linter i comprovació de tipus.
- Cap commit hauria d'entrar amb els hooks fallant.
- La CI completa **no s'executa a cada push a `develop`** (vegeu [docs/decisions.md](docs/decisions.md)).

### Dependències i entorn

- **`uv`** és l'únic gestor de dependències i entorns de Python. **No fer servir `pip` directament.**
- Workspace multipaquet: cada component Python té el seu `pyproject.toml`.
- El backend és **Python** i s'hi vol mantenir. Qualsevol proposta de canviar de llenguatge en una part del backend és una decisió d'arquitectura i s'ha de registrar a [docs/decisions.md](docs/decisions.md).

### Desplegament

**No hi ha desplegament remot de moment.** Tot s'executa en local. No cal escriure Dockerfiles, manifests de Kubernetes ni configuració de núvol tret que es demani explícitament.

---

## Comandes habituals

```bash
# Proves
uv run pytest                          # totes
uv run pytest engine/                  # només el motor de regles

# Qualitat
uv run ruff check .
uv run ruff format .
uv run mypy --strict engine/

# Executar
uv run uvicorn truc_referee.server:app --reload    # servidor de partida
uv run python -m truc_cli                          # client de terminal (una altra terminal)
uv run python -m truc_cli --player2 dummy --target-score 12   # contra la màquina

# Hooks
uv run pre-commit run --all-files
```

---

## Invariants d'arquitectura

Aquestes regles són globals i no es negocien component a component.

1. **El motor és pur i determinista.** `engine` no fa entrada/sortida, no té estat global i no genera aleatorietat pel seu compte: el generador s'injecta des de fora. Mateix estat + mateixa acció + mateixa llavor → mateix resultat, sempre.
2. **El graf de dependències és un DAG amb `engine` a la base.** `engine` no importa res del projecte. `referee` importa `engine`. `ai` importa `engine`. `sim` importa `engine` i `ai`. `cli` importa `referee` i `ai`. Mai a l'inrevés.
3. **L'IA és un client més.** L'agent es connecta pel mateix protocol que un humà i rep la mateixa vista censurada. No té accés privilegiat a l'estat complet. La dificultat es modula amb profunditat de cerca i soroll, mai amb informació extra.
4. **El referee projecta, el client no filtra.** El servidor no envia mai cartes ocultes al client. La censura és una frontera de seguretat, no una decisió de presentació. Què és públic i què no és una regla del joc: es calcula a `engine.project_seat()`; `referee` només hi afegeix `type` i `game_id` per construir el que viatja pel protocol.
5. **L'estat del joc és immutable.** `apply_action` retorna un estat nou; no muta mai el que rep.

---

## Arbre de directoris

| Component | Propòsit | Detall |
|---|---|---|
| `engine/` | Motor de regles pur. Tipus del domini, accions legals, resolució de basses i puntuació. El cor del projecte. | [engine/README.md](engine/README.md) |
| `referee/` | Servidor autoritatiu de partida. Estat de la sessió, torns, temporitzadors, projecció de la vista per jugador. | [referee/README.md](referee/README.md) |
| `gateway/` | Identitat, sessions, lobby i emparellament. Arrenca fusionat amb `referee`; s'extreu quan creixi. | [gateway/README.md](gateway/README.md) |
| `ai/` | Agents d'IA. Interfície base, agent aleatori de referència i agent de política paramètrica calibrada. | [ai/README.md](ai/README.md) |
| `sim/` | Simulador sense xarxa ni interfície. Executa milers de partides per equilibrar regles i avaluar agents. | [sim/README.md](sim/README.md) |
| `cli/` | Client de terminal. Dos jugadors a la mateixa pantalla, pel mateix protocol que qualsevol altre client. | [cli/README.md](cli/README.md) |
| `frontend/` | Client web. Stack encara per decidir. | [frontend/README.md](frontend/README.md) |
| `content/` | Dades del joc: definicions de cartes i variants de regles. Dades, no codi. | [content/README.md](content/README.md) |
| `docs/` | Documentació transversal: regles, glossari, protocol, decisions i full de ruta. | — |

### Documentació transversal

- **[docs/game-rules.md](docs/game-rules.md)** — regles canòniques del Truc Balear. Referència obligada abans de tocar `engine`.
- **[docs/glossary.md](docs/glossary.md)** — equivalències entre el vocabulari català del joc i els identificadors anglesos del codi.
- **[docs/ws-protocol.md](docs/ws-protocol.md)** — missatges entre `referee` i clients.
- **[docs/decisions.md](docs/decisions.md)** — decisions d'arquitectura preses i el seu perquè.
- **[docs/ROADMAP.md](docs/ROADMAP.md)** — estat actual i properes passes.

---

## Convencions de codi

- Tipatge estricte a tot arreu. `mypy --strict` ha de passar net a `engine/`.
- Els tipus del domini en PascalCase (`Card`, `GameState`, `PlayerAction`); la resta en snake_case.
- Els models de dades es defineixen amb Pydantic v2 i són immutables (`frozen=True`) dins de `engine`.
- Les proves del motor van primer: abans d'implementar `referee` o `ai`, `engine` ha de tenir cobertes totes les accions legals i el seu efecte sobre l'estat.

---

## Què NO s'ha de fer

- **No** afegir dependències externes al paquet `engine`. Ha de ser Python pur (Pydantic és l'única excepció admesa).
- **No** fer servir `random` global ni `time` dins d'`engine`. Tot el que sigui no determinista s'injecta.
- **No** posar lògica de regles al `referee`. Si cal decidir si una jugada és legal, es pregunta a `engine`.
- **No** enviar l'estat complet al client i amagar cartes a la interfície.
- **No** donar a l'agent d'IA cap accés que un humà no tingui.
- **No** fer servir `pip install`. Sempre `uv`.
- **No** crear infraestructura de desplegament sense que es demani.
