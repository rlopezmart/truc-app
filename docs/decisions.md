# Decisions d'arquitectura

Una entrada per decisió: què es va decidir, per què, i què s'hi va renunciar. Serveix per no rediscutir el mateix d'aquí a sis mesos.

---

## 001 — Monorepo en lloc de múltiples repositoris

**Decisió:** un sol repositori amb paquets separats.

**Per què:** un sol desenvolupador. Separar en repositoris obliga a versionar i coordinar desplegaments entre components que canvien alhora. La separació de responsabilitats s'aconsegueix amb fronteres de paquet, no de repositori.

**Quan revisar-ho:** si entra més gent, si s'obre la plataforma a agents de tercers, o si algun component passa a tenir una cadència de release pròpia.

---

## 002 — L'IA és un client, no un servei privilegiat

**Decisió:** l'agent d'IA es connecta pel mateix protocol que un humà i rep la mateixa vista censurada.

**Per què:** si l'agent veu cartes ocultes no es pot avaluar si juga bé. A més, l'agent es converteix en la millor prova d'integració del protocol.

**Renúncia:** l'agent no pot fer cerca perfecta; ha de treballar amb determinització sobre informació parcial.

---

## 003 — `gateway` fusionat amb `referee` a l'inici

**Decisió:** no separar-los fins que el codi ho demani.

**Per què:** no hi ha cap raó d'escala ni d'equip que ho justifiqui ara.

**Quan revisar-ho:** quan la lògica de lobby i identitat sigui prou gran com per fer sorollós el fitxer de rutes del referee.

---

## 004 — La CI completa no s'executa a cada push a `develop`

**Decisió:** limitar l'execució completa del pipeline de GitHub Actions. El criteri concret és:

| Workflow | Quan s'executa | Què fa |
|---|---|---|
| `.github/workflows/quick.yml` | push a `develop` i PR cap a `develop` | `ruff check`, `ruff format --check`, `mypy` i `pytest -m "not slow"`, amb una sola versió de Python |
| `.github/workflows/ci.yml` | PR cap a `main` i execució manual | tot l'anterior amb matriu de versions, més les proves lentes i la porta de cobertura d'`engine` |

**Per què:** `develop` és el tronc de treball i s'hi integra sovint; una espera llarga a cada
push penalitza precisament el que volem fomentar, que és integrar sovint amb branques de vida
curta. Les proves cares són les simulacions de milers de partides, i no cal executar-les per
saber si un canvi puntual trenca res. `main` només rep merges per PR manual per fer una
release, així que és el punt natural per pagar el pipeline sencer.

**Renúncia:** un canvi pot viure a `develop` unes hores sense haver passat mai les proves
lentes. S'accepta: es descobrirà al PR cap a `main`, abans que arribi a una release.

**Quan revisar-ho:** si els PR cap a `main` comencen a fallar sovint per coses que la
comprovació ràpida hauria pogut detectar, o si la suite lenta baixa prou de temps com per
poder-la executar a `develop`.

---

## 005 — La porta de cobertura només s'aplica a `engine`

**Decisió:** exigir un 90% de cobertura a `engine` i cap llindar a la resta de paquets.

**Per què:** `engine` és pur i determinista, sense entrada/sortida ni estat global, així que
es pot cobrir sencer sense muntatges artificiosos. A més és on viuen les regles del joc, que
és el que realment ha de ser correcte. Un llindar global mitjanaria `engine` amb codi de
xarxa i d'interfície, i amagaria forats precisament a la part que importa.

**Renúncia:** `referee`, `ai` i `sim` poden tenir cobertura baixa sense que la CI en digui res.
Es compensa amb el fet que el simulador i l'agent d'IA són, de facto, la prova d'integració
del protocol (decisió 002).

**Quan revisar-ho:** quan `referee` tingui prou lògica pròpia com perquè valgui la pena
posar-hi un llindar propi.
