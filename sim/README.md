# `sim` — simulador

Executa milers de partides sense xarxa ni interfície, per equilibrar regles i avaluar agents.

Paquet Python: `truc_sim`.

## Per a què serveix

- Comprovar que una variant de regles no desequilibra el joc.
- Mesurar un agent nou contra l'agent aleatori de referència.
- Detectar estats impossibles o partides que no acaben.

## Posició al DAG

Importa `engine` i `ai`. És a dalt de tot: ningú l'importa.

## Executar

```bash
uv run python -m truc_sim.runner --games 1000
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

Buit. Vegeu [docs/ROADMAP.md](../docs/ROADMAP.md).
