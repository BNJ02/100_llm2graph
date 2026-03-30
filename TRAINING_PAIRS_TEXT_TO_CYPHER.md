# Paires d'entrainement Text-to-Cypher -- Taxonomie Darwin SCADA

Scenarios realistes d'un technicien sur site energie renouvelable.
Chaque paire = (question en langage naturel, requete Cypher attendue).

Le schema Neo4j :
```
(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass {name, signal_type, family})
(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})
(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)
(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> (:DarwinClass)
```

**Logique metier** : une DarwinClass = le croisement EntityType x SignalType.
Un equipement (WIND_TURBINE) a des mesures (DarwinClass) de differents types de signal (temperature, voltage, status...).
Le technicien raisonne en : "je suis sur **cet equipement**, je cherche **ce type de mesure**".

Une Farm est le site physique (parc eolien, centrale solaire, barrage hydro, stockage batterie).
Chaque ferme possede des tags (capteurs) mappes vers des DarwinClasses via la relation HAS_TAG.
Le prefixe du nom de ferme indique la technologie : WIF = eolien (wind farm), SOF = solaire (solar farm), GPH = hydro, BAF = batterie (battery farm).

---

## Categorie 0 -- Decouverte de la taxonomie (le technicien explore)

### 0.1 "C'est quoi la taxonomie Darwin ?"
```cypher
MATCH (n)
RETURN labels(n)[0] AS type_noeud, count(n) AS nombre
ORDER BY nombre DESC;
```

### 0.2 "Quels types d'equipements existent dans Darwin ?"
```cypher
MATCH (e:EntityType)
RETURN e.name AS type_equipement
ORDER BY e.name;
```

### 0.3 "Quels types de signaux physiques sont mesures ?"
```cypher
MATCH (s:SignalType)<-[:IS_TYPE]-(d:DarwinClass)
RETURN s.name AS type_signal, count(d) AS nombre_mesures
ORDER BY nombre_mesures DESC;
```

### 0.4 "Pour une eolienne, quels types de signaux sont disponibles ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
RETURN s.name AS type_signal, count(d) AS nombre_mesures
ORDER BY nombre_mesures DESC;
```

### 0.5 "Quels equipements mesurent de la temperature ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN e.name AS equipement, count(d) AS nb_capteurs_temp
ORDER BY nb_capteurs_temp DESC;
```

### 0.6 "Montre-moi le croisement equipement x signal : combien de mesures pour chaque combinaison ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
RETURN e.name AS equipement, s.name AS signal, count(d) AS nb
ORDER BY e.name, nb DESC;
```

### 0.7 "Quels sont les 10 croisements equipement x signal les plus riches ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
WITH e.name AS equipement, s.name AS signal, count(d) AS nb
ORDER BY nb DESC LIMIT 10
RETURN equipement, signal, nb;
```

### 0.8 "Quels croisements equipement x signal n'ont qu'une seule mesure ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
WITH e.name AS equipement, s.name AS signal, collect(d.name) AS mesures, count(d) AS nb
WHERE nb = 1
RETURN equipement, signal, mesures[0] AS unique_mesure
ORDER BY equipement, signal;
```

### 0.9 "Quelles familles de mesures existent et combien de mesures par famille ?"
```cypher
MATCH (d:DarwinClass)
WHERE d.family IS NOT NULL
RETURN d.family AS famille, count(d) AS nombre
ORDER BY nombre DESC;
```

### 0.10 "Donne-moi un resume complet : nombre d'equipements, de mesures, de signaux, de liens"
```cypher
MATCH (e:EntityType) WITH count(e) AS n_equip
MATCH (d:DarwinClass) WITH n_equip, count(d) AS n_classes
MATCH (s:SignalType) WITH n_equip, n_classes, count(s) AS n_signals
MATCH ()-[r:HAS_CLASS]->() WITH n_equip, n_classes, n_signals, count(r) AS n_has_class
MATCH ()-[r2:EQUIVALENT]->()
RETURN n_equip AS equipements, n_classes AS mesures, n_signals AS types_signaux,
       n_has_class AS liens_equip_mesure, count(r2) AS synonymes;
