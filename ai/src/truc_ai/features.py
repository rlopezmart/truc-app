"""Característiques d'`AgentView`, per a la política paramètrica (§3-D).

Totes surten d'`AgentView` en microsegons: cap necessita `GameState` ni cap
accés que un humà no tingui (invariant 3 de `CLAUDE.md`). Dues es calculen
sobre les cartes **repartides originalment**, no les que queden a la mà
(`holding` minva en jugar-ne): `_original_holding()` les reconstrueix a
partir de `holding` més les que aquest seient ja ha jugat, visibles a
`current_trick`/`tricks` — informació pública, no cal `dealt`.
"""

from typing import Final

from truc_ai.base import AgentView
from truc_ai.tables.double_dummy import Triple, marginal_win_probability
from truc_ai.tables.envit_equity import envit_win_probability
from truc_engine.betting import TRUC_LADDER
from truc_engine.cards import Card
from truc_engine.hierarchy import HIERARCHY, strength

FEATURE_NAMES: Final[tuple[str, ...]] = (
    "envit_value",
    "envit_win_probability",
    "best_card_strength",
    "second_card_strength",
    "double_dummy_win_probability",
    "unseen_stronger_cards",
    "my_falta",
    "opponent_falta",
    "points_in_play",
    "tricks_won",
    "tricks_tied",
    "truc_level",
    "relative_score",
    "bias",
)
"""Els noms de les característiques, en l'ordre que fa servir `extract_features()`.

`"bias"` sempre val `1.0`: és el terme independent del logit lineal, no una
característica de debò, però viure a la mateixa tupla estalvia que
`policy.py` l'hagi de tractar a part."""

NUM_FEATURES: Final[int] = len(FEATURE_NAMES)


def _original_holding(view: AgentView) -> tuple[Card, Card, Card]:
    """Les 3 cartes que aquest seient ha rebut aquesta mà, encara n'hagi jugat.

    `holding` minva en jugar cartes, però les que ja s'han jugat són
    públiques —damunt la taula, a `current_trick` o a `tricks`— així que es
    poden recuperar sense cap accés privilegiat.
    """
    played_by_me = [
        played.card for trick in view.tricks for played in trick.played if played.seat == view.seat
    ]
    played_by_me += [played.card for played in view.current_trick if played.seat == view.seat]
    cards = (*view.holding, *played_by_me)
    if len(cards) != 3:  # pragma: no cover - invariant: sempre s'han repartit 3 cartes
        msg = f"El seient {view.seat} hauria de tenir 3 cartes repartides, en té {len(cards)}."
        raise RuntimeError(msg)
    a, b, c = cards
    return (a, b, c)


def _cards_stronger_than(position: int) -> int:
    """Quantes cartes de la baralla ocupen una posició més forta que `position`."""
    return sum(len(group) for group in HIERARCHY[: position - 1])


def _unseen_stronger_cards(view: AgentView, original_holding: tuple[Card, Card, Card]) -> float:
    """Fracció de les cartes més fortes que la meva millor que encara no s'han vist.

    «Vist» vol dir a la meva pròpia mà original o damunt la taula (bassa en
    curs o ja resoltes): mai les cartes que l'oponent encara té a la mà.
    """
    best_position = min(strength(card) for card in original_holding)
    total_stronger = _cards_stronger_than(best_position)
    if total_stronger == 0:
        return 0.0

    seen = set(original_holding)
    seen.update(played.card for trick in view.tricks for played in trick.played)
    seen.update(played.card for played in view.current_trick)
    seen_stronger = sum(1 for card in seen if strength(card) < best_position)
    return (total_stronger - seen_stronger) / total_stronger


def extract_features(view: AgentView) -> tuple[float, ...]:
    """Les característiques de `view`, en l'ordre de `FEATURE_NAMES`."""
    original_holding = _original_holding(view)
    strengths = sorted(strength(card) for card in original_holding)
    best_strength, second_strength = strengths[0], strengths[1]

    is_hand_leader = view.hand_leader == view.seat
    opponent_seat = 1 - view.seat

    triple: Triple = (strengths[0], strengths[1], strengths[2])

    truc_value = view.pending_truc_value if view.pending_truc_value is not None else view.truc_value
    envit_value = (
        view.pending_envit_value if view.pending_envit_value is not None else view.envit_value
    )

    tricks_won = sum(1 for trick in view.tricks if trick.winner == view.seat)
    tricks_tied = sum(1 for trick in view.tricks if trick.winner is None)

    return (
        view.your_envit.value / 35.0,
        envit_win_probability(view.your_envit.value, as_hand_leader=is_hand_leader),
        (16 - best_strength) / 15.0,
        (16 - second_strength) / 15.0,
        marginal_win_probability(triple, mine_is_hand_leader=is_hand_leader),
        _unseen_stronger_cards(view, original_holding),
        (view.target_score - view.scores[view.seat]) / view.target_score,
        (view.target_score - view.scores[opponent_seat]) / view.target_score,
        (truc_value + envit_value) / view.target_score,
        tricks_won / 3.0,
        tricks_tied / 3.0,
        TRUC_LADDER.index(view.truc_level) / (len(TRUC_LADDER) - 1),
        (view.scores[view.seat] - view.scores[opponent_seat]) / view.target_score,
        1.0,
    )
