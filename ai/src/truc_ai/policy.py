"""Política paramètrica compacta, calibrada per millor resposta (§3-D).

Un logit lineal per **categoria** d'acció (jugar la carta k-èsima per força
entre les que queden, pujar el truc a un graó, veure, no veure, pujar
l'envit a un graó), sobre les característiques d'`ai/features.py`, amb
**softmax** sobre les accions legals. Deliberadament estocàstica: amb
llindars durs la política és determinista i trivialment explotable —un
oponent que t'observi unes quantes mans en dedueix el llindar i hi juga
perfectament per sempre. Amb softmax, la freqüència de *bluff* és un
paràmetre més i s'aprèn en calibrar, no s'imposa.
"""

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from random import Random
from typing import Final

from truc_ai.base import AgentView
from truc_ai.features import FEATURE_NAMES, NUM_FEATURES, extract_features
from truc_engine.actions import (
    AcceptEnvit,
    AcceptTruc,
    Action,
    DeclineEnvit,
    DeclineTruc,
    PlayCard,
    RaiseEnvit,
    RaiseTruc,
)
from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.hierarchy import strength

_PLAY_CATEGORIES: Final[tuple[str, ...]] = ("play_rank_0", "play_rank_1", "play_rank_2")
"""Jugar la carta més forta, la del mig o la més fluixa **entre les que
queden a la mà ara mateix** (no la posició a la jerarquia sencera: `holding`
ja ha minvat les que s'han jugat)."""

_TRUC_CATEGORIES: Final[Mapping[TrucLevel, str]] = {
    TrucLevel.TRUC: "raise_truc_truc",
    TrucLevel.RETRUC: "raise_truc_retruc",
    TrucLevel.VAL_NOU: "raise_truc_val_nou",
    TrucLevel.VAL_TOT: "raise_truc_val_tot",
}

_ENVIT_CATEGORIES: Final[Mapping[EnvitLevel, str]] = {
    EnvitLevel.ENVIT: "raise_envit_envit",
    EnvitLevel.JO_ENVIT: "raise_envit_jo_envit",
    EnvitLevel.DOS_MES: "raise_envit_dos_mes",
    EnvitLevel.LA_FALTA: "raise_envit_la_falta",
}

ACTION_CATEGORIES: Final[tuple[str, ...]] = (
    *_PLAY_CATEGORIES,
    *_TRUC_CATEGORIES.values(),
    "accept_truc",
    "decline_truc",
    *_ENVIT_CATEGORIES.values(),
    "accept_envit",
    "decline_envit",
)
"""Totes les categories d'acció que pot puntuar la política."""


def category_of(action: Action, view: AgentView) -> str:
    """A quina categoria pertany `action`, en el context de `view`."""
    match action:
        case PlayCard(card=card):
            order = sorted(view.holding, key=strength)
            return _PLAY_CATEGORIES[order.index(card)]
        case RaiseTruc(level=level):
            return _TRUC_CATEGORIES[level]
        case AcceptTruc():
            return "accept_truc"
        case DeclineTruc():
            return "decline_truc"
        case RaiseEnvit(level=level):
            return _ENVIT_CATEGORIES[level]
        case AcceptEnvit():
            return "accept_envit"
        case DeclineEnvit():  # pragma: no branch - unió exhaustiva
            return "decline_envit"


@dataclass(frozen=True)
class PolicyParams:
    """Un vector de pesos (mateixa mida que `features.FEATURE_NAMES`) per
    categoria d'acció. `weights[categoria][-1]` és el biaix, perquè l'última
    característica de `extract_features()` sempre val `1.0`."""

    weights: Mapping[str, tuple[float, ...]]

    def logit(self, category: str, features: tuple[float, ...]) -> float:
        """El logit d'aquesta categoria per a aquestes característiques.

        `0.0` si la categoria no té pesos propis (no hauria de passar amb
        `default()`, que en dona a totes, però es tolera per robustesa)."""
        row = self.weights.get(category)
        if row is None:
            return 0.0
        return sum(w * f for w, f in zip(row, features, strict=True))

    def to_json(self) -> str:
        return json.dumps({k: list(v) for k, v in self.weights.items()}, indent=2, sort_keys=True)

    @staticmethod
    def from_json(text: str) -> "PolicyParams":
        raw: dict[str, list[float]] = json.loads(text)
        return PolicyParams(weights={k: tuple(v) for k, v in raw.items()})

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json() + "\n")

    @staticmethod
    def load(path: Path) -> "PolicyParams":
        return PolicyParams.from_json(path.read_text())


