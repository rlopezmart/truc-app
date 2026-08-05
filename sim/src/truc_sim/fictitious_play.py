"""Fictitious play de debò: piscina d'oponents + iteració de millor resposta (§3-D, decisió 017).

`sim.calibrate` fa una pujada de turó contra `dummy` sol (decisió 016): documentat com **no**
el *fictitious play* que descriu ai/agent-approaches.md §3-D. Aquí, cada candidat s'enfronta a
un rival mostrejat de tot l'historial de campions —l'aproximació estàndard de *fictitious play*
per mostreig, que s'acosta en expectació a jugar contra l'estratègia mitjana, sense haver de
promitjar paràmetres (que no tindria cap sentit per a una política softmax)— i la piscina és
**append-only**: la generació 0 és `heuristic_prior()` i les entrades ja fetes no es reescriuen
mai, així que fan alhora de piscina d'entrenament i de referències congelades
(`sim.arena.FROZEN_OPPONENTS`, generalitzat a tot l'historial).

La cerca interna de cada generació és una (1+1)-ES isotròpica amb pas adaptatiu (regla del 1/5
de Rechenberg): muta **tots** els pesos amb soroll gaussià petit, puja el pas si més d'1 de
cada 5 candidats milloren el campió actual, el baixa si en milloren menys. Cada iteració interna
fa servir un lot d'avaluació **nou** (decisió 016: reutilitzar-lo fa que la cerca en memoritzi
les particularitats en lloc de generalitzar).

Persistent i represable, pensat per córrer hores, no minuts:

    <pool-dir>/manifest.json               configuració de la darrera execució
    <pool-dir>/leaderboard.csv             una fila per generació (Elo + percentatges)
    <pool-dir>/pool/generation_0000.json   heuristic_prior(), mai es reescriu
    <pool-dir>/pool/generation_0001.json
    ...

Escriptura sempre atòmica (fitxer temporal + `rename`): interrompre l'entrenament no deixa mai
un fitxer a mig escriure, i tornar a executar la mateixa comanda hi reprèn.

    uv run python -m truc_sim.fictitious_play run --pool-dir DIR --generations N --workers W
    uv run python -m truc_sim.fictitious_play leaderboard --pool-dir DIR
    uv run python -m truc_sim.fictitious_play promote --pool-dir DIR --out ai/.../policy_d.json
"""

import argparse
import csv
import datetime
import json
import math
import random
import time
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import AbstractContextManager, nullcontext
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Final, Literal

from truc_ai.catalog import build_agent
from truc_ai.policy import PolicyParams, heuristic_prior
from truc_ai.policy_agent import PolicyAgent
from truc_engine.state import DEFAULT_TARGET_SCORE
from truc_sim.match import GameResult, play_duplicate

DUMMY: Final = "dummy"
Opponent = PolicyParams | Literal["dummy"]
"""Un rival d'entrenament: o bé una política de la piscina, o bé `dummy` mateix."""

DUMMY_ELO: Final[float] = 0.0
"""Àncora fixa: mateix conveni que `sim.arena.FROZEN_OPPONENTS`."""

_DEFAULT_K: Final[float] = 24.0
_DEFAULT_STEP: Final[float] = 0.3
_SUCCESS_TARGET: Final[float] = 0.2
"""Regla del 1/5 de Rechenberg: puja el pas si més d'1 de cada 5 mutacions milloren."""
_STEP_FACTOR: Final[float] = 0.85

_LEADERBOARD_FIELDS: Final[tuple[str, ...]] = (
    "generation",
    "timestamp",
    "cumulative_games",
    "step",
    "win_rate_vs_dummy",
    "win_rate_vs_heuristic_prior",
    "win_rate_vs_prev_generation",
    "elo",
)


# --------------------------------------------------------------------------
# Tipus
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class LeaderboardRow:
    """Una fila de `leaderboard.csv`: l'estat d'una generació concreta."""

    generation: int
    timestamp: str
    cumulative_games: int
    """Repartiments duplicats jugats en total des de l'inici d'aquesta piscina."""
    step: float
    """El pas de mutació **després** d'aquesta generació."""
    win_rate_vs_dummy: float
    win_rate_vs_heuristic_prior: float
    """Contra la generació 0. `0.5` per definició a la generació 0 mateixa (jugar contra si
    mateixa no vol dir res)."""
    win_rate_vs_prev_generation: float
    """`0.5` per definició a la generació 0 (no n'hi ha, d'anterior)."""
    elo: float


