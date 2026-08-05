# `sim` — simulador

Executa milers de partides sense xarxa ni interfície, per equilibrar regles i avaluar agents.

Paquet Python: `truc_sim`.

## Per a què serveix

- Comprovar que una variant de regles no desequilibra el joc.
- Mesurar un agent nou contra l'agent aleatori de referència.
- Detectar estats impossibles o partides que no acaben.

## Posició al DAG

Importa `engine` i `ai`. És a dalt de tot: ningú l'importa.

## Motor de partides (`match.py`)

`play_game(agents, *, deal_rng, target_score, first_leader) -> GameResult` juga una partida
sencera cridant `engine` directament (`new_game`, `apply_action`, `start_hand`) i donant a cada
agent la vista censurada del seu seient amb `engine.project_seat()` (decisió 013): cap camí de
xarxa ni de sessió pel mig. `GameResult` porta el guanyador, el marcador final i un `HandOutcome`
per mà (qui s'ha endut el truc i els envits, i quants punts), útil per diagnosticar-hi coses més
fines que un simple percentatge de victòries.

`deal_rng` és l'**únic** generador que consumeix el repartiment; l'atzar propi de cada agent ha
de ser sempre un objecte `Random` separat, o els repartiments duplicats deixarien de ser-ho.

`play_duplicate(agent_a, agent_b, *, seed, ...)` juga el mateix repartiment dues vegades amb els
seients intercanviats (mateixa llavor de repartiment a totes dues crides): redueix la variància
de comparar dos agents en un factor d'~4 (ai/agent-approaches.md §6).

`MAX_HANDS = 47` és una guarda de seguretat, no una regla del joc: cap partida hauria de
superar-la mai (cada mà reparteix com a mínim un punt). Si hi arriba, `RunawayGameError` diu que
alguna cosa no tanca bé una mà, en lloc d'encallar-se en un bucle infinit.

## Mesurar la força d'un agent (`arena.py`)

Les relacions de força en jocs d'informació imperfecta **no són transitives** (ai/agent-approaches.md
§6): és perfectament possible que A guanyi B, B guanyi C i C guanyi A. Per això `run_match()` no
dona un sol percentatge de victòries contra el darrer agent que s'ha entrenat, sinó `MatchStats`
sobre una tanda de repartiments duplicats: victòries, pèrdues, l'interval de confiança del 95%
sobre `win_rate`, una diferència d'Elo (ancorada a `dummy = 0`, l'única referència fixa del
catàleg) i els punts de marge per mà —una senyal contínua i barata, no l'explotabilitat de debò,
que demana el calculador de millor resposta de la fita 6.

`FROZEN_OPPONENTS` és la piscina d'oponents congelats contra la qual mesurar sempre: mai només
contra l'últim agent, que és com els cicles passen desapercebuts durant setmanes.

`run_match(..., workers=N)` paral·lelitza amb `ProcessPoolExecutor`: cada repartiment té la seva
pròpia llavor derivada de `seed`, així que el resultat és reproduïble i **idèntic** en sèrie o en
paral·lel, amb el nombre de treballadors que sigui.

## Calibrar la política paramètrica: dues eines

`calibrate.py` és la senzilla (minuts, un sol oponent fix); `fictitious_play.py` és la de debò
(hores, piscina d'oponents i millor resposta iterada, decisió 017). Totes dues escriuen un
`ai/src/truc_ai/data/policy_d.json` compatible amb el catàleg `policy`/`policy-facil`.

### La senzilla (`calibrate.py`)

`calibrate()` puja de turó (*hill-climbing* amb soroll gaussià) sobre els pesos d'una
`truc_ai.PolicyParams`, partint d'`heuristic_prior()` (el punt de partida interpretable de
§3-D: partir de tots els pesos a zero no convergeix en un temps raonable) i mesurant cada
candidat contra un oponent amb `play_duplicate()`. Viu a `sim`, no a `ai`, perquè hi calen
`sim.match` i el catàleg d'oponents.

Cada iteració fa servir un **lot d'avaluació nou**: `best` i `candidate` sempre sobre el mateix
lot, però un de diferent a cada iteració. Reutilitzar sempre el mateix lot va ser el primer
intent i es va descartar en veure com de gran era la diferència entre el resultat *in-sample*
(0,625 sobre el lot fix) i el resultat contra un lot independent (0,54): la cerca en memoritzava
les particularitats en lloc d'aprendre una estratègia que generalitzés.

