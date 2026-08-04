"""Taula exacta de doble mort del joc de cartes (ai/agent-approaches.md §1.2c).

Resol **exhaustivament** el subjoc de només cartes amb informació perfecta:
donades les tres cartes de cada seient (totes dues visibles, «doble mort») i
qui és la mà, qui guanya el truc jugant totes dues bandes de manera òptima.
Sense apostes: només la resolució de basses i les cinc condicions de
`truc_engine.scoring.hand_winner`.

Com que el resultat només depèn de la **força** de cada carta
(`truc_engine.hierarchy.strength`), no de quina és exactament, es canonitza
cada mà pel seu multiconjunt de forces —un **triple de força**— i es
memoritza per triple, no per carta. Els 588 triples de força diferents
(`CANONICAL_TRIPLES`) surten directament d'enumerar les C(36,3) = 7.140 mans
reals i quedar-se amb els multiconjunts de força que hi apareixen: així la
taula respecta sola quantes cartes hi ha a cada posició de la jerarquia,
sense haver-ho de raonar a mà.
"""

import json
from collections import Counter
from functools import cache
from itertools import combinations
from pathlib import Path
from typing import Final

from truc_engine.cards import DECK
from truc_engine.hierarchy import strength
from truc_engine.scoring import hand_winner

_DATA_PATH: Final[Path] = Path(__file__).parent.parent / "data" / "double_dummy.json"

Triple = tuple[int, int, int]
"""Un triple de força: les posicions a la jerarquia (1-15) de les tres
cartes d'una mà, en ordre ascendent. Canonitza la mà per al doble mort."""


def _all_triples() -> tuple[Triple, ...]:
    """Els triples de força que apareixen realment en alguna de les C(36,3)
    mans possibles, ordenats de manera estable (invariant 1 de `CLAUDE.md`)."""
    seen = {
        tuple(sorted(strength(DECK[i]) for i in combo))
        for combo in combinations(range(len(DECK)), 3)
    }
    return tuple(sorted(seen))  # type: ignore[arg-type]


CANONICAL_TRIPLES: Final[tuple[Triple, ...]] = _all_triples()
"""Els 588 triples de força possibles, ordenats. Vegeu ai/agent-approaches.md §1.1."""

_TRIPLE_INDEX: Final[dict[Triple, int]] = {
    triple: index for index, triple in enumerate(CANONICAL_TRIPLES)
}


def _remove_one(hand: tuple[int, ...], value: int) -> tuple[int, ...]:
    """`hand` sense una ocurrència de `value` (la primera que hi surti)."""
    index = hand.index(value)
    return hand[:index] + hand[index + 1 :]


@cache
def _play_out(
    mine: tuple[int, ...],
    theirs: tuple[int, ...],
    current: int | None,
    results: tuple[int | None, ...],
    hand_leader: int,
    leader: int,
) -> bool:
    """Si el seient `0` («mine») guanya el truc, jugant totes dues bandes de
    manera òptima des d'aquest punt (informació perfecta, sense apostes).

    `current` és la força que ja ha jugat `leader` en la bassa en curs, o
    `None` si encara no ha jugat ningú. `results` són els guanyadors (`0`,
    `1` o `None` si empat) de les basses ja tancades. Memoritzat: amb només 3
    cartes per banda l'arbre és petit, però els mateixos estats es repeteixen
    moltíssim entre els 588 x 588 x 2 triples de nivell superior.
    """
    if not mine and not theirs:
        winner = hand_winner(results, hand_leader)
        assert winner is not None  # pragma: no cover - invariant de hand_winner
        return winner == 0

    to_act = leader if current is None else 1 - leader
    hand = mine if to_act == 0 else theirs

    outcomes = []
    for value in set(hand):
        remaining = _remove_one(hand, value)
        new_mine = remaining if to_act == 0 else mine
        new_theirs = remaining if to_act == 1 else theirs

        if current is None:
            outcomes.append(_play_out(new_mine, new_theirs, value, results, hand_leader, leader))
            continue

        follower = 1 - leader
        if to_act == leader:  # pragma: no cover - invariant: qui respon mai és `leader`
            msg = "Qui respon una bassa mai pot ser qui l'ha oberta."
            raise RuntimeError(msg)
        leader_strength, follower_strength = current, value
        if leader_strength < follower_strength:
            trick_winner: int | None = leader
        elif follower_strength < leader_strength:
            trick_winner = follower
        else:
            trick_winner = None
        next_leader = trick_winner if trick_winner is not None else leader
        outcomes.append(
            _play_out(
                new_mine, new_theirs, None, (*results, trick_winner), hand_leader, next_leader
            )
        )

    return max(outcomes) if to_act == 0 else min(outcomes)