@dataclass(frozen=True)
class Manifest:
    """Configuració de la darrera execució sobre una piscina, per detectar-hi canvis en
    reprendre."""

    seed: int
    target_score: int
    dummy_fraction: float
    step: float
    cumulative_games: int


@dataclass(frozen=True)
class GenerationResult:
    """El resultat de la cerca interna d'una generació."""

    champion: PolicyParams
    step: float
    games_played: int
    successes: int
    attempts: int


# --------------------------------------------------------------------------
# Piscina: desar, carregar, mutar
# --------------------------------------------------------------------------


def _pool_dir(base: Path) -> Path:
    return base / "pool"


def _generation_path(base: Path, index: int) -> Path:
    return _pool_dir(base) / f"generation_{index:04d}.json"


def load_pool(base: Path) -> list[PolicyParams]:
    """La piscina sencera, en ordre de generació. Buida si `base` encara no en té cap."""
    directory = _pool_dir(base)
    if not directory.exists():
        return []
    indices = sorted(
        int(path.stem.removeprefix("generation_")) for path in directory.glob("generation_*.json")
    )
    return [PolicyParams.load(_generation_path(base, index)) for index in indices]


def save_generation(base: Path, index: int, params: PolicyParams) -> None:
    """Desa `params` com la generació `index`. Escriptura atòmica."""
    path = _generation_path(base, index)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(params.to_json() + "\n")
    tmp.replace(path)


def _isotropic_mutate(params: PolicyParams, rng: random.Random, *, step: float) -> PolicyParams:
    """Soroll gaussià petit a **tots** els pesos, escala `step` — (1+1)-ES clàssica.

    A diferència de `sim.calibrate._mutate()` (pertorba 3 coordenades a l'atzar amb un pas
    fix), aquí es muta tot el vector: amb un pressupost de moltes generacions convé una cerca
    isotròpica amb pas adaptatiu, no salts dispersos.
    """
    weights = {
        category: tuple(value + rng.gauss(0.0, step) for value in values)
        for category, values in params.weights.items()
    }
    return PolicyParams(weights=weights)


def _update_step(step: float, success_rate: float) -> float:
    """Regla del 1/5: puja el pas si `success_rate` > 0,2, el baixa si és menor."""
    if success_rate > _SUCCESS_TARGET:
        return step / _STEP_FACTOR
    if success_rate < _SUCCESS_TARGET:
        return step * _STEP_FACTOR
    return step


def _sample_opponent(
    pool: Sequence[PolicyParams], rng: random.Random, *, dummy_fraction: float
) -> Opponent:
    """`dummy` amb probabilitat `dummy_fraction` (per no oblidar mai a guanyar l'atzar pur);
    altrament, un membre uniforme a l'atzar de `pool`."""
    if not pool or rng.random() < dummy_fraction:
        return DUMMY
    return rng.choice(list(pool))


# --------------------------------------------------------------------------
# Jugar partides, en paral·lel
# --------------------------------------------------------------------------


def _opponent_weights(opponent: Opponent) -> dict[str, tuple[float, ...]] | None:
    """`None` vol dir `dummy`. Cal passar pesos (no `PolicyParams`) a través del
    `ProcessPoolExecutor`: és el que fa `_play_one_game`, no un objecte més gran."""
    if isinstance(opponent, PolicyParams):
        return dict(opponent.weights)
    return None


def _play_one_game(
    candidate_weights: dict[str, tuple[float, ...]],
    opponent_weights: dict[str, tuple[float, ...]] | None,
    seed: int,
    target_score: int,
) -> tuple[GameResult, GameResult]:
    """Juga un repartiment duplicat. Funció de mòdul perquè `ProcessPoolExecutor` la pugui
    importar (fer-ne *pickle*) a cada procés treballador (vegeu `sim.arena._play_one`)."""
    candidate = PolicyAgent(random.Random(seed), params=PolicyParams(weights=candidate_weights))
    if opponent_weights is None:
        opponent = build_agent("dummy", random.Random(seed + 1))
    else:
        opponent = PolicyAgent(
            random.Random(seed + 1), params=PolicyParams(weights=opponent_weights)
        )
    return play_duplicate(candidate, opponent, seed=seed, target_score=target_score)


