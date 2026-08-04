"""Taula exacta d'equitat d'envits (ai/agent-approaches.md §1.3).

Per als 22 valors d'envit possibles i les dues situacions (ser mà o no),
la probabilitat de guanyar l'envit contra un rival amb una mà uniforme
entre les que resten. Calculada **exhaustivament** sobre les
C(36,3)·C(33,3) = 38.955.840 combinacions de repartiment possibles, no
per mostreig (Monte Carlo).

L'algorisme evita enumerar totes les mans de l'oponent per a cadascuna de
les C(36,3) = 7.140 mans pròpies possibles (séria l'ordre dels 32 milions
de parells): en lloc d'això tabula el valor d'envit de les 7.140 mans un
sol cop i, per a cada una, calcula la distribució de valors de l'oponent
**per complement** —el total menys les mans que comparteixen alguna carta
amb la pròpia—, gràcies a un índex carta → mans. Resultat: segons, no
hores.
"""

import json
import math
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Final

from truc_engine.cards import DECK, Card
from truc_engine.envit import best_envit

_DATA_PATH: Final[Path] = Path(__file__).parent.parent / "data" / "envit_equity.json"

_NUM_CARDS: Final[int] = len(DECK)
_HAND_SIZE: Final[int] = 3

_ALL_HANDS: Final[tuple[tuple[int, ...], ...]] = tuple(combinations(range(_NUM_CARDS), 3))
"""Les C(36,3) = 7.140 combinacions de 3 cartes possibles, com a índexs a `DECK`."""


def _hand_value(indexes: tuple[int, ...]) -> int:
    cards: tuple[Card, ...] = tuple(DECK[i] for i in indexes)
    return best_envit(cards).value


_HAND_VALUES: Final[tuple[int, ...]] = tuple(_hand_value(hand) for hand in _ALL_HANDS)
"""El valor d'envit de cada mà de `_ALL_HANDS`, en el mateix ordre."""

_VALUE_COUNTS: Final[Counter[int]] = Counter(_HAND_VALUES)
"""Quantes de les 7.140 mans possibles tenen cada valor d'envit."""

_HANDS_BY_CARD: Final[tuple[frozenset[int], ...]] = tuple(
    frozenset(hand_index for hand_index, hand in enumerate(_ALL_HANDS) if card_index in hand)
    for card_index in range(_NUM_CARDS)
)
"""`_HANDS_BY_CARD[carta]` -> índexs a `_ALL_HANDS` de les mans que la contenen."""


def _compatible_value_counts(hand_index: int) -> Counter[int]:
    """La distribució de valors de les mans que **no** comparteixen cap carta
    amb `_ALL_HANDS[hand_index]`, calculada per complement.

    `excluded` són totes les mans que comparteixen almenys una carta —hi
    inclou la pròpia, ja que ella mateixa comparteix les seves tres cartes amb
    si mateixa— així que `_VALUE_COUNTS` menys `excluded` són exactament les
    C(33,3) = 4.495 mans compatibles com a rival.
    """
    excluded: set[int] = set()
    for card_index in _ALL_HANDS[hand_index]:
        excluded |= _HANDS_BY_CARD[card_index]
    excluded_counts = Counter(_HAND_VALUES[index] for index in excluded)
    return Counter(
        {value: count - excluded_counts.get(value, 0) for value, count in _VALUE_COUNTS.items()}
    )


def compute_envit_equity_table() -> dict[int, tuple[float, float]]:
    """Calcula la taula sencera: `valor -> (P(guanyar essent mà), P(guanyar sense ser-ho))`.

    Per a cada un dels 22 valors d'envit possibles, la probabilitat de
    guanyar-lo és la mitjana —sobre totes les mans reals que fan aquest
    valor— de guanyar contra un rival uniforme entre les mans compatibles.
    Els empats de valor els guanya qui és la mà (`_settle_envit()` a
    `engine/rules.py`: `allow_tie` és cert exactament quan qui respon és la
    mà), per això calen dues probabilitats, no una.
    """
    wins_as_leader: Counter[int] = Counter()
    wins_as_non_leader: Counter[int] = Counter()
    hand_count: Counter[int] = Counter()

    for hand_index, value in enumerate(_HAND_VALUES):
        compatible = _compatible_value_counts(hand_index)
        lower = sum(count for other_value, count in compatible.items() if other_value < value)
        tied = compatible.get(value, 0)

        wins_as_leader[value] += lower + tied
        wins_as_non_leader[value] += lower
        hand_count[value] += 1

    # C(33, 3) = 5.456: les mans que es poden repartir amb les 33 cartes que
    # queden un cop tretes les 3 pròpies. Comprovat contra `sum(compatible)`
    # a les proves.
    total_compatible = math.comb(_NUM_CARDS - _HAND_SIZE, _HAND_SIZE)
    return {
        value: (
            wins_as_leader[value] / (hand_count[value] * total_compatible),
            wins_as_non_leader[value] / (hand_count[value] * total_compatible),
        )
        for value in sorted(hand_count)
    }


def value_frequencies() -> dict[int, float]:
    """`P(tenir aquest valor)` per als 22 valors possibles, sobre les 7.140 mans."""
    return {value: count / len(_ALL_HANDS) for value, count in sorted(_VALUE_COUNTS.items())}


def build(path: Path = _DATA_PATH) -> Path:
    """Calcula la taula i l'escriu a `path` en JSON, ordenada i llegible. Retorna `path`."""
    equity = compute_envit_equity_table()
    frequency = value_frequencies()
    payload = {
        "envit_win_probability": {
            str(value): {"as_hand_leader": leader_p, "otherwise": other_p}
            for value, (leader_p, other_p) in equity.items()
        },
        "value_frequency": {str(value): freq for value, freq in frequency.items()},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return path


_loaded: dict[int, tuple[float, float]] | None = None
_loaded_frequency: dict[int, float] | None = None


def _load() -> tuple[dict[int, tuple[float, float]], dict[int, float]]:
    global _loaded, _loaded_frequency
    if _loaded is None or _loaded_frequency is None:
        with _DATA_PATH.open() as handle:
            payload = json.load(handle)
        _loaded = {
            int(value): (entry["as_hand_leader"], entry["otherwise"])
            for value, entry in payload["envit_win_probability"].items()
        }
        _loaded_frequency = {int(value): freq for value, freq in payload["value_frequency"].items()}
    return _loaded, _loaded_frequency


def envit_win_probability(value: int, *, as_hand_leader: bool) -> float:
    """La probabilitat exacta de guanyar l'envit tenint `value`.

    Llegeix `ai/src/truc_ai/data/envit_equity.json`, generat per
    `python -m truc_ai.tables.build envit`. Llança `KeyError` si `value` no
    és un dels 22 valors possibles.
    """
    table, _ = _load()
    leader_p, other_p = table[value]
    return leader_p if as_hand_leader else other_p


def envit_value_frequency(value: int) -> float:
    """`P(tenir aquest valor)` en una mà repartida a l'atzar."""
    _, frequency = _load()
    return frequency[value]
