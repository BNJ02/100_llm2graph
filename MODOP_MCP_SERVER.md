# Mode operatoire MCP Server -- Darwin Expert

## C'est quoi un MCP Server ?

MCP (Model Context Protocol) est un standard ouvert qui permet a un LLM
(Claude, GPT, Cursor...) d'utiliser des **outils externes** de maniere
structuree. C'est comme une API, mais concu pour que le LLM sache
automatiquement quels outils existent et comment les appeler.

Notre MCP Server "Darwin Expert" donne a n'importe quel LLM la capacite de :
- Interroger la base Neo4j Darwin (fermes, equipements, mesures)
- Generer du Cypher a partir de questions en francais (via le LLM fine-tune)
- Diagnostiquer des problemes sur un site

```
[Claude Desktop / Cursor / Claude Code]
          |
          | (protocole MCP)
          v
   [MCP Server "Darwin Expert"]
          |          |
          v          v
       [Neo4j]    [vLLM fine-tune]
```

---

## Les 7 outils disponibles

| Outil | Description | Besoin de vLLM ? |
|-------|-------------|------------------|
| `query_darwin` | Question en francais → Cypher → Neo4j → reponse | Oui (jour J) |
| `execute_cypher` | Executer du Cypher brut | Non |
| `list_entity_types` | Lister les 170 types d'equipements | Non |
| `list_signal_types` | Lister les 14 types de signaux + nb mesures | Non |
| `get_equipment_measures` | Mesures d'un equipement par type de signal | Non |
| `list_farms` | Lister les 788 fermes (filtrable par technologie) | Non |
| `get_farm_measures` | Mesures observees sur une ferme (filtrable par signal) | Non |

Les 6 outils sans vLLM **fonctionnent deja**. Seul `query_darwin` attend le
modele fine-tune (jour J).

---

## Prerequis

```bash
source /srv/engie_ext/100_llm2graph/.venv/bin/activate
pip install "mcp[cli]" neo4j httpx
```

Le venv du projet a deja ces dependances installees.

---

## Lancer le serveur

### Mode stdio (pour Claude Desktop / Cursor)

```bash
cd /srv/engie_ext/100_llm2graph
python mcp_darwin_expert.py
```

Le serveur communique via stdin/stdout (protocole JSON-RPC).
Ne rien ecrire dans le terminal — c'est le client MCP qui parle.

### Mode SSE (pour acces HTTP)

```bash
python mcp_darwin_expert.py --transport sse --port 8200
```

Le serveur ecoute sur http://0.0.0.0:8200.

---

## Configurer Claude Desktop

Ajouter dans `~/.claude/claude_desktop_config.json` :

```json
{
  "mcpServers": {
    "darwin-expert": {
      "command": "incus",
      "args": [
        "exec", "engie", "--",
        "/srv/engie_ext/100_llm2graph/.venv/bin/python",
        "/srv/engie_ext/100_llm2graph/mcp_darwin_expert.py"
      ]
    }
  }
}
```

Relancer Claude Desktop. L'outil "Darwin Expert" apparait dans la liste
des outils disponibles.

---

## Tester les outils manuellement

### Avec le CLI MCP (mode interactif)

```bash
cd /srv/engie_ext/100_llm2graph
mcp dev mcp_darwin_expert.py
```

Cela ouvre une interface web locale pour tester chaque outil.

### Avec Python directement

Les outils sont des wrappers autour de Neo4j. On peut tester la couche
Neo4j sans MCP :

```python
# Tester la connexion Neo4j
from neo4j import GraphDatabase
driver = GraphDatabase.driver("bolt://192.168.80.211:7687", auth=("neo4j", "darwin2026"))
with driver.session() as s:
    r = s.run("MATCH (f:Farm) RETURN f.technology, count(f) ORDER BY count(f) DESC")
    for rec in r:
        print(rec[0], rec[1])
driver.close()
```

---

## Exemples d'utilisation (ce que le LLM voit)

### list_farms()

```
> list_farms()

tech   | n_farms | total_tags
-------+---------+-----------
WIND   | 452     | 326754
SOLAR  | 289     | 185432
HYDRO  | 28      | 21543
OTHER  | 19      | 8765

> list_farms(technology="WIND")

farm       | tech | n_tags | n_classes
-----------+------+--------+----------
WIF_CAPLA  | WIND | 720    | 40
WIF_BRCAM  | WIND | 683    | 33
...
```

### get_farm_measures(farm_name="WIF_CAPLA")