def _derive_seeds(seed: int, games: int) -> list[int]:
    rng = random.Random(seed)
    return [rng.randrange(2**63) for _ in range(games)]


def _executor_or_none(workers: int) -> AbstractContextManager[ProcessPoolExecutor | None]:
    """Un `ProcessPoolExecutor` si `workers > 1`, o un context que no fa res i dona `None`."""
    if workers <= 1:
        return nullcontext(None)
    return ProcessPoolExecutor(max_workers=workers)


def _play_batch(
    candidate: PolicyParams,
    opponents: list[Opponent],
    deal_seeds: list[int],
    *,
    target_score: int,
    executor: ProcessPoolExecutor | None,
) -> float:
    """Percentatge de victòries de `candidate` sobre un lot de repartiments duplicats, cadascun
    amb el seu propi oponent (ja mostrejat) i la seva pròpia llavor de repartiment.

    `executor` és **un de ja creat i compartit** entre moltes crides, no un de nou cada
    vegada: crear un `ProcessPoolExecutor` té un cost fix (engegar processos) que, repetit a
    cada avaluació d'una cerca de milers d'iteracions, s'acaba menjant tot el guany de la
    paral·lelització. `None` vol dir «en sèrie, sense processos nous»."""
    candidate_weights = dict(candidate.weights)
    opponent_weights_list = [_opponent_weights(o) for o in opponents]
    games = len(deal_seeds)

    pairs: list[tuple[GameResult, GameResult]]
    if executor is None:
        pairs = [
            _play_one_game(candidate_weights, ow, s, target_score)
            for ow, s in zip(opponent_weights_list, deal_seeds, strict=True)
        ]
    else:
        pairs = list(
            executor.map(
                _play_one_game,
                [candidate_weights] * games,
                opponent_weights_list,
                deal_seeds,
                [target_score] * games,
            )
        )

    wins = sum(int(first.winner == 0) + int(second.winner == 1) for first, second in pairs)
    return wins / (2 * games)


def _win_rate_against(
    candidate: PolicyParams,
    opponent: Opponent,
    *,
    games: int,
    seed: int,
    target_score: int,
    executor: ProcessPoolExecutor | None,
) -> float:
    """Com `win_rate_against()`, sobre un `executor` ja creat (vegeu `_play_batch`)."""
    return _play_batch(
        candidate,
        [opponent] * games,
        _derive_seeds(seed, games),
        target_score=target_score,
        executor=executor,
    )


def _win_rate_against_pool(
    candidate: PolicyParams,
    pool: Sequence[PolicyParams],
    *,
    games: int,
    seed: int,
    target_score: int,
    dummy_fraction: float,
    executor: ProcessPoolExecutor | None,
) -> float:
    """Com `win_rate_against_pool()`, sobre un `executor` ja creat (vegeu `_play_batch`)."""
    sampling_rng = random.Random(seed ^ 0x5F3759DF)
    opponents = [
        _sample_opponent(pool, sampling_rng, dummy_fraction=dummy_fraction) for _ in range(games)
    ]
    return _play_batch(
        candidate,
        opponents,
        _derive_seeds(seed, games),
        target_score=target_score,
        executor=executor,
    )


def win_rate_against(
    candidate: PolicyParams,
    opponent: Opponent,
    *,
    games: int,
    seed: int,
    target_score: int,
    workers: int = 1,
) -> float:
    """Percentatge de victòries de `candidate` contra el **mateix** `opponent` a totes les
    `games` partides duplicades. Per a comparacions fixes (classificació): vs `dummy`, vs una
    generació concreta.

    Crea el seu propi `ProcessPoolExecutor` si `workers > 1` — còmode per a crides soltes
    (proves, scripts curts), però no és el que fa servir `run()` interiorment (vegeu
    `_win_rate_against`, que reutilitza un `executor` compartit per a tota la cerca)."""
    with _executor_or_none(workers) as executor:
        return _win_rate_against(
            candidate,
            opponent,
            games=games,
            seed=seed,
            target_score=target_score,
            executor=executor,
        )


