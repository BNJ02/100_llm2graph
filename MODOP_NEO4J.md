# Mode operatoire Neo4j -- Graphe Darwin

## Acces

### Web Browser
- **URL** : http://192.168.80.211:7474
- **Login** : `neo4j`
- **Password** : `darwin2026`
- Database : `neo4j` (defaut)

### API Bolt (Python)
```python
from neo4j import GraphDatabase

driver = GraphDatabase.driver("bolt://192.168.80.211:7687", auth=("neo4j", "darwin2026"))

with driver.session() as session:
    result = session.run("MATCH (n) RETURN labels(n)[0] AS type, count(n) AS count")
    for record in result:
        print(record["type"], record["count"])

driver.close()
```

**Prerequis** : activer le venv du projet
```bash
source /srv/engie_ext/100_llm2graph/.venv/bin/activate
```

### API HTTP (curl)
```bash
curl -s http://192.168.80.211:7474/db/neo4j/tx/commit \
  -H "Content-Type: application/json" \
  -u neo4j:darwin2026 \
  -d '{"statements":[{"statement":"MATCH (n) RETURN labels(n)[0] AS type, count(n) AS count"}]}'
```

### Cypher Shell (ligne de commande)
```bash
docker exec -it neo4j-darwin cypher-shell -u neo4j -p darwin2026
```

---

## Schema du graphe

```
(:Farm {name, technology, n_tags, n_classes})    ~788 noeuds (ex: WIF_CAPLA, SOF_PEINT)
  -[:HAS_TAG {n_tags}]->                         ~37580 edges
(:EntityType {name})                             ~170 noeuds (ex: WIND_TURBINE, INVERTER, GENERATOR)
  -[:HAS_CLASS {signal_type}]->                  ~2136 edges
(:DarwinClass {name, signal_type, family})       ~1007 noeuds (ex: ActivePower, BearingTemperature)
  -[:IS_TYPE]->                                  ~1007 edges
(:SignalType {name})                             ~14 noeuds (ex: temperature, voltage, power_active)

(:DarwinClass)-[:EQUIVALENT {reason}]->(:DarwinClass)   ~24 edges (synonymes)
```

### Vue ASCII simple

```text
                         +----------------------+
                         |  SignalType          |
                         |  ex: temperature     |
                         |      voltage         |
                         +----------^-----------+
                                    |
                               [:IS_TYPE]
                                    |
+----------------------+     +------+-------------------------------+     +----------------------+
|  Farm                |     |  DarwinClass                         |     |  EntityType          |
|  ex: WIF_CAPLA       |---->|  ex: ActivePower                     |<----|  ex: WIND_TURBINE   |
|      SOF_PEINT       |     |      GearOilTemperature              |     |      GENERATOR      |
|      GPH_BRCAB       |     |      BearingShellTemperature         |     |      INVERTER       |
+----------+-----------+     +------------------+-------------------+     +----------+-----------+
           |                                     ^                                |
           |                                     |                                |
     [:HAS_TAG]                           [:EQUIVALENT]                     [:HAS_CLASS]
           |                                     |                                |
           v                                     |                                v
   la ferme observe                    synonyme / typo                 l'equipement peut
   cette mesure                        entre 2 classes                 porter cette mesure
```

Lecture rapide :
- `Farm -> HAS_TAG -> DarwinClass` : cette ferme possede des tags/capteurs de cette mesure.
- `EntityType -> HAS_CLASS -> DarwinClass` : ce type d'equipement est cense exposer cette mesure.
- `DarwinClass -> IS_TYPE -> SignalType` : cette mesure appartient a une categorie physique.
- `DarwinClass -> EQUIVALENT -> DarwinClass` : ces deux noms designent la meme idee metier.

Exemple concret :

```text
(Farm:WIF_CAPLA) --------[:HAS_TAG]--------> (DarwinClass:ActivePower)
(EntityType:INVERTER) ---[:HAS_CLASS]------> (DarwinClass:ActivePower)
(DarwinClass:ActivePower)-[:IS_TYPE]-------> (SignalType:power_active)

Interpretation :
- la ferme WIF_CAPLA remonte la mesure ActivePower
- un INVERTER fait partie des equipements qui peuvent porter cette mesure
- ActivePower est une mesure de type power_active
```

