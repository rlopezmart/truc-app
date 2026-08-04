"""L'estat d'una partida.

`GameState` és **immutable** (invariant 5 de `CLAUDE.md`): `apply_action()`
retorna sempre un estat nou i no toca mai el que rep.

L'estat no sap res dels jugadors més enllà del seient que ocupen. Els noms, les
connexions i els temporitzadors són cosa del `referee`.
"""

from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.cards import Card

type Seat = int
"""Seient a la taula. En 1 contra 1, `0` o `1`."""

NUM_SEATS: Final[int] = 2
"""Seients a la taula. La fita 1 només implementa la modalitat 1 contra 1."""

CARDS_PER_HAND: Final[int] = 3
"""Cartes que es reparteixen a cada jugador al començament de cada mà."""

TRICKS_PER_HAND: Final[int] = 3
"""Basses com a màxim per mà. Poden ser menys si la mà es decideix abans."""

DEFAULT_TARGET_SCORE: Final[int] = 24
"""Puntuació objectiu per defecte. Les partides són configurables."""


def opponent(seat: Seat) -> Seat:
    """El seient contrari. Només té sentit en 1 contra 1."""
    return 1 - seat


class Phase(StrEnum):
    """En quin punt del cicle és la partida."""

    PLAYING = "playing"
    """S'estan jugant les basses d'una mà. Es pot jugar carta o pujar l'aposta."""

    TRUC_BETTING = "truc_betting"
    """Algú ha pujat el truc i l'altre ha de respondre: veure, no veure o pujar."""

    ENVIT_BETTING = "envit_betting"
    """Algú ha envidat i l'altre ha de respondre: veure, no veure o pujar.

    Es pot arribar aquí des de `PLAYING` o des de `TRUC_BETTING` (l'excepció
    d'envidar abans de respondre al primer *Truc* de la mà): vegeu
    `_envit_window_open()` a `rules.py`."""

    HAND_OVER = "hand_over"
    """La mà s'ha resolt i s'han sumat els punts. Cal repartir-ne una altra."""

    GAME_OVER = "game_over"
    """Algú ha arribat a la puntuació objectiu. La partida s'ha acabat."""


ACTIVE_PHASES: Final[frozenset[Phase]] = frozenset(
    {Phase.PLAYING, Phase.TRUC_BETTING, Phase.ENVIT_BETTING}
)
"""Fases amb accions legals: qui té el torn juga carta o puja, o respon a una pujada."""


class PlayedCard(BaseModel):
    """Una carta damunt la taula, i qui l'hi ha posada."""

    model_config = ConfigDict(frozen=True)

    seat: Seat
    card: Card


class Trick(BaseModel):
    """Una bassa ja resolta."""

    model_config = ConfigDict(frozen=True)

    played: tuple[PlayedCard, ...]
    """Les cartes jugades, en ordre de joc. La primera és la de qui comença."""

    winner: Seat | None
    """Qui ha guanyat la bassa, o `None` si ha acabat en empat."""


class EnvitShowdown(BaseModel):
    """Qui ha mostrat què al recompte dels envits, i qui ha guanyat.

    Només existeix quan la ronda d'envits s'ha **acceptat**: si es rebutja no
    hi ha recompte, ningú ensenya res (vegeu «El tancament de la mà» a
    docs/game-rules.md). L'obridor sempre mostra la seva millor parella; el
    rival només mostra si guanya, i mostra la parella de valor mínim que li
    basta, no la seva millor.
    """

    model_config = ConfigDict(frozen=True)

    opener: Seat
    opener_pair: tuple[Card, ...]
    """Una carta si la millor parella de l'obridor no lliga, dues si lliga."""
    opener_value: int

    responder_pair: tuple[Card, ...] | None
    """`None` si l'obridor guanya: el rival no ensenya res quan perd."""

    responder_value: int | None

    winner: Seat