def win_rate_against_pool(
    candidate: PolicyParams,
    pool: Sequence[PolicyParams],
    *,
    games: int,
    seed: int,
    target_score: int,
    dummy_fraction: float,
    workers: int = 1,
) -> float:
    """Percentatge de victòries de `candidate` sobre `games` repartiments duplicats, **cadascun
    contra un oponent mostrejat de `pool`** (o `dummy`) — l'aproximació per mostreig de jugar
    contra l'estratègia mitjana de tot l'historial (*fictitious play*).

    Com `win_rate_against`, crea el seu propi `ProcessPoolExecutor` per a aquesta crida sola;
    `run()` fa servir la variant `_win_rate_against_pool` amb un `executor` compartit."""
    with _executor_or_none(workers) as executor:
        return _win_rate_against_pool(
            candidate,
            pool,
            games=games,
            seed=seed,
            target_score=target_score,
            dummy_fraction=dummy_fraction,
            executor=executor,
        )


# --------------------------------------------------------------------------
# Elo
# --------------------------------------------------------------------------


def _expected_score(rating: float, opponent_rating: float) -> float:
    return 1.0 / (1.0 + math.pow(10.0, (opponent_rating - rating) / 400.0))


def elo_update(
    rating: float, opponent_rating: float, score: float, *, k: float = _DEFAULT_K
) -> float:
    """Actualització d'Elo estàndard. `score` és la fracció de victòries obtinguda sobre un
    lot de partides (no cal que sigui 0/1: una mitjana de resultats és una entrada vàlida)."""
    return rating + k * (score - _expected_score(rating, opponent_rating))


# --------------------------------------------------------------------------
# Cerca interna d'una generació
# --------------------------------------------------------------------------


def run_generation(
    pool: Sequence[PolicyParams],
    start: PolicyParams,
    step: float,
    rng: random.Random,
    *,
    inner_iterations: int,
    games_per_evaluation: int,
    dummy_fraction: float,
    target_score: int,
    executor: ProcessPoolExecutor | None,
    base_seed: int,
) -> GenerationResult:
    """`inner_iterations` passos de (1+1)-ES contra oponents mostrejats de `pool`, partint de
    `start` (el campió de la generació anterior: refinament continu, no des de zero).

    `executor` és compartit amb la resta de la cerca (vegeu `_play_batch`): aquí és on de debò
    importa no crear-ne un de nou a cada iteració."""
    best = start
    successes = 0
    games_played = 0

    for inner in range(inner_iterations):
        eval_seed = base_seed + inner * games_per_evaluation * 4 + 1
        candidate = _isotropic_mutate(best, rng, step=step)

        best_rate = _win_rate_against_pool(
            best,
            pool,
            games=games_per_evaluation,
            seed=eval_seed,
            target_score=target_score,
            dummy_fraction=dummy_fraction,
            executor=executor,
        )
        candidate_rate = _win_rate_against_pool(
            candidate,
            pool,
            games=games_per_evaluation,
            seed=eval_seed,
            target_score=target_score,
            dummy_fraction=dummy_fraction,
            executor=executor,
        )
        games_played += 2 * games_per_evaluation
        if candidate_rate > best_rate:
            best = candidate
            successes += 1

    new_step = _update_step(step, successes / inner_iterations if inner_iterations else 0.0)
    return GenerationResult(
        champion=best,
        step=new_step,
        games_played=games_played,
        successes=successes,
        attempts=inner_iterations,
    )


# --------------------------------------------------------------------------
# Classificació
# --------------------------------------------------------------------------


def _now_iso() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def write_leaderboard_row(path: Path, row: LeaderboardRow) -> None:
    """Afegeix `row` a `path` (capçalera inclosa si el fitxer encara no existeix)."""
    is_new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=_LEADERBOARD_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(
            {
                "generation": row.generation,
                "timestamp": row.timestamp,
                "cumulative_games": row.cumulative_games,
                "step": f"{row.step:.6f}",
                "win_rate_vs_dummy": f"{row.win_rate_vs_dummy:.4f}",
                "win_rate_vs_heuristic_prior": f"{row.win_rate_vs_heuristic_prior:.4f}",
                "win_rate_vs_prev_generation": f"{row.win_rate_vs_prev_generation:.4f}",
                "elo": f"{row.elo:.2f}",
            }
        )