def default_params() -> PolicyParams:
    """Tots els pesos a zero: cada categoria és equiprobable, com `RandomAgent`.

    El punt de partida «sense cap coneixement», útil per mesurar quant aporta
    qualsevol altra cosa per comparació. **No** és el punt de partida que fa
    servir `sim.calibrate`: una cerca local pura des de zero no convergeix en
    un temps raonable (vegeu `heuristic_prior()`)."""
    zeros = tuple(0.0 for _ in range(NUM_FEATURES))
    return PolicyParams(weights=dict.fromkeys(ACTION_CATEGORIES, zeros))


def _weights_for(**by_feature: float) -> tuple[float, ...]:
    """Un vector de pesos amb només algunes característiques a un valor concret."""
    values = [0.0] * NUM_FEATURES
    for name, value in by_feature.items():
        values[FEATURE_NAMES.index(name)] = value
    return tuple(values)


def heuristic_prior() -> PolicyParams:
    """Un punt de partida interpretable, triat a mà: exactament la primera idea
    de §3-D d'ai/agent-approaches.md («característiques de probabilitat +
    llindars»), abans de calibrar-ne els coeficients exactes contra dades de
    debò. La cerca local de `sim.calibrate()` hi parteix perquè, des de tots
    els pesos a zero (`default_params()`), no convergeix en un temps
    raonable —el senyal de les característiques hi és (una política amb
    aquests mateixos signes ja guanya ~62% contra `dummy` sense cap
    calibratge), però trobar-lo per pujada de turó pura des de zero
    demanaria moltes més iteracions de les que val la pena pagar aquí.

    Cada pes és un senyal de sentit comú, no un número calibrat: juga la
    carta forta quan convé, veu les apostes quan l'equitat exacta hi és
    favorable, en canta quan ho és per a l'oponent."""
    return PolicyParams(
        weights={
            "play_rank_0": _weights_for(best_card_strength=3.0),
            "play_rank_1": _weights_for(),
            "play_rank_2": _weights_for(best_card_strength=-2.0),
            "accept_truc": _weights_for(double_dummy_win_probability=4.0),
            "decline_truc": _weights_for(double_dummy_win_probability=-4.0),
            "raise_truc_truc": _weights_for(double_dummy_win_probability=3.0),
            "raise_truc_retruc": _weights_for(double_dummy_win_probability=3.0),
            "raise_truc_val_nou": _weights_for(double_dummy_win_probability=3.0),
            "raise_truc_val_tot": _weights_for(double_dummy_win_probability=3.0),
            "accept_envit": _weights_for(envit_win_probability=4.0),
            "decline_envit": _weights_for(envit_win_probability=-4.0),
            "raise_envit_envit": _weights_for(envit_win_probability=3.0),
            "raise_envit_jo_envit": _weights_for(envit_win_probability=3.0),
            "raise_envit_dos_mes": _weights_for(envit_win_probability=3.0),
            "raise_envit_la_falta": _weights_for(envit_win_probability=3.0),
        }
    )


def action_probabilities(
    params: PolicyParams, view: AgentView, *, temperature: float = 1.0
) -> dict[Action, float]:
    """La distribució de probabilitat softmax sobre `view.legal_actions`.

    `temperature` ha de ser positiva: a més temperatura, més a prop de la
    uniforme (la palanca de dificultat, invariant 3b de `CLAUDE.md` — mai
    informació extra, sempre soroll)."""
    if temperature <= 0:
        msg = f"La temperatura ha de ser positiva, i és {temperature}."
        raise ValueError(msg)

    features = extract_features(view)
    logits = [
        params.logit(category_of(action, view), features) / temperature
        for action in view.legal_actions
    ]
    top = max(logits)
    weights = [math.exp(logit - top) for logit in logits]
    total = sum(weights)
    return dict(zip(view.legal_actions, (w / total for w in weights), strict=True))


def sample_action(
    params: PolicyParams, view: AgentView, rng: Random, *, temperature: float = 1.0
) -> Action:
    """Tria una acció d'entre `view.legal_actions`, mostrejant la softmax."""
    probabilities = action_probabilities(params, view, temperature=temperature)
    actions = list(probabilities.keys())
    weights = list(probabilities.values())
    return rng.choices(actions, weights=weights, k=1)[0]
