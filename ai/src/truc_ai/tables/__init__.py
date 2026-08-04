"""Taules exactes precalculades (decisió 015 de docs/decisions.md).

Cadascuna té dos costats: un generador exhaustiu (aquest subpaquet) i un
fitxer de dades versionat a `ai/src/truc_ai/data/` que és el que de debò es
consulta en temps d'execució. `python -m truc_ai.tables.build` regenera els
fitxers; no cal córrer'l per fer servir les taules.
"""