def read_leaderboard(path: Path) -> list[LeaderboardRow]:
    """Totes les files de `path`, en l'ordre que hi són. `[]` si `path` no existeix."""
    if not path.exists():
        return []
    rows = []
    with path.open(newline="") as handle:
        for raw in csv.DictReader(handle):
            rows.append(
                LeaderboardRow(
                    generation=int(raw["generation"]),
                    timestamp=raw["timestamp"],
                    cumulative_games=int(raw["cumulative_games"]),
                    step=float(raw["step"]),
                    win_rate_vs_dummy=float(raw["win_rate_vs_dummy"]),
                    win_rate_vs_heuristic_prior=float(raw["win_rate_vs_heuristic_prior"]),
                    win_rate_vs_prev_generation=float(raw["win_rate_vs_prev_generation"]),
                    elo=float(raw["elo"]),
                )
            )
    return rows


def _leaderboard_row_for(
    pool: Sequence[PolicyParams],
    generation: int,
    elo_table: dict[int, float],
    cumulative_games: int,
    *,
    games: int,
    seed: int,
    target_score: int,
    executor: ProcessPoolExecutor | None,
    rng: random.Random,
    step: float,
) -> tuple[LeaderboardRow, int]:
    """Calcula la fila de classificació de `pool[generation]`.

    Juga contra `dummy`, contra la generació 0 i contra l'anterior (llevat que `generation`
    en sigui la 0, on els dos últims no volen dir res i es deixen a `0.5`). L'Elo s'estima amb
    `dummy` (àncora fixa) més fins a 2 membres addicionals de la piscina amb Elo ja conegut.
    """
    champion = pool[generation]
    games_played = 0

    vs_dummy = _win_rate_against(
        champion, DUMMY, games=games, seed=seed, target_score=target_score, executor=executor
    )
    games_played += games

    if generation == 0:
        vs_gen0 = 0.5
        vs_prev = 0.5
    else:
        vs_gen0 = _win_rate_against(
            champion,
            pool[0],
            games=games,
            seed=seed + 1,
            target_score=target_score,
            executor=executor,
        )
        games_played += games
        vs_prev = _win_rate_against(
            champion,
            pool[generation - 1],
            games=games,
            seed=seed + 2,
            target_score=target_score,
            executor=executor,
        )
        games_played += games

    reference_indices: list[int | None] = [None]
    known = [index for index in range(generation) if index in elo_table]
    reference_indices += rng.sample(known, min(2, len(known)))

    base_rating = elo_table.get(generation, 0.0)
    updates = []
    for ref_index in reference_indices:
        if ref_index is None:
            updates.append(elo_update(base_rating, DUMMY_ELO, vs_dummy))
            continue
        opponent_rating = elo_table[ref_index]
        score = _win_rate_against(
            champion,
            pool[ref_index],
            games=games,
            seed=seed + 100 + ref_index,
            target_score=target_score,
            executor=executor,
        )
        games_played += games
        updates.append(elo_update(base_rating, opponent_rating, score))
    elo = sum(updates) / len(updates)

    cumulative_games += games_played
    row = LeaderboardRow(
        generation=generation,
        timestamp=_now_iso(),
        cumulative_games=cumulative_games,
        step=step,
        win_rate_vs_dummy=vs_dummy,
        win_rate_vs_heuristic_prior=vs_gen0,
        win_rate_vs_prev_generation=vs_prev,
        elo=elo,
    )
    return row, cumulative_games


def _print_leaderboard(pool_dir: Path) -> None:
    rows = read_leaderboard(pool_dir / "leaderboard.csv")
    if not rows:
        print(f"Encara no hi ha classificació a {pool_dir}.")
        return
    ranked = sorted(rows, key=lambda r: r.elo, reverse=True)
    print("\n  Classificació (per Elo):")
    print(f"  {'gen':>5} {'elo':>8} {'vs dummy':>9} {'vs gen0':>8} {'vs ant.':>8}")
    for row in ranked[:15]:
        print(
            f"  {row.generation:>5} {row.elo:8.1f} {row.win_rate_vs_dummy:8.1%} "
            f"{row.win_rate_vs_heuristic_prior:7.1%} {row.win_rate_vs_prev_generation:7.1%}"
        )
    print()


# --------------------------------------------------------------------------
# Manifest
# --------------------------------------------------------------------------