class GameState(BaseModel):
    """Estat complet i autoritatiu d'una partida.

    Conté informació oculta (les cartes de tothom). El que arriba a un client
    no és mai això, sinó la projecció censurada que en fa
    `referee/projection.py` (invariant 4).
    """

    model_config = ConfigDict(frozen=True)

    target_score: int
    """Punts necessaris per guanyar la partida."""

    scores: tuple[int, int]
    """Punts de cada seient, indexats per seient."""

    hand_number: int
    """Quantes mans s'han repartit, comptant la que s'està jugant. Comença a 1."""

    hand_leader: Seat
    """Qui ha començat la primera bassa d'aquesta mà.

    Va rotant a cada mà. Cal recordar-lo tota la mà perquè és qui se l'endú si
    les tres basses acaben en empat.
    """

    leader: Seat
    """Qui comença la bassa en curs. Un empat no fa canviar mai qui comença."""

    to_act: Seat
    """Qui ha de jugar ara."""

    holdings: tuple[tuple[Card, ...], tuple[Card, ...]]
    """Les cartes que li queden a cada seient. **Informació oculta.**"""

    dealt: tuple[tuple[Card, ...], tuple[Card, ...]]
    """Les 3 cartes que ha rebut cada seient en repartir aquesta mà. **Informació
    oculta.** A diferència de `holdings`, no minva en jugar cartes: calen senceres
    per calcular els envits fins i tot quan ja s'ha jugat alguna, i per al recompte
    final quan `holdings` ja és buit."""

    current_trick: tuple[PlayedCard, ...]
    """Cartes de la bassa en curs, en ordre de joc. Buida si encara no n'hi ha cap."""

    tricks: tuple[Trick, ...]
    """Les basses ja resoltes d'aquesta mà, en ordre."""

    phase: Phase

    truc_winner: Seat | None = None
    """Qui ha guanyat el truc de l'última mà resolta. `None` mentre se n'està jugant una."""

    game_winner: Seat | None = None
    """Qui ha guanyat la partida. `None` si encara no s'ha acabat."""

    truc_level: TrucLevel = TrucLevel.NONE
    """El graó **acceptat** de l'escala del truc. És el que es paga si la mà es
    decideix jugant les basses, no cantant."""

    pending_truc: TrucLevel | None = None
    """El graó proposat i encara sense resposta. Només ple a `Phase.TRUC_BETTING`."""

    truc_opener: Seat | None = None
    """Qui ha obert la ronda de truc en curs. Recupera el torn quan s'accepta.

    Només ple a `Phase.TRUC_BETTING`."""

    last_truc_raiser: Seat | None = None
    """Qui ha pujat el truc l'últim, a tota la mà (no només a la ronda en curs).

    No pot tornar a pujar fins que l'altre ho faci."""

    truc_points: int | None = None
    """Els punts de truc realment atorgats al tancar la mà. `None` mentre es
    juga. `0` si els envits ja han fet guanyar la partida abans d'arribar-hi."""

    envit_level: EnvitLevel = EnvitLevel.NONE
    """El graó dels envits que es pagaria ara mateix si es rebutgés la pujada
    pendent (o l'acceptat, un cop resolta la ronda). Es actualitza a cada
    pujada, no només en acceptar: vegeu `_raise_envit()` a `rules.py`."""

    pending_envit: EnvitLevel | None = None
    """El graó d'envit proposat i encara sense resposta. Només ple a
    `Phase.ENVIT_BETTING`."""

    envit_opener: Seat | None = None
    """Qui ha obert la ronda d'envits d'aquesta mà. **Persisteix tota la mà**, fins
    i tot un cop acceptada la ronda: és qui recupera el torn en acceptar o rebutjar,
    qui mostra primer al recompte, i el senyal que la ronda ja s'ha jugat i és
    definitiva (game-rules.md: «cap jugador torna a tenir paraula»)."""

    envit_declined_by: Seat | None = None
    """Qui ha rebutjat l'envit, o `None` si no s'ha rebutjat cap. A diferència del
    truc, rebutjar un envit no acaba la mà: els punts es paguen al tancament."""

    envit_winner: Seat | None = None
    """Qui s'emporta els punts dels envits d'aquesta mà. `None` si no s'hi ha
    envidat, o mentre encara s'està jugant."""

    envit_points: int | None = None
    """Els punts d'envits realment atorgats al tancar la mà. `None` mentre es
    juga o si no s'hi ha envidat."""

    envit_showdown: EnvitShowdown | None = None
    """Què s'ha ensenyat al recompte dels envits. `None` si no s'hi ha envidat,
    si l'envit s'ha rebutjat (no hi ha recompte), o mentre es juga."""
