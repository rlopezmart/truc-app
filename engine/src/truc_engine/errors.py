"""Errors del motor."""


class IllegalActionError(Exception):
    """S'ha intentat aplicar una acció que no és a `legal_actions()`.

    `apply_action()` no torna mai un valor sentinella: o retorna un estat nou i
    vàlid, o llança aquesta excepció. Qui la rep (el `referee`) l'ha de
    convertir en un `ActionRejected` per al client, sense tocar l'estat.
    """