def load_manifest(path: Path) -> Manifest | None:
    if not path.exists():
        return None
    return Manifest(**json.loads(path.read_text()))


def save_manifest(path: Path, manifest: Manifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(asdict(manifest), indent=2))
    tmp.replace(path)


def _format_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}h{minutes:02d}m"
    if minutes:
        return f"{minutes}m{secs:02d}s"
    return f"{secs}s"


# --------------------------------------------------------------------------
# El bucle principal
# --------------------------------------------------------------------------


def run(
    pool_dir: Path,
    *,
    generations: int,
    inner_iterations: int = 40,
    games_per_evaluation: int = 80,
    leaderboard_games: int = 150,
    workers: int = 1,
    target_score: int = DEFAULT_TARGET_SCORE,
    seed: int = 1,
    dummy_fraction: float = 0.15,
    report_every: int = 10,
    initial_step: float = _DEFAULT_STEP,
) -> None:
    """Entrena (o reprèn) la piscina a `pool_dir` fins a tenir `generations` generacions
    (comptant la 0). Interrompible en qualsevol moment; tornar a cridar amb els mateixos
    arguments hi reprèn.
    """
    pool_dir.mkdir(parents=True, exist_ok=True)
    pool = load_pool(pool_dir)
    leaderboard_path = pool_dir / "leaderboard.csv"
    manifest_path = pool_dir / "manifest.json"

    if not pool:
        pool = [heuristic_prior()]
        save_generation(pool_dir, 0, pool[0])

    rows = read_leaderboard(leaderboard_path)
    elo_table = {row.generation: row.elo for row in rows}
    cumulative_games = rows[-1].cumulative_games if rows else 0

    manifest = load_manifest(manifest_path)
    step = manifest.step if manifest is not None else initial_step
    if manifest is not None and (manifest.seed != seed or manifest.target_score != target_score):
        print(
            f"Avís: {manifest_path} es va crear amb seed={manifest.seed} "
            f"target_score={manifest.target_score}; ara es fa servir seed={seed} "
            f"target_score={target_score}. La piscina existent es conserva."
        )

    start_generation = len(pool)
    search_rng = random.Random(seed + 999_983)
    times: list[float] = []

    # Un `ProcessPoolExecutor` compartit per a tota la cerca, no un de nou a cada avaluació
    # (vegeu `_play_batch`): crear-ne un té un cost fix que, repetit milers de vegades, es
    # menja tot el guany de la paral·lelització.
    with _executor_or_none(workers) as executor:
        reconcile_rng = random.Random(seed)
        for index in range(len(rows), len(pool)):
            row, cumulative_games = _leaderboard_row_for(
                pool,
                index,
                elo_table,
                cumulative_games,
                games=leaderboard_games,
                seed=seed + index,
                target_score=target_score,
                executor=executor,
                rng=reconcile_rng,
                step=step,
            )
            write_leaderboard_row(leaderboard_path, row)
            elo_table[index] = row.elo

        if start_generation > generations:
            print(
                f"Ja hi ha {start_generation - 1} generacions a {pool_dir} "
                f"(--generations={generations}): res a fer."
            )
            return

        print(
            f"Reprenent a la generació {start_generation}/{generations} "
            f"(piscina amb {len(pool)} entrades, pas {step:.4f})."
        )

        for generation in range(start_generation, generations + 1):
            t0 = time.monotonic()
            base_seed = seed * 1_000_003 + generation * 7_919

            result = run_generation(
                pool,
                start=pool[generation - 1],
                step=step,
                rng=search_rng,
                inner_iterations=inner_iterations,
                games_per_evaluation=games_per_evaluation,
                dummy_fraction=dummy_fraction,
                target_score=target_score,
                executor=executor,
                base_seed=base_seed,
            )
            pool.append(result.champion)
            save_generation(pool_dir, generation, result.champion)
            step = result.step
            cumulative_games += result.games_played

            row, cumulative_games = _leaderboard_row_for(
                pool,
                generation,
                elo_table,
                cumulative_games,
                games=leaderboard_games,
                seed=seed + generation,
                target_score=target_score,
                executor=executor,
                rng=search_rng,
                step=step,
            )
            write_leaderboard_row(leaderboard_path, row)
            elo_table[generation] = row.elo
            save_manifest(
                manifest_path,
                Manifest(
                    seed=seed,
                    target_score=target_score,
                    dummy_fraction=dummy_fraction,
                    step=step,
                    cumulative_games=cumulative_games,
                ),
            )

            elapsed = time.monotonic() - t0
            times.append(elapsed)
            if len(times) > 20:
                times.pop(0)
            avg = sum(times) / len(times)
            eta = avg * (generations - generation)

            print(
                f"[gen {generation:>5}/{generations}] {elapsed:6.1f}s "
                f"(mitjana {avg:6.1f}s, ETA {_format_duration(eta)}) | "
                f"partides acumulades: {cumulative_games:,} | pas: {step:.4f} "
                f"(exit {result.successes}/{result.attempts}) | "
                f"vs dummy: {row.win_rate_vs_dummy:5.1%} | "
                f"vs gen0: {row.win_rate_vs_heuristic_prior:5.1%} | "
                f"vs anterior: {row.win_rate_vs_prev_generation:5.1%} | elo: {row.elo:7.1f}",
                flush=True,
            )

            if report_every and generation % report_every == 0:
                _print_leaderboard(pool_dir)

    print(f"Fet: {generations} generacions a {pool_dir}.")