En resume :
- Une Farm (ferme/site de production) possede des DarwinClass via HAS_TAG
- Un EntityType (type d'equipement) possede des DarwinClass (mesures SCADA)
- Chaque DarwinClass a un SignalType (categorie physique)
- Certaines DarwinClass sont EQUIVALENT (synonymes/typos)

---

## Exemples de requetes Cypher

### 1. Statistiques globales
```cypher
-- Nombre de noeuds par type
MATCH (n) RETURN labels(n)[0] AS type, count(n) AS count ORDER BY count DESC;

-- Nombre de relations par type
MATCH ()-[r]->() RETURN type(r) AS type, count(r) AS count ORDER BY count DESC;
```

### 2. Explorer les equipements
```cypher
-- Tous les types d'equipements, tries par nombre de mesures
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)
RETURN e.name AS equipment, count(d) AS n_measures
ORDER BY n_measures DESC;
```
Resultat : WIND_TURBINE (254), INVERTER (254), ITS (190)...

### 3. Mesures d'un equipement
```cypher
-- Toutes les mesures d'une eolienne
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN d.name AS measure, d.signal_type AS type, d.family AS family
ORDER BY d.signal_type, d.name;

-- Mesures de temperature d'un generateur
MATCH (e:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS measure
ORDER BY d.name;
```

### 4. Recherche par type de signal
```cypher
-- Tous les types de signaux
MATCH (s:SignalType)<-[:IS_TYPE]-(d:DarwinClass)
RETURN s.name AS signal_type, count(d) AS n_classes
ORDER BY n_classes DESC;

-- Toutes les mesures de temperature
MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS measure, d.family AS family
ORDER BY d.name;
```

### 5. Recherche inversee -- quel equipement a cette mesure ?
```cypher
-- Quels equipements mesurent l'ActivePower ?
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass {name: "ActivePower"})
RETURN e.name AS equipment;

-- Quels equipements ont des mesures de vibration ?
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.name CONTAINS "Vibration"
RETURN DISTINCT e.name AS equipment, collect(d.name) AS measures;
```

### 6. Recherche par famille
```cypher
-- Toutes les familles de mesures
MATCH (d:DarwinClass) WHERE d.family IS NOT NULL
RETURN d.family AS family, count(d) AS n
ORDER BY n DESC;

-- Mesures de la famille "pressure"
MATCH (d:DarwinClass {family: "pressure"})
RETURN d.name AS measure, d.signal_type AS type;
```

### 7. Navigation multi-hop
```cypher
-- Equipements qui partagent une meme mesure
MATCH (e1:EntityType)-[:HAS_CLASS]->(d:DarwinClass)<-[:HAS_CLASS]-(e2:EntityType)
WHERE e1.name < e2.name
RETURN e1.name AS equip1, e2.name AS equip2, d.name AS shared_measure
ORDER BY d.name LIMIT 20;

-- Mesures communes entre WIND_TURBINE et GENERATOR
MATCH (e1:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)<-[:HAS_CLASS]-(e2:EntityType {name: "GENERATOR"})
RETURN d.name AS shared_measure, d.signal_type AS type
ORDER BY d.name;
```

### 8. Synonymes
```cypher
-- Tous les groupes de synonymes
MATCH (a:DarwinClass)-[r:EQUIVALENT]->(c:DarwinClass)
RETURN a.name AS alias, c.name AS canonical, r.reason AS reason;
```

### 9. Agregations avancees
```cypher
-- Nombre de mesures par (equipment, signal_type)
MATCH (e:EntityType)-[r:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
RETURN e.name AS equipment, s.name AS signal_type, count(d) AS n
ORDER BY e.name, n DESC;

-- Equipements sans mesure de temperature
MATCH (e:EntityType)
WHERE NOT EXISTS {
  MATCH (e)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(:SignalType {name: "temperature"})
}
RETURN e.name AS equipment_without_temp;
```

### 10. Recherche textuelle
```cypher
-- Mesures contenant "Oil" dans le nom
MATCH (d:DarwinClass) WHERE d.name CONTAINS "Oil"
RETURN d.name, d.signal_type, d.family;

-- Entity types commencant par "WIND"
MATCH (e:EntityType) WHERE e.name STARTS WITH "WIND"
RETURN e.name;
```

### 10.bis Partir d'une DarwinClass et tout remonter
```cypher
-- Version parametree : remonter le contexte complet d'une DarwinClass
MATCH (d:DarwinClass {name: $darwin_class_name})

CALL {
  WITH d
  OPTIONAL MATCH (e:EntityType)-[:HAS_CLASS]->(d)
  WHERE e IS NOT NULL
  RETURN collect(DISTINCT e.name) AS entity_types
}

CALL {
  WITH d
  OPTIONAL MATCH (d)-[:IS_TYPE]->(s:SignalType)
  WHERE s IS NOT NULL
  RETURN collect(DISTINCT s.name) AS signal_types
}

CALL {
  WITH d
  OPTIONAL MATCH (f:Farm)-[r:HAS_TAG]->(d)
  WHERE f IS NOT NULL
  RETURN collect(DISTINCT {
    farm: f.name,
    technology: f.technology,
    n_tags: r.n_tags
  }) AS farms
}

CALL {
  WITH d
  OPTIONAL MATCH (d)-[r:EQUIVALENT]-(d2:DarwinClass)
  WHERE d2 IS NOT NULL
  RETURN collect(DISTINCT {
    darwin_class: d2.name,
    reason: r.reason
  }) AS equivalents
}

RETURN d.name AS darwin_class,
       d.family AS family,
       d.signal_type AS signal_type_property,
       signal_types,
       entity_types,
       farms,
       equivalents;

-- Exemple direct
MATCH (d:DarwinClass {name: "ActivePower"})

CALL {
  WITH d
  OPTIONAL MATCH (e:EntityType)-[:HAS_CLASS]->(d)
  WHERE e IS NOT NULL
  RETURN collect(DISTINCT e.name) AS entity_types
}

CALL {
  WITH d
  OPTIONAL MATCH (d)-[:IS_TYPE]->(s:SignalType)
  WHERE s IS NOT NULL
  RETURN collect(DISTINCT s.name) AS signal_types
}

CALL {
  WITH d
  OPTIONAL MATCH (f:Farm)-[r:HAS_TAG]->(d)
  WHERE f IS NOT NULL
  RETURN collect(DISTINCT {
    farm: f.name,
    technology: f.technology,
    n_tags: r.n_tags
  })[0..20] AS farms_sample
}

RETURN d.name AS darwin_class,
       d.family AS family,
       d.signal_type AS signal_type_property,
       signal_types,
       entity_types,
       farms_sample;
```

Si tu veux une vue tabulaire plutot qu'un gros objet JSON-like :

```cypher
MATCH (d:DarwinClass {name: $darwin_class_name})
OPTIONAL MATCH (e:EntityType)-[:HAS_CLASS]->(d)
OPTIONAL MATCH (d)-[:IS_TYPE]->(s:SignalType)
OPTIONAL MATCH (f:Farm)-[r:HAS_TAG]->(d)
RETURN d.name AS darwin_class,
       e.name AS entity_type,
       s.name AS signal_type,
       d.family AS family,
       f.name AS farm,
       f.technology AS farm_technology,
       r.n_tags AS n_tags
ORDER BY entity_type, farm;
```

---

## Requetes sur les fermes

### 11. Lister les fermes par technologie
```cypher
-- Toutes les fermes groupees par technologie
MATCH (f:Farm)
RETURN f.technology AS technology, count(f) AS n_farms, sum(f.n_tags) AS total_tags
ORDER BY n_farms DESC;

-- Toutes les fermes eoliennes, triees par nombre de tags
MATCH (f:Farm {technology: "WIND"})
RETURN f.name AS farm, f.n_tags AS n_tags, f.n_classes AS n_classes
ORDER BY f.n_tags DESC;
```

### 12. Mesures d'une ferme specifique
```cypher
-- Toutes les mesures presentes sur une ferme
MATCH (f:Farm {name: "WIF_CAPLA"})-[r:HAS_TAG]->(d:DarwinClass)
RETURN d.name AS measure, d.signal_type AS type, r.n_tags AS n_tags
ORDER BY r.n_tags DESC;

-- Nombre de mesures par signal_type pour une ferme
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
RETURN s.name AS signal_type, count(d) AS n_measures
ORDER BY n_measures DESC;
```

### 13. Quelles fermes ont une mesure donnee ?
```cypher
-- Fermes qui mesurent l'ActivePower
MATCH (f:Farm)-[r:HAS_TAG]->(d:DarwinClass {name: "ActivePower"})
RETURN f.name AS farm, f.technology AS tech, r.n_tags AS n_tags
ORDER BY r.n_tags DESC;

-- Fermes qui mesurent des vibrations
MATCH (f:Farm)-[r:HAS_TAG]->(d:DarwinClass)
WHERE d.name CONTAINS "Vibration"
RETURN f.name AS farm, f.technology AS tech, collect(d.name) AS vibration_measures
ORDER BY farm;
```

### 14. Comparer deux fermes
```cypher
-- Mesures presentes sur Farm A mais absentes sur Farm B
MATCH (a:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
WHERE NOT EXISTS {
  MATCH (:Farm {name: "WIF_BRCAM"})-[:HAS_TAG]->(d)
}
RETURN d.name AS measure_only_in_CAPLA, d.signal_type AS type
ORDER BY d.name;

-- Mesures communes entre deux fermes
MATCH (a:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)<-[:HAS_TAG]-(b:Farm {name: "WIF_BRCAM"})
RETURN d.name AS shared_measure, d.signal_type AS type
ORDER BY d.name;
```

### 15. Diagnostic -- ferme X ne produit pas, quels capteurs ?
```cypher
-- Verifier si la ferme a les capteurs de production attendus
MATCH (f:Farm {name: "WIF_CAPLA"})-[r:HAS_TAG]->(d:DarwinClass)
WHERE d.signal_type IN ["power_active", "power_reactive", "energy", "status"]
RETURN d.name AS measure, d.signal_type AS type, r.n_tags AS n_tags
ORDER BY d.signal_type, d.name;

-- Capteurs de production absents sur cette ferme (comparaison avec le schema type WIND_TURBINE)
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.signal_type IN ["power_active", "power_reactive", "energy"]
  AND NOT EXISTS {
    MATCH (:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d)
  }
RETURN d.name AS missing_measure, d.signal_type AS type
ORDER BY d.name;
```

### 16. Requetes cross-farm
```cypher
-- Fermes eoliennes sans mesure de WindSpeed
MATCH (f:Farm {technology: "WIND"})
WHERE NOT EXISTS {
  MATCH (f)-[:HAS_TAG]->(:DarwinClass {name: "WindSpeed"})
}
RETURN f.name AS farm_without_windspeed, f.n_tags AS n_tags;

-- Ferme avec le plus grand nombre de mesures distinctes
MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass)
RETURN f.name AS farm, f.technology AS tech, count(d) AS n_distinct_measures
ORDER BY n_distinct_measures DESC LIMIT 10;

-- Technologies avec couverture moyenne en nombre de classes
MATCH (f:Farm)
RETURN f.technology AS tech, count(f) AS n_farms,
       avg(f.n_classes) AS avg_classes, avg(f.n_tags) AS avg_tags
ORDER BY n_farms DESC;
```

### 17. Farm + filtre par signal_type
```cypher
-- Toutes les mesures de temperature sur les fermes solaires
MATCH (f:Farm {technology: "SOLAR"})-[r:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN f.name AS farm, d.name AS measure, r.n_tags AS n_tags
ORDER BY f.name, d.name;

-- Fermes avec mesures de pression, par technologie
MATCH (f:Farm)-[r:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "pressure"})
RETURN f.technology AS tech, f.name AS farm, collect(d.name) AS pressure_measures
ORDER BY tech, farm;
```

---

## Donnees chargees

| Type | Nombre | Exemples |
|------|--------|----------|
| Farm | 788 (452 WIND, 289 SOLAR, 28 HYDRO, 19 OTHER) | WIF_CAPLA, SOF_PEINT |
| EntityType | 170 | WIND_TURBINE, INVERTER, GENERATOR, BATTERY_BANK |
| DarwinClass | 1007 | ActivePower, BearingTemperature, WindSpeed |
| SignalType | 14 | temperature, voltage, power_active, status, alarm |
| HAS_TAG | 37580 | WIF_CAPLA -> ActivePower (n_tags: 12) |
| HAS_CLASS | 2136 | WIND_TURBINE -> ActivePower |
| IS_TYPE | 1007 | ActivePower -> power_active |
| EQUIVALENT | 24 | CommissioningCummulatedActiveEnergy -> CommissioningCumulatedActiveEnergy |

## Fichiers source

Les 3 fichiers JSON sont montes en lecture dans `/import/` du container Neo4j :
- `darwin_graph_v5d_completed.json` -- graphe complet
- `darwin_synonym_equivalences_v5d.json` -- synonymes
- `darwin_decomposition.json` -- familles et composants

---

## Administration

```bash
# Demarrer Neo4j
cd /srv/engie_ext/100_llm2graph/50_docker && docker compose up -d

# Arreter Neo4j
cd /srv/engie_ext/100_llm2graph/50_docker && docker compose down

# Logs
docker logs neo4j-darwin -f

# Cypher shell interactif
docker exec -it neo4j-darwin cypher-shell -u neo4j -p darwin2026
```