```
> get_farm_measures(farm_name="WIF_CAPLA")

Ferme WIF_CAPLA (WIND) — 720 tags, 40 classes

measure                | type         | family      | n_tags
-----------------------+--------------+-------------+-------
ActivePower            | power_active | power       | 18
WindSpeed              | wind_speed   | wind        | 18
NacelleTemperature     | temperature  | temperature | 18
GridFrequency          | frequency    | frequency   | 18
...
```

### get_farm_measures(farm_name="WIF_CAPLA", signal_type="alarm")

```
> get_farm_measures(farm_name="WIF_CAPLA", signal_type="alarm")

Ferme WIF_CAPLA (WIND) — 720 tags, 40 classes (filtre: alarm)

measure                          | type  | n_tags
---------------------------------+-------+-------
TransformerOverTemperatureAlarm  | alarm | 18
TechnicalFault                   | alarm | 18
```

### get_equipment_measures(entity_type="GENERATOR")

```
> get_equipment_measures(entity_type="GENERATOR")

Mesures pour GENERATOR (25 classes):

  [temperature] (13 classes):
    - BearingShellOilTemperatureLowerGenerator
    - BearingShellOilTemperatureUpperGenerator
    - BearingShellTemperatureGenerator
    - ...

  [other] (12 classes):
    - VibrationsPositionRadialLowerBearingSupport
    - VibrationsPositionRadialUpperBearingSupport
    - ...
```

### execute_cypher(cypher="...")

```
> execute_cypher(cypher="MATCH (f:Farm {name:'WIF_CAPLA'})-[:HAS_TAG]->(d) WHERE d.signal_type='status' RETURN d.name")

measure
---
ActiveStatusCodes
ActiveStatusStatusValue
```

### query_darwin(question="...") — JOUR J UNIQUEMENT

```
> query_darwin(question="J'arrive sur WIF_CAPLA, l'eolienne ne produit pas, quels capteurs verifier ?")

Cypher:
  MATCH (f:Farm {name: "WIF_CAPLA"})-[r:HAS_TAG]->(d:DarwinClass)
  WHERE d.signal_type IN ["power_active", "status", "alarm", "wind_speed"]
  RETURN d.name AS capteur, d.signal_type AS type
  ORDER BY d.signal_type, d.name;

Resultats (4 lignes):
capteur                | type
-----------------------+-------------
ActivePower            | power_active
ActiveStatusCodes      | status
ActiveStatusStatusValue| status
WindSpeed              | wind_speed
```

---

## Variables d'environnement

| Variable | Defaut | Description |
|----------|--------|-------------|
| `NEO4J_URI` | bolt://192.168.80.211:7687 | URI du serveur Neo4j |
| `NEO4J_USER` | neo4j | Utilisateur Neo4j |
| `NEO4J_PASSWORD` | darwin2026 | Mot de passe Neo4j |
| `VLLM_BASE_URL` | http://192.168.80.211:8100/v1 | URL du serveur vLLM |
| `VLLM_MODEL` | /models/qwen3-scada | Nom du modele vLLM |

---

## Architecture du code

```python
mcp_darwin_expert.py
  |
  |-- _get_driver()           # Connexion Neo4j (singleton)
  |-- _run_cypher()           # Execute une requete Cypher
  |-- _text_to_cypher()       # Appelle vLLM pour generer du Cypher
  |-- _format_results()       # Formatte les resultats en tableau
  |
  |-- @mcp.tool query_darwin()          # Question NL → Cypher → Neo4j
  |-- @mcp.tool execute_cypher()        # Cypher brut
  |-- @mcp.tool list_entity_types()     # 170 types d'equipements
  |-- @mcp.tool list_signal_types()     # 14 types de signaux
  |-- @mcp.tool get_equipment_measures() # Mesures par equipement
  |-- @mcp.tool list_farms()            # 788 fermes
  |-- @mcp.tool get_farm_measures()     # Mesures par ferme
```

---

## Jour J : brancher le LLM fine-tune

1. La Personne 2 a fine-tune le meilleur modele (A, B ou C)
2. Charger dans vLLM :
   ```bash
   # Sur corrin (hote)
   docker start vllm-vllm-qwen3-scada-1
   # Ou adapter le docker-compose vLLM avec le nouveau modele
   ```
3. Verifier que le modele repond :
   ```bash
   curl http://192.168.80.211:8100/v1/models
   ```
4. L'outil `query_darwin` fonctionne automatiquement

Si vLLM n'est pas demarre, les 6 autres outils fonctionnent quand meme
(ils n'ont pas besoin du LLM).