def promote(pool_dir: Path, out_path: Path, *, generation: int | None = None) -> Path:
    """Publica una entrada de la piscina a `out_path`.

    Per defecte, la de l'Elo més alt a la classificació; amb `generation`, aquesta exactament.
    """
    pool = load_pool(pool_dir)
    if not pool:
        msg = f"No hi ha cap piscina a {pool_dir}."
        raise ValueError(msg)

    if generation is not None:
        chosen = generation
    else:
        rows = read_leaderboard(pool_dir / "leaderboard.csv")
        if not rows:
            msg = f"No hi ha classificació a {pool_dir}: no es pot triar per Elo."
            raise ValueError(msg)
        chosen = max(rows, key=lambda row: row.elo).generation

    pool[chosen].save(out_path)
    print(f"Promoguda la generació {chosen} de {pool_dir} a {out_path}.")
    return out_path


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="truc_sim.fictitious_play",
        description="Fictitious play de debò: piscina d'oponents i millor resposta iterada.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Entrena (o reprèn) una piscina.")
    run_parser.add_argument("--pool-dir", required=True, type=Path)
    run_parser.add_argument("--generations", type=int, required=True)
    run_parser.add_argument("--inner-iterations", type=int, default=40)
    run_parser.add_argument("--games-per-evaluation", type=int, default=80)
    run_parser.add_argument("--leaderboard-games", type=int, default=150)
    run_parser.add_argument("--workers", type=int, default=1)
    run_parser.add_argument("--target-score", type=int, default=DEFAULT_TARGET_SCORE)
    run_parser.add_argument("--seed", type=int, default=1)
    run_parser.add_argument("--dummy-fraction", type=float, default=0.15)
    run_parser.add_argument("--report-every", type=int, default=10)

    leaderboard_parser = subparsers.add_parser(
        "leaderboard", help="Mostra la classificació actual."
    )
    leaderboard_parser.add_argument("--pool-dir", required=True, type=Path)

    promote_parser = subparsers.add_parser(
        "promote", help="Publica la millor entrada de la piscina."
    )
    promote_parser.add_argument("--pool-dir", required=True, type=Path)
    promote_parser.add_argument("--out", required=True, type=Path)
    promote_parser.add_argument("--generation", type=int, default=None)

    args = parser.parse_args(argv)

    if args.command == "run":
        run(
            args.pool_dir,
            generations=args.generations,
            inner_iterations=args.inner_iterations,
            games_per_evaluation=args.games_per_evaluation,
            leaderboard_games=args.leaderboard_games,
            workers=args.workers,
            target_score=args.target_score,
            seed=args.seed,
            dummy_fraction=args.dummy_fraction,
            report_every=args.report_every,
        )
        return 0
    if args.command == "leaderboard":
        _print_leaderboard(args.pool_dir)
        return 0
    if args.command == "promote":
        promote(args.pool_dir, args.out, generation=args.generation)
        return 0
    return 1  # pragma: no cover - argparse ja només accepta les subcomandes definides


if __name__ == "__main__":
    raise SystemExit(main())