def compute_double_dummy_table() -> dict[tuple[Triple, Triple, int], bool]:
    """Resol els 588 x 588 x 2 parells (triple propi, triple rival, qui és la mà).

    `True` vol dir que el triple propi (`mine`) guanya el truc. La solució és
    determinista i simètrica: intercanviar els triples i qui és la mà nega el
    resultat (`test_double_dummy.py` ho comprova).
    """
    table: dict[tuple[Triple, Triple, int], bool] = {}
    for mine in CANONICAL_TRIPLES:
        for theirs in CANONICAL_TRIPLES:
            for hand_leader in (0, 1):
                table[(mine, theirs, hand_leader)] = _play_out(
                    mine, theirs, None, (), hand_leader, hand_leader
                )
    return table


def build(path: Path = _DATA_PATH) -> Path:
    """Calcula la taula i l'escriu a `path`: un bit per estat, empaquetat. Retorna `path`.

    L'ordre és `CANONICAL_TRIPLES` (mine), `CANONICAL_TRIPLES` (theirs) i
    `(0, 1)` (qui és la mà), el mateix que fa servir `_index_of()` en
    carregar-la: cal que coincideixin.
    """
    table = compute_double_dummy_table()
    num_triples = len(CANONICAL_TRIPLES)
    total_bits = num_triples * num_triples * 2
    packed = bytearray((total_bits + 7) // 8)

    for (mine, theirs, hand_leader), wins in table.items():
        if not wins:
            continue
        bit = _index_of(mine, theirs, hand_leader, num_triples)
        packed[bit // 8] |= 1 << (bit % 8)

    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "num_triples": num_triples,
        "triples": [list(t) for t in CANONICAL_TRIPLES],
        "bits": packed.hex(),
    }
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path


def _index_of(mine: Triple, theirs: Triple, hand_leader: int, num_triples: int) -> int:
    return (_TRIPLE_INDEX[mine] * num_triples + _TRIPLE_INDEX[theirs]) * 2 + hand_leader


_loaded_bits: bytes | None = None
_loaded_triple_index: dict[Triple, int] | None = None
_loaded_num_triples: int | None = None


def _load() -> tuple[bytes, dict[Triple, int], int]:
    global _loaded_bits, _loaded_triple_index, _loaded_num_triples
    if _loaded_bits is None or _loaded_triple_index is None or _loaded_num_triples is None:
        payload = json.loads(_DATA_PATH.read_text())
        _loaded_num_triples = payload["num_triples"]
        triples = [tuple(t) for t in payload["triples"]]
        _loaded_triple_index = {t: i for i, t in enumerate(triples)}
        _loaded_bits = bytes.fromhex(payload["bits"])
    return _loaded_bits, _loaded_triple_index, _loaded_num_triples


def double_dummy_winner(mine: Triple, theirs: Triple, *, mine_is_hand_leader: bool) -> bool:
    """Si `mine` guanya el truc contra `theirs`, jugant totes dues bandes de
    manera òptima amb informació perfecta.

    `mine`/`theirs` són triples de força (posicions 1-15 a la jerarquia, no
    cal que vinguin ordenats: es canonitzen aquí). Llegeix
    `ai/src/truc_ai/data/double_dummy.json`, generat per
    `python -m truc_ai.tables.build double-dummy`.
    """
    bits, triple_index, num_triples = _load()
    a, b, c = sorted(mine)
    mine_sorted: Triple = (a, b, c)
    d, e, f = sorted(theirs)
    theirs_sorted: Triple = (d, e, f)
    hand_leader = 0 if mine_is_hand_leader else 1
    bit = (triple_index[mine_sorted] * num_triples + triple_index[theirs_sorted]) * 2 + hand_leader
    return bool(bits[bit // 8] & (1 << (bit % 8)))


def _triple_frequencies() -> dict[Triple, int]:
    """Quantes de les C(36,3) mans reals tenen cada triple de força."""
    counts: Counter[Triple] = Counter()
    for combo in combinations(range(len(DECK)), 3):
        a, b, c = sorted(strength(DECK[i]) for i in combo)
        counts[(a, b, c)] += 1
    return dict(counts)


_TRIPLE_FREQUENCY: Final[dict[Triple, int]] = _triple_frequencies()


@cache
def marginal_win_probability(mine: Triple, *, mine_is_hand_leader: bool) -> float:
    """Probabilitat de guanyar el truc amb `mine`, contra un rival **uniforme
    sobre totes les mans possibles** (no només sobre les compatibles amb
    `mine`).

    És una **aproximació**, pensada com a característica barata per a una
    política (`ai/features.py`), no com una taula d'equitat exacta: a
    diferència d'`ai.tables.envit_equity`, no exclou les pròpies cartes del
    conjunt de mans rivals possibles (una mà rival que reutilitzés una carta
    pròpia és, estrictament, impossible). Amb només 3 de 36 cartes excloses i
    588 triples ja força agregats, el biaix que introdueix és petit i
    s'assumeix a canvi de no haver de mantenir una segona taula pesada com la
    d'envits. Memoritzada: només 588 x 2 valors possibles en total.
    """
    total = sum(_TRIPLE_FREQUENCY.values())
    wins = sum(
        count
        for theirs, count in _TRIPLE_FREQUENCY.items()
        if double_dummy_winner(mine, theirs, mine_is_hand_leader=mine_is_hand_leader)
    )
    return wins / total
