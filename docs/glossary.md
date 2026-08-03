# Glossari — català del joc ↔ identificadors del codi

Taula d'equivalències canònica. **Cap terme del domini es pot introduir al codi sense passar per aquí.**

La documentació fa servir el terme català; el codi fa servir l'identificador anglès.

| Català | Identificador | Notes |
|---|---|---|
| partida | `Game` | Fins a la puntuació objectiu |
| mà | `Hand` | Repartiment de 3 cartes i les seves basses |
| basa | `Trick` | Cada una de les 3 rondes dins d'una mà |
| carta | `Card` | |
| pal | `Suit` | oros, copes, espases, bastos |
| número de la carta | `Rank` | as, tres, quatre, cinc, sis, set, deu, onze, dotze |
| baralla | `Deck` | 36 cartes: sense dosos, vuits ni nous |
| repartidor | `dealer` | |
| jugador | `Player` | |
| parella | `Team` | Només en 2 contra 2 |
| cartes que té un jugador | `holding` | **No** `hand`: `Hand` ja és el repartiment sencer |
| seient | `seat` | Posició a la taula; identifica un jugador dins d'una partida |
| jerarquia de cartes | `HIERARCHY` | Constant d'`engine`, ordenada de més forta a més fluixa |
| força d'una carta | `strength` | Posició a la jerarquia. Menys és més fort |
| empat de bassa | `tie` | Dues cartes de la mateixa posició a la jerarquia |
| guanyador de la bassa | `trick_winner` | `None` si la bassa acaba en empat |
| qui comença la bassa | `leader` | Un empat no fa canviar mai qui comença |
| estat de la partida | `GameState` | Estat complet i autoritatiu. Immutable |
| fase de la mà | `phase` | En quin punt del cicle és la partida |
| acció | `Action` | Unió discriminada. Ara mateix només `PlayCard` |
| jugar una carta | `PlayCard` | |
| accions legals | `legal_actions` | Les úniques accions que `engine` accepta en un estat |
| puntuació objectiu | `target_score` | Per defecte 24, configurable |
| truc | `truc` | Es manté el terme català: no té equivalent anglès |
| envit | `envit` | Es manté el terme català |
| cantar | `call` | |
| acceptar l'aposta | `accept` | |
| rebutjar l'aposta | `decline` | |
| pujar l'aposta | `raise_bet` | `raise` és paraula reservada |
| punts | `points` | |
| aposta | `bet` | |
| escala del truc | `BetLevel` | Ordenada de menys a més: sense aposta, truc, retruc, val nou, val tot |
| retruc | `retruc` | Es manté el terme català |
| val nou | `val_nou` | |
| joc fora / val tot | `val_tot` | Val tants punts com la `target_score` |
| valor del truc | `bet_value` | Punts que val la mà ara mateix |
| qui obre la ronda d'apostes | `bet_opener` | Qui l'ha obert; és qui juga carta quan s'accepta |
| qui ha pujat l'últim | `last_raiser` | Bloqueig d'alternança: no pot tornar a pujar fins que l'altre ho faci |
| aposta pendent de resposta | `pending_bet` | Nivell proposat, encara sense veure ni rebutjar |
| vista censurada | `PlayerView` | El que rep un client |
| agent d'IA | `Agent` | Interfície base d'un jugador automàtic |
| vista de l'agent | `AgentView` | `Protocol` estructural que `PlayerView` compleix sense que `ai` l'importi |
| triar una acció | `choose_action` | Mètode d'`Agent` |
| agent aleatori | `RandomAgent` | Tria uniformement d'entre `legal_actions`. Clau de catàleg `dummy` |
| catàleg d'agents | `AGENT_CATALOG` | Nom → constructor d'`Agent` |
| jugador humà | `human` | Valor per defecte d'un seient al `cli` |

> TODO: completar amb la terminologia dels envits quan s'especifiquin a [game-rules.md](game-rules.md).