**No és** el *fictitious play* complet que descriu ai/agent-approaches.md §3-D (jugar contra la
mitjana històrica d'oponents en lloc de contra un de fix, precisament per evitar cicles), sinó
una cerca local molt més senzilla. Calibra contra `engine` directament, no `ai.fasthand`: a
aquesta escala (desenes d'iteracions, desenes de repartiments duplicats cadascuna) `engine` ja
és prou ràpid, i integrar `fasthand` aquí voldria dir reconstruir el bucle de repartiment de
mans que `sim.match.play_game` ja fa.

```bash
uv run python -m truc_sim.calibrate --iterations 80 --seed 7 --target-score 24 \
    --out ai/src/truc_ai/data/policy_d.json
```

El resultat que hi ha versionat: **~62-65% de victòries contra `dummy`, validat fora de mostra**
sobre milers de partides independents — molt per sota del >80% que apuntava el pla original,
però una millora real i estable, no soroll.

### La de debò (`fictitious_play.py`, decisió 017)

Piscina d'oponents **append-only** (la generació 0 és `heuristic_prior()`, les entrades ja
fetes no es reescriuen mai) i (1+1)-ES isotròpica amb pas adaptatiu (regla del 1/5 de
Rechenberg) contra un rival mostrejat de tot l'historial —no un de fix— a cada partida
d'entrenament: l'aproximació per mostreig de *fictitious play*. Cada generació nova s'enfronta
també a `dummy`, a la generació 0 i a l'anterior, i n'actualitza l'Elo; tot es desa a
`<pool-dir>/leaderboard.csv`, `pool/generation_NNNN.json` i `manifest.json`, amb escriptura
atòmica. **Interrompible i represable**: tornar a cridar `run` amb el mateix `--pool-dir`
continua on ho havia deixat.

```bash
# Entrenar (o reprendre). Pensat per córrer hores: --generations és l'objectiu total
# (comptant la generació 0), no quantes se n'afegeixen aquesta vegada.
uv run python -m truc_sim.fictitious_play run \
    --pool-dir sim/runs/fictitious_play_1 \
    --generations 1500 \
    --inner-iterations 40 \
    --games-per-evaluation 80 \
    --leaderboard-games 150 \
    --workers 4 \
    --target-score 24 \
    --seed 1

# En qualsevol moment, en una altra terminal, veure la classificació sense aturar l'entrenament:
uv run python -m truc_sim.fictitious_play leaderboard --pool-dir sim/runs/fictitious_play_1

# Quan es decideixi aturar-ho (Ctrl-C és segur):
uv run python -m truc_sim.fictitious_play promote \
    --pool-dir sim/runs/fictitious_play_1 \
    --out ai/src/truc_ai/data/policy_d.json
```

A tenir en compte:

- `--workers` reparteix les partides d'una generació amb `ProcessPoolExecutor`, **un sol cop
  creat per a tota la cerca** (no a cada avaluació: un primer intent ho feia així i sortia
  ~35× més lent amb el mateix pressupost de partides, vegeu la decisió 017). Amb 4 nuclis, unes
  desenes de segons per generació a l'escala de dalt (`target_score=24`); la comanda mateixa
  imprimeix elapsed/mitjana/ETA a cada generació perquè es pugui ajustar `--generations` sense
  endevinar-ho.
- `--dummy-fraction` (0,15 per defecte) és la fracció de partides d'entrenament contra `dummy`
  en lloc d'un membre de la piscina: mai oblidar com es guanya l'atzar pur.
- La taula de classificació és aproximada, no un torneig exacte: cada generació hi calcula el
  seu Elo un sol cop (contra `dummy` més un parell de membres mostrejats) i no es
  retroactualitza més endavant. Prou per veure tendència i triar quina promoure; no és una
  mesura d'explotabilitat (això és feina del calculador de millor resposta, fita 6).

## Executar

```bash
uv run python -m truc_sim --a dummy --games 2000 --seed 1                    # contra la piscina congelada
uv run python -m truc_sim --a policy --b dummy --games 2000 --seed 1 --workers 8
```

## Proves lentes

Les simulacions llargues es marquen amb `@pytest.mark.slow` i **no** s'executen a les
comprovacions ràpides de `develop`. Només corren a la CI completa, als PR cap a `main`
(vegeu [docs/decisions.md](../docs/decisions.md) 004).

```bash
uv run pytest -m slow          # només les lentes
uv run pytest -m "not slow"    # el que corre a cada push
```

## Estat

`match.py` (`play_game`/`play_duplicate`/`GameResult`), `arena.py` (`run_match`/`MatchStats`,
`python -m truc_sim`), `calibrate.py` i `fictitious_play.py` (decisió 017) fets. Fita 4
completa; `fictitious_play.py` és treball addicional més enllà de la fita, a petició directa,
per pujar el nivell de `policy` per sobre del que va deixar `calibrate.py`.
Vegeu [docs/ROADMAP.md](../docs/ROADMAP.md).