```

### 0.11 "Sur quels equipements peut-on trouver la mesure ActivePower ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass {name: "ActivePower"})
RETURN e.name AS equipement
ORDER BY e.name;
```

### 0.12 "Quels signaux ne sont presents que sur un seul type d'equipement ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)
WITH d, collect(DISTINCT e.name) AS equipements
WHERE size(equipements) = 1
RETURN d.name AS mesure_exclusive, d.signal_type AS signal, equipements[0] AS seul_equipement
ORDER BY seul_equipement, d.name
LIMIT 20;
```

---

## Categorie 1 -- Diagnostic equipement (le technicien arrive sur site)

### 1.1 "Quels capteurs sont disponibles sur une eolienne ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

### 1.2 "Donne-moi la liste des mesures de temperature sur un generateur"
```cypher
MATCH (e:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS mesure
ORDER BY d.name;
```

### 1.3 "Quels capteurs de vibration existent sur une turbine ?"
```cypher
MATCH (e:EntityType {name: "TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.name CONTAINS "Vibration"
RETURN d.name AS capteur
ORDER BY d.name;
```

### 1.4 "Montre-moi toutes les alarmes sur un onduleur"
```cypher
MATCH (e:EntityType {name: "INVERTER"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "alarm"})
RETURN d.name AS alarme
ORDER BY d.name;
```

### 1.5 "Je suis sur un poste de livraison, quelles mesures je peux voir ?"
```cypher
MATCH (e:EntityType {name: "GRID_STATION"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN d.name AS mesure, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

### 1.6 "Combien de capteurs differents a une eolienne ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN count(d) AS nombre_capteurs;
```

### 1.7 "Liste-moi les mesures de puissance sur un onduleur"
```cypher
MATCH (e:EntityType {name: "INVERTER"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.signal_type IN ["power_active", "power_reactive"]
RETURN d.name AS mesure, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

### 1.8 "Quelles sont les mesures de courant disponibles sur un powerblock ?"
```cypher
MATCH (e:EntityType {name: "POWERBLOCK"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "current"})
RETURN d.name AS mesure
ORDER BY d.name;
```

---

## Categorie 2 -- Panne en cours (le technicien cherche un probleme)

### 2.1 "J'ai un probleme de roulement sur le generateur, quelles temperatures je dois verifier ?"
```cypher
MATCH (e:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.name CONTAINS "Bearing" AND d.signal_type = "temperature"
RETURN d.name AS capteur_temperature
ORDER BY d.name;
```

### 2.2 "La boite de vitesses chauffe, quels capteurs de temperature d'huile existent ?"
```cypher
MATCH (d:DarwinClass)
WHERE (d.name CONTAINS "Oil" OR d.name CONTAINS "Gear") AND d.signal_type = "temperature"
RETURN d.name AS capteur
ORDER BY d.name;
```

### 2.3 "Je suspecte un probleme hydraulique sur l'eolienne, quelles mesures de pression sont disponibles ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.name CONTAINS "Pressure" OR d.family = "pressure"
RETURN d.name AS mesure, d.signal_type AS type
ORDER BY d.name;
```

### 2.4 "Le pitch est bloque, quels capteurs de pitch existent ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.name CONTAINS "Pitch"
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.name;
```

### 2.5 "Il y a une alarme sur le transformateur, quelles alarmes sont possibles ?"
```cypher
MATCH (e:EntityType {name: "TRANSFORMER"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.signal_type = "alarm" OR d.name CONTAINS "Alarm" OR d.name CONTAINS "Fault" OR d.name CONTAINS "Trip"
RETURN d.name AS alarme
ORDER BY d.name;
```

### 2.6 "La tension du parc est instable, quels capteurs de tension existent sur le poste ?"
```cypher
MATCH (e:EntityType {name: "GRID_STATION"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "voltage"})
RETURN d.name AS capteur_tension
ORDER BY d.name;
```

### 2.7 "Le systeme de refroidissement semble defaillant, quels capteurs de temperature a l'onduleur ?"
```cypher
MATCH (e:EntityType {name: "INVERTER"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS capteur
ORDER BY d.name;
```

### 2.8 "Je vois des vibrations anormales, quels capteurs de vibration existent sur la machine ?"
```cypher
MATCH (d:DarwinClass)
WHERE d.name CONTAINS "Vibration"
RETURN d.name AS capteur
ORDER BY d.name;
```

---

## Categorie 3 -- Comparaison entre equipements

### 3.1 "Quels capteurs sont communs entre une eolienne et un generateur ?"
```cypher
MATCH (e1:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)<-[:HAS_CLASS]-(e2:EntityType {name: "GENERATOR"})
RETURN d.name AS mesure_commune, d.signal_type AS type
ORDER BY d.name;
```

### 3.2 "Quel equipement a le plus de capteurs ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)
RETURN e.name AS equipement, count(d) AS nombre_capteurs
ORDER BY nombre_capteurs DESC
LIMIT 10;
```

### 3.3 "Quels equipements ont des mesures de temperature ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN DISTINCT e.name AS equipement, count(d) AS n_temp
ORDER BY n_temp DESC;
```

### 3.4 "Quels equipements n'ont aucun capteur de temperature ?"
```cypher
MATCH (e:EntityType)
WHERE NOT EXISTS {
  MATCH (e)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(:SignalType {name: "temperature"})
}
RETURN e.name AS equipement_sans_temperature
ORDER BY e.name;
```

### 3.5 "Compare les types de signaux entre l'onduleur et l'onduleur BESS"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
WHERE e.name IN ["INVERTER", "INVERTER_BESS_PV"]
RETURN e.name AS equipement, s.name AS signal_type, count(d) AS n
ORDER BY e.name, n DESC;
```

### 3.6 "Quels capteurs existent sur un poste de livraison mais pas sur une eolienne ?"
```cypher
MATCH (e1:EntityType {name: "GRID_STATION"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE NOT EXISTS {
  MATCH (:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d)
}
RETURN d.name AS capteur_specifique_poste, d.signal_type AS type
ORDER BY d.name;
```

---

## Categorie 4 -- Navigation dans la taxonomie

### 4.1 "Quels sont les differents types de signaux ?"
```cypher
MATCH (s:SignalType)<-[:IS_TYPE]-(d:DarwinClass)
RETURN s.name AS type_signal, count(d) AS nombre_mesures
ORDER BY nombre_mesures DESC;
```

### 4.2 "Quelles sont les familles de mesures disponibles ?"
```cypher
MATCH (d:DarwinClass)
WHERE d.family IS NOT NULL
RETURN DISTINCT d.family AS famille, count(d) AS nombre_mesures
ORDER BY nombre_mesures DESC;
```

### 4.3 "Montre-moi tous les types d'equipements"
```cypher
MATCH (e:EntityType)
RETURN e.name AS type_equipement
ORDER BY e.name;
```

### 4.4 "Combien y a-t-il de mesures au total dans Darwin ?"
```cypher
MATCH (d:DarwinClass)
RETURN count(d) AS nombre_total_mesures;
```

### 4.5 "Quels sont les synonymes connus dans la taxonomie ?"
```cypher
MATCH (a:DarwinClass)-[r:EQUIVALENT]->(c:DarwinClass)
RETURN a.name AS alias, c.name AS nom_canonique, r.reason AS raison
ORDER BY c.name;
```

### 4.6 "Est-ce que ActivePower et ReactivePower sont sur les memes equipements ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d1:DarwinClass {name: "ActivePower"})
WITH collect(e.name) AS equip_active
MATCH (e:EntityType)-[:HAS_CLASS]->(d2:DarwinClass {name: "ReactivePower"})
WITH equip_active, collect(e.name) AS equip_reactive
RETURN equip_active, equip_reactive,
       [x IN equip_active WHERE x IN equip_reactive] AS communs;
```

---

## Categorie 5 -- Recherche de mesures specifiques

### 5.1 "Sur quels equipements on peut mesurer la vitesse du vent ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.name CONTAINS "WindSpeed" OR d.name CONTAINS "Wind" AND d.signal_type = "wind_speed"
RETURN DISTINCT e.name AS equipement, d.name AS mesure;
```

### 5.2 "Quels sont les differents compteurs d'energie ?"
```cypher
MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "energy"})
RETURN d.name AS compteur, d.family AS famille
ORDER BY d.name;
```

### 5.3 "Quels capteurs mesurent un angle ?"
```cypher
MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "angle"})
RETURN d.name AS capteur, d.family AS famille
ORDER BY d.name;
```

### 5.4 "Donne-moi tous les capteurs de frequence"
```cypher
MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "frequency"})
RETURN d.name AS capteur
ORDER BY d.name;
```

### 5.5 "Quelles mesures d'irradiance existent pour une station meteo ?"
```cypher
MATCH (e:EntityType {name: "WEATHER_STATION"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "irradiance"})
RETURN d.name AS capteur
ORDER BY d.name;
```

### 5.6 "Je cherche les capteurs lies aux batteries"
```cypher
MATCH (d:DarwinClass)
WHERE d.name CONTAINS "Battery" OR d.family = "battery"
RETURN d.name AS capteur, d.signal_type AS type, d.family AS famille
ORDER BY d.name;
```

---

## Categorie 6 -- Statistiques et agregation

### 6.1 "Quel est le signal le plus represente dans Darwin ?"
```cypher
MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
RETURN s.name AS signal, count(d) AS n
ORDER BY n DESC
LIMIT 1;
```

### 6.2 "Combien de types de mesures a chaque famille de signal ?"
```cypher
MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
RETURN s.name AS signal_type, count(d) AS n_mesures
ORDER BY n_mesures DESC;
```

### 6.3 "Quel equipement a le plus de mesures de type alarme ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "alarm"})
RETURN e.name AS equipement, count(d) AS n_alarmes
ORDER BY n_alarmes DESC
LIMIT 5;
```

### 6.4 "Combien de capteurs par type de signal pour une eolienne ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
RETURN s.name AS type_signal, count(d) AS nombre
ORDER BY nombre DESC;
```

### 6.5 "Quel pourcentage des mesures sont des temperatures ?"
```cypher
MATCH (d:DarwinClass)
WITH count(d) AS total
MATCH (d2:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN count(d2) AS n_temperature, total,
       round(100.0 * count(d2) / total, 1) AS pourcentage;
```

---

## Categorie 7 -- Questions complexes / multi-hop

### 7.1 "Quels equipements partagent exactement les memes capteurs de temperature ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(:SignalType {name: "temperature"})
WITH e, collect(d.name) AS temp_capteurs
ORDER BY e.name
WITH collect({equipement: e.name, capteurs: temp_capteurs}) AS all_equip
UNWIND range(0, size(all_equip)-2) AS i
UNWIND range(i+1, size(all_equip)-1) AS j
WITH all_equip[i] AS e1, all_equip[j] AS e2
WHERE e1.capteurs = e2.capteurs
RETURN e1.equipement, e2.equipement, size(e1.capteurs) AS n_capteurs_communs;
```

### 7.2 "Pour chaque type d'equipement, donne le nombre de capteurs par famille"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.family IS NOT NULL
RETURN e.name AS equipement, d.family AS famille, count(d) AS n
ORDER BY e.name, n DESC;
```

### 7.3 "Quelles mesures existent a la fois sur une eolienne et sur un poste de livraison, avec leur type de signal ?"
```cypher
MATCH (e1:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)<-[:HAS_CLASS]-(e2:EntityType {name: "GRID_STATION"})
MATCH (d)-[:IS_TYPE]->(s:SignalType)
RETURN d.name AS mesure, s.name AS signal_type, d.family AS famille
ORDER BY s.name, d.name;
```

### 7.4 "Quels equipements ont plus de 100 capteurs ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)
WITH e.name AS equipement, count(d) AS n
WHERE n > 100
RETURN equipement, n
ORDER BY n DESC;
```

### 7.5 "Y a-t-il des mesures qui ne sont rattachees a aucun equipement ?"
```cypher
MATCH (d:DarwinClass)
WHERE NOT EXISTS {
  MATCH (:EntityType)-[:HAS_CLASS]->(d)
}
RETURN d.name AS mesure_orpheline, d.signal_type AS type
ORDER BY d.name;
```

### 7.6 "Quels sont les 5 capteurs les plus partages entre equipements ?"
```cypher
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)
WITH d.name AS capteur, count(DISTINCT e) AS n_equipements
ORDER BY n_equipements DESC
LIMIT 5
RETURN capteur, n_equipements;
```

---

## Categorie 8 -- Intervention planifiee

### 8.1 "Je prepare une intervention sur le systeme hydraulique de l'eolienne, quels capteurs dois-je surveiller ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.name CONTAINS "Hydraulic" OR d.name CONTAINS "Pressure" OR d.name CONTAINS "Oil"
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

### 8.2 "On va faire la maintenance du generateur, liste tous les capteurs que je dois controler"
```cypher
MATCH (e:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN d.name AS capteur, d.signal_type AS type, d.family AS famille
ORDER BY d.signal_type, d.name;
```

### 8.3 "Quels capteurs d'etat (status) sont disponibles sur une eolienne pour verifier si elle tourne ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "status"})
RETURN d.name AS capteur_status
ORDER BY d.name;
```

### 8.4 "Je dois verifier l'alignement des pales, quels capteurs d'angle existent ?"
```cypher
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "angle"})
RETURN d.name AS capteur_angle
ORDER BY d.name;
```

### 8.5 "On va remplacer le compteur d'energie, quelles mesures d'energie existent sur le poste ?"
```cypher
MATCH (e:EntityType {name: "GRID_STATION"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "energy"})
RETURN d.name AS compteur
ORDER BY d.name;
```

### 8.6 "Je dois calibrer les capteurs meteo, quels sont les capteurs de la station meteo ?"
```cypher
MATCH (e:EntityType {name: "WEATHER_STATION"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

---

## Categorie 9 -- Questions en francais approximatif (robustesse)

### 9.1 "c quoi les capteurs sur le transfo ?"
```cypher
MATCH (e:EntityType {name: "TRANSFORMER"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

### 9.2 "ya combien de types de machines ?"
```cypher
MATCH (e:EntityType)
RETURN count(e) AS nombre_types_equipements;
```

### 9.3 "les protections c'est quoi exactement ?"
```cypher
MATCH (e:EntityType {name: "PROTECTION"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN d.name AS mesure, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

### 9.4 "montre moi tout ce qui concerne la temperature"
```cypher
MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS mesure, d.family AS famille
ORDER BY d.name;
```

### 9.5 "le generateur et la turbine c'est pareil ou pas ?"
```cypher
MATCH (e1:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d1:DarwinClass)
WITH collect(d1.name) AS gen_mesures
MATCH (e2:EntityType {name: "TURBINE"})-[:HAS_CLASS]->(d2:DarwinClass)
WITH gen_mesures, collect(d2.name) AS turb_mesures
RETURN size(gen_mesures) AS n_generator,
       size(turb_mesures) AS n_turbine,
       size([x IN gen_mesures WHERE x IN turb_mesures]) AS n_communs;
```

---

## Categorie 10 -- Erreurs et edge cases (le LLM doit apprendre a gerer)

### 10.1 "Quels capteurs a un MOTEUR ?" (entity type inexistant)
```cypher
MATCH (e:EntityType {name: "MOTEUR"})
RETURN e.name AS equipement;
```
_Resultat vide : MOTEUR n'existe pas. Les noms sont en anglais (ex: GENERATOR, TURBINE)._

### 10.2 "Donne moi la temperature" (question trop vague)
```cypher
MATCH (d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS mesure
ORDER BY d.name
LIMIT 20;
```

### 10.3 "Est-ce que CommissioningCummulatedActiveEnergy est valide ?" (synonyme/typo)
```cypher
MATCH (d:DarwinClass {name: "CommissioningCummulatedActiveEnergy"})-[:EQUIVALENT]->(c:DarwinClass)
RETURN d.name AS demande, c.name AS nom_correct, "C'est un synonyme" AS statut
UNION
MATCH (d:DarwinClass {name: "CommissioningCummulatedActiveEnergy"})
WHERE NOT EXISTS { MATCH (d)-[:EQUIVALENT]->() }
RETURN d.name AS demande, d.name AS nom_correct, "Nom valide" AS statut;
```

---

## Categorie 11 -- Requetes par ferme

### 11.1 "Quelles mesures sont disponibles sur la ferme WIF_CAPLA ?"
```cypher
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
RETURN d.name AS mesure, d.signal_type AS type, f.n_tags AS tags_total_ferme
ORDER BY d.name;
```

### 11.2 "Combien de fermes eoliennes existent ?"
```cypher
MATCH (f:Farm)
WHERE f.name STARTS WITH "WIF"
RETURN count(f) AS nombre_fermes_eoliennes;
```

### 11.3 "Quelles fermes ont des capteurs de vibration ?"
```cypher
MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass)
WHERE d.name CONTAINS "Vibration"
RETURN f.name AS ferme, f.technology AS technologie, count(d) AS n_capteurs_vibration
ORDER BY n_capteurs_vibration DESC;
```

### 11.4 "Compare WIF_CAPLA et WIF_BRCAM : quelles mesures ont-elles en commun ?"
```cypher
MATCH (f1:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)<-[:HAS_TAG]-(f2:Farm {name: "WIF_BRCAM"})
RETURN d.name AS mesure_commune, d.signal_type AS type
ORDER BY d.name;
```

### 11.5 "Quelle ferme a le plus de mesures ?"
```cypher
MATCH (f:Farm)
RETURN f.name AS ferme, f.technology AS technologie, f.n_tags AS nombre_tags, f.n_classes AS nombre_classes
ORDER BY f.n_tags DESC
LIMIT 10;
```

### 11.6 "Liste toutes les fermes solaires et leur nombre de capteurs"
```cypher
MATCH (f:Farm)
WHERE f.name STARTS WITH "SOF"
RETURN f.name AS ferme, f.n_tags AS nombre_tags, f.n_classes AS nombre_classes
ORDER BY f.n_tags DESC;
```

### 11.7 "Quelles mesures existent sur WIF_CAPLA mais pas sur WIF_BRCAM ?"
```cypher
MATCH (f1:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
WHERE NOT EXISTS {
  MATCH (:Farm {name: "WIF_BRCAM"})-[:HAS_TAG]->(d)
}
RETURN d.name AS mesure_specifique_CAPLA, d.signal_type AS type
ORDER BY d.name;
```

### 11.8 "Combien de fermes par technologie ?"
```cypher
MATCH (f:Farm)
RETURN f.technology AS technologie, count(f) AS nombre_fermes
ORDER BY nombre_fermes DESC;
```

### 11.9 "Quelles fermes ont des mesures de puissance active ?"
```cypher
MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass {name: "ActivePower"})
RETURN f.name AS ferme, f.technology AS technologie
ORDER BY f.name;
```

### 11.10 "Y a-t-il des fermes hydro ? Quelles mesures ont-elles ?"
```cypher
MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass)
WHERE f.name STARTS WITH "GPH"
RETURN f.name AS ferme, d.name AS mesure, d.signal_type AS type
ORDER BY f.name, d.name;
```

### 11.11 "Quelles fermes ont le moins de classes distinctes ?"
```cypher
MATCH (f:Farm)
RETURN f.name AS ferme, f.technology AS technologie, f.n_classes AS nombre_classes
ORDER BY f.n_classes ASC
LIMIT 10;
```

### 11.12 "Combien de tags au total sur toutes les fermes ?"
```cypher
MATCH (f:Farm)
RETURN sum(f.n_tags) AS total_tags, count(f) AS nombre_fermes;
```

---

## Categorie 12 -- Diagnostic sur site (le technicien arrive sur une ferme)

### 12.1 "J'arrive sur WIF_CAPLA, l'eolienne ne produit pas, quels capteurs verifier ?"
```cypher
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.signal_type IN ["power_active", "status", "alarm", "wind_speed"]
   OR d.name CONTAINS "ActivePower" OR d.name CONTAINS "Status" OR d.name CONTAINS "WindSpeed"
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

### 12.2 "Alarme sur SOF_PEINT, quelles alarmes existent sur cette ferme ?"
```cypher
MATCH (f:Farm {name: "SOF_PEINT"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.signal_type = "alarm" OR d.name CONTAINS "Alarm" OR d.name CONTAINS "Fault" OR d.name CONTAINS "Trip"
RETURN d.name AS alarme
ORDER BY d.name;
```

### 12.3 "Temperature anormale sur GPH_BRCAB, quels capteurs de temperature ?"
```cypher
MATCH (f:Farm {name: "GPH_BRCAB"})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS capteur_temperature
ORDER BY d.name;
```

### 12.4 "Je suis sur BAF_GRIGN, quels capteurs de batterie sont disponibles ?"
```cypher
MATCH (f:Farm {name: "BAF_GRIGN"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.name CONTAINS "Battery" OR d.name CONTAINS "SOC" OR d.name CONTAINS "SOH"
   OR d.family = "battery"
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.name;
```

### 12.5 "Le parc SOF_PEINT sous-produit, quels capteurs d'irradiance et de puissance verifier ?"
```cypher
MATCH (f:Farm {name: "SOF_PEINT"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.signal_type IN ["irradiance", "power_active"]
   OR d.name CONTAINS "Irradiance" OR d.name CONTAINS "ActivePower"
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

### 12.6 "Vibrations anormales sur WIF_BRCAM, quels capteurs de vibration a cette ferme ?"
```cypher
MATCH (f:Farm {name: "WIF_BRCAM"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.name CONTAINS "Vibration"
RETURN d.name AS capteur_vibration
ORDER BY d.name;
```

### 12.7 "Le poste de livraison de WIF_CAPLA a un probleme de tension, quels capteurs ?"
```cypher
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "voltage"})
RETURN d.name AS capteur_tension
ORDER BY d.name;
```

### 12.8 "Je dois verifier le systeme de refroidissement sur SOF_PEINT, quelles temperatures ?"
```cypher
MATCH (f:Farm {name: "SOF_PEINT"})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS capteur_temperature
ORDER BY d.name;
```

### 12.9 "Quels capteurs de pression hydraulique existent sur WIF_CAPLA ?"
```cypher
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.name CONTAINS "Pressure" OR d.family = "pressure"
RETURN d.name AS capteur_pression, d.signal_type AS type
ORDER BY d.name;
```

### 12.10 "On a perdu la communication avec GPH_BRCAB, quels capteurs de status verifier ?"
```cypher
MATCH (f:Farm {name: "GPH_BRCAB"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.signal_type = "status" OR d.name CONTAINS "Communication" OR d.name CONTAINS "Status"
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.name;
```

---

## Resume des patterns Cypher utilises

| Pattern | Exemple |
|---------|---------|
| Lookup simple | `MATCH (e:EntityType {name: "X"})` |
| Lookup ferme | `MATCH (f:Farm {name: "WIF_CAPLA"})` |
| Traversee 1 hop | `(e)-[:HAS_CLASS]->(d)` |
| Traversee 1 hop ferme | `(f:Farm)-[:HAS_TAG]->(d:DarwinClass)` |
| Traversee 2 hops | `(e)-[:HAS_CLASS]->(d)-[:IS_TYPE]->(s)` |
| Traversee 2 hops ferme | `(f:Farm)-[:HAS_TAG]->(d)-[:IS_TYPE]->(s)` |
| Filtre textuel | `WHERE d.name CONTAINS "Oil"` |
| Filtre prefixe technologie | `WHERE f.name STARTS WITH "WIF"` |
| Filtre propriete | `WHERE d.signal_type = "temperature"` |
| Agregation | `RETURN count(d), collect(d.name)` |
| Agregation ferme | `RETURN f.n_tags, f.n_classes, sum(f.n_tags)` |
| Tri + limite | `ORDER BY n DESC LIMIT 10` |
| Intersection | `(e1)-[:HAS_CLASS]->(d)<-[:HAS_CLASS]-(e2)` |
| Intersection fermes | `(f1:Farm)-[:HAS_TAG]->(d)<-[:HAS_TAG]-(f2:Farm)` |
| Negation | `WHERE NOT EXISTS { MATCH ... }` |
| Synonymes | `(d)-[:EQUIVALENT]->(canonical)` |
