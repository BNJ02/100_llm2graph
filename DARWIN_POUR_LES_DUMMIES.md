# La taxonomie Darwin -- Explication pour les dummies

## Le probleme

Engie exploite des centaines de parcs eoliens et solaires dans le monde.
Chaque parc a des equipements (eoliennes, onduleurs, postes de livraison...).
Chaque equipement a des capteurs (temperature, tension, vitesse du vent...).

Le probleme : **chaque fabricant nomme ses capteurs differemment**.

Exemple concret -- la temperature d'un palier de generateur :
- Fabricant A : `WT01.Gen.BrgTemp_DE`
- Fabricant B : `T1_GENERATOR_BEARING_DRIVE_END_TEMP`
- Fabricant C : `GEN_BRNG_T_1`

C'est le meme capteur, la meme mesure physique, mais 3 noms differents.
Quand tu as 200 parcs de 10 fabricants differents, c'est le chaos.

---

## La solution : Darwin

Darwin est le **dictionnaire universel** d'Engie pour les capteurs SCADA.
Chaque capteur, quel que soit le fabricant, est associe a un nom Darwin unique.

Les 3 exemples ci-dessus deviennent tous :
**`BearingShellTemperatureGenerator`**

C'est tout. Un nom unique, en anglais, en CamelCase.

---

## Les 4 concepts de Darwin

Darwin contient 4 types de choses :

### 0. Les fermes (Farm)

C'est le site physique ou se trouvent les equipements. Il y en a **788** dans Darwin.

Une ferme est un parc eolien, un parc solaire, une centrale hydraulique,
ou un site de stockage batteries. Le prefixe du nom encode la technologie :

| Prefixe | Technologie | Nombre |
|---|---|---|
| `WIF_` | Eolien (wind farm) | 452 |
| `SOF_` | Solaire (solar farm) | 289 |
| `GPH_` | Hydraulique (hydro) | 28 |
| `BAF_` | Batteries (battery farm) | 19 |

Exemples :
| Farm | C'est quoi |
|---|---|
| WIF_CAPLA | Parc eolien de Capla |
| SOF_PEINT | Parc solaire de Peint |
| GPH_BRCAB | Centrale hydraulique de Brcab |
| BAF_CROI1 | Site de stockage batteries de Croi1 |

Proprietes d'une ferme : `name`, `technology`, `n_tags` (nombre total de tags SCADA),
`n_classes` (nombre de DarwinClass observees sur ce site).

Chaque ferme est reliee aux DarwinClass effectivement observees sur le site
par un lien **HAS_TAG**.

### 1. Les types d'equipements (EntityType)

C'est la machine physique sur le terrain. Il y en a **170** dans Darwin.

Exemples :
| EntityType | C'est quoi |
|---|---|
| WIND_TURBINE | Eolienne |
| INVERTER | Onduleur (convertit le courant DC en AC) |
| GENERATOR | Generateur electrique (dans l'eolienne) |
| TRANSFORMER | Transformateur (change la tension) |
| WEATHER_STATION | Station meteo du parc |
| GRID_STATION | Poste de livraison (connexion au reseau) |
| BATTERY_BANK | Banc de batteries (stockage) |
| TURBINE | Turbine hydraulique |

Les noms sont en MAJUSCULES_AVEC_UNDERSCORES, en anglais.

### 2. Les mesures (DarwinClass)

C'est ce que le capteur mesure. Il y en a **1007** dans Darwin.

Exemples :
| DarwinClass | C'est quoi |
|---|---|
| ActivePower | Puissance active (kW) |
| WindSpeed | Vitesse du vent (m/s) |
| GearOilTemperature | Temperature d'huile de la boite de vitesses |
| BearingShellTemperatureGenerator | Temperature du palier du generateur |
| PitchAngleBlade1 | Angle de calage de la pale 1 |
| GridFrequency | Frequence du reseau electrique (50 Hz) |
| HydraulicOilTemperature | Temperature d'huile hydraulique |
| NacelleAngle | Orientation de la nacelle |

Les noms sont en CamelCase, en anglais. Pas d'espaces, pas d'underscores.

### 3. Les types de signaux (SignalType)

C'est la grandeur physique mesuree. Il y en a **14** dans Darwin.

| SignalType | Exemples de mesures |
|---|---|
| temperature | GearOilTemperature, NacelleTemperature, AmbientTemperature |
| voltage | AcVoltageV1, DcBusVoltage |
| current | AcCurrentI1, DcCurrent |
| power_active | ActivePower |
| power_reactive | ReactivePower |
| energy | ActiveEnergyCumulative, ReactiveEnergyCumulative |
| status | GridConnected, TurbineRunning |
| alarm | TransformerOverTemperatureAlarm, TechnicalFault |
| angle | PitchAngleBlade1, NacelleAngle |
| wind_speed | WindSpeed |
| wind_direction | WindDirection |
| frequency | GridFrequency |
| irradiance | RefCellIrradiance (ensoleillement) |
| other | Tout le reste |

---

## La hierarchie Darwin (du plus general au plus precis)

Darwin est organise en **4 niveaux hierarchiques**, du site physique au capteur precis :

```
Niveau 0 : Farm (788)           -- OU physiquement (le parc/site)
  |                                WIF_CAPLA, SOF_PEINT, GPH_BRCAB...
  |
Niveau 1 : SignalType (14)      -- QUOI on mesure (grandeur physique)
  |                                temperature, voltage, current...
  |
Niveau 2 : EntityType (170)     -- QUEL equipement
  |                                WIND_TURBINE, GENERATOR, INVERTER...
  |
Niveau 3 : DarwinClass (1007)   -- LE CAPTEUR PRECIS
                                   ActivePower, GearOilTemperature...
```

### Analogie simple

Pense a une bibliotheque :
- **Farm** = le batiment (Bibliotheque de Paris, de Lyon...)
- **SignalType** = le rayon (Litterature, Sciences, Histoire...)
- **EntityType** = l'etagere dans ce rayon (Roman francais, Roman anglais...)
- **DarwinClass** = le livre precis (Les Miserables, Oliver Twist...)

Chaque batiment (ferme) ne contient pas tous les livres (capteurs).
Un parc solaire n'a pas de capteurs de pitch de pale d'eolienne.

### Niveau 0 : Les Farms (788 sites physiques)

C'est le premier filtre geographique : sur quel site on cherche ?

```cypher
-- Combien de fermes par technologie ?
MATCH (f:Farm)
RETURN f.technology AS techno, count(f) AS nb_fermes
ORDER BY nb_fermes DESC;
```

Resultat :
```
techno    nb_fermes
"wind"    452
"solar"   289
"hydro"    28
"other"    19
```

```cypher
-- Quelles mesures sur WIF_CAPLA ?
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
RETURN d.name AS capteur, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

```cypher
-- Quelles fermes eoliennes ont des capteurs de vibration ?
MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass)
WHERE f.technology = "wind" AND d.name CONTAINS "Vibration"
RETURN f.name AS ferme, collect(d.name) AS capteurs_vibration
ORDER BY ferme;
```

```cypher
-- L'eolienne WIF_CAPLA ne produit pas, quels capteurs verifier ?
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.signal_type IN ["power_active", "status", "alarm"]
RETURN d.signal_type AS type, collect(d.name) AS capteurs
ORDER BY type;
```

```cypher
-- Compare WIF_CAPLA et WIF_BRCAM : quels capteurs en commun, lesquels sont uniques ?
MATCH (f1:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)<-[:HAS_TAG]-(f2:Farm {name: "WIF_BRCAM"})
RETURN count(d) AS en_commun;
-- Capteurs uniques a WIF_CAPLA
MATCH (f1:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
WHERE NOT (:Farm {name: "WIF_BRCAM"})-[:HAS_TAG]->(d)
RETURN d.name AS capteur_unique_capla;
```

### Niveau 1 : Les SignalTypes (14 grandeurs physiques)

C'est le premier filtre : quel type de grandeur physique on cherche ?

```cypher
-- Voir tous les types de signaux et combien de mesures chacun contient
MATCH (s:SignalType)<-[:IS_TYPE]-(d:DarwinClass)
RETURN s.name AS grandeur_physique, count(d) AS nb_mesures
ORDER BY nb_mesures DESC;
```

Resultat :
```
grandeur_physique   nb_mesures
"other"             262         <-- tout ce qui ne rentre pas dans les categories
"temperature"       185         <-- la plus grande famille "typee"
"status"            167         <-- etats on/off, marche/arret
"voltage"            69         <-- tensions electriques
"power_active"       59         <-- puissances actives
"power_reactive"     54
"energy"             54         <-- compteurs d'energie cumules
"alarm"              53         <-- alarmes et defauts
"current"            48         <-- courants electriques
"angle"              26         <-- angles (pitch, nacelle, yaw)
"irradiance"         13         <-- ensoleillement (parcs solaires)
"frequency"           7         <-- frequence reseau
"wind_speed"          6
"wind_direction"      4
```

### Niveau 2 : Les EntityTypes (170 equipements)

Dans chaque type de signal, on filtre par equipement.
Exemple : "les mesures de temperature **sur une eolienne**"

```cypher
-- Combien de mesures de temperature par equipement ?
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN e.name AS equipement, count(d) AS nb_capteurs_temp
ORDER BY nb_capteurs_temp DESC LIMIT 10;
```

Resultat :
```
equipement          nb_capteurs_temp
"WIND_TURBINE"      74           <-- 74 capteurs de temperature sur une eolienne !
"INVERTER"          42
"ITS"               15
"GENERATOR"         13
"TURBINE"            8
"POWERBLOCK"         7
...
```

On peut aussi voir la repartition des signaux pour un equipement donne :

```cypher
-- Quelle est la "carte d'identite" capteurs d'une eolienne ?
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType)
RETURN s.name AS type_signal, count(d) AS nb
ORDER BY nb DESC;
```

Resultat :
```
type_signal      nb
"temperature"    74      <-- beaucoup de capteurs de temperature
"other"          60
"energy"         29
"angle"          24      <-- les pales, la nacelle
"status"         16
"current"        14
"voltage"        10
"power_active"    6
"wind_speed"      6
"power_reactive"  5
"wind_direction"  4
"alarm"           3
"frequency"       2
"irradiance"      1
```

### Niveau 3 : Les DarwinClass (1007 mesures specifiques)

C'est le capteur precis. On arrive au bout de la hierarchie.

Exemple : les mesures de temperature sur un generateur :

```cypher
-- Les capteurs de temperature du generateur (hierarchie complete)
MATCH (e:EntityType {name: "GENERATOR"})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN d.name AS capteur
ORDER BY d.name;
```

Resultat :
```
capteur
"BearingShellOilTemperatureLowerGenerator"    <-- huile palier bas
"BearingShellOilTemperatureUpperGenerator"    <-- huile palier haut
"BearingShellTemperatureGenerator"             <-- palier general
"BearingShellTemperatureGeneratorDownstream1"  <-- palier aval 1
"BearingShellTemperatureGeneratorDownstream2"  <-- palier aval 2
"BearingShellTemperatureGeneratorUpstream1"    <-- palier amont 1
"BearingShellTemperatureGeneratorUpstream2"    <-- palier amont 2
"BearingShellTemperatureLowerGenerator"        <-- palier inferieur
"BearingShellTemperatureLowerGeneratorBearing"
"BearingShellTemperatureUpperGenerator"
"BearingShellTemperatureUpperGeneratorBearing"
"MainThrustBearingTemperature"                 <-- palier de butee
"OilTemperatureGenerator"                      <-- huile generateur
```

On voit que la plupart sont des temperatures de **paliers** (Bearing).
C'est logique : les paliers du generateur sont des points critiques
qui surchauffent quand il y a un probleme mecanique.

---

## Les familles (bonus)

En plus du SignalType, chaque DarwinClass peut avoir une **famille** plus fine.
C'est un regroupement fonctionnel.

```cypher
-- Les familles de mesures sur une eolienne
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
WHERE d.family IS NOT NULL
RETURN d.family AS famille, count(d) AS nb
ORDER BY nb DESC;
```

Resultat :
```
famille        nb
"temperature"  36
"status"       12
"other"        11
"power"        10
"voltage"       9
"current"       9
"pressure"      6     <-- pressions hydrauliques
"wind"          6     <-- vent (vitesse + direction)
"pitch"         6     <-- calage des pales
"energy"        5
```

---

## Comment naviguer dans la hierarchie

### Du general vers le precis (top-down)

```
"Je cherche des temperatures sur le parc WIF_CAPLA"
    → Farm = WIF_CAPLA
        → SignalType = temperature
            → EntityType = WIND_TURBINE (74 mesures temp)
                → "Autour du palier"
                    → DarwinClass = BearingShellTemperature... (8 capteurs)
```

```cypher
-- Top-down : de la ferme -> temperature -> eolienne -> palier
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
WHERE d.name CONTAINS "Bearing"
RETURN d.name AS capteur;
```

### Du precis vers le general (bottom-up)

```
"C'est quoi BearingShellTemperatureGenerator ?"
    → DarwinClass (temperature du palier du generateur)
        → SignalType = temperature
        → EntityType = GENERATOR (et aussi WIND_TURBINE)
        → Farm = WIF_CAPLA, WIF_BRCAM, ... (les fermes qui ont ce capteur)
```

```cypher
-- Bottom-up : a partir d'une mesure, trouver son signal, ses equipements et ses fermes
MATCH (d:DarwinClass {name: "BearingShellTemperatureGenerator"})
MATCH (d)-[:IS_TYPE]->(s:SignalType)
MATCH (e:EntityType)-[:HAS_CLASS]->(d)
OPTIONAL MATCH (f:Farm)-[:HAS_TAG]->(d)
RETURN d.name AS mesure, s.name AS type_signal, collect(DISTINCT e.name) AS equipements, count(DISTINCT f) AS nb_fermes;
```

### Croisement (lateral)

```
"Quels capteurs sont communs entre une eolienne et un onduleur ?"
```

```cypher
MATCH (e1:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)<-[:HAS_CLASS]-(e2:EntityType {name: "INVERTER"})
RETURN d.name AS mesure_commune, d.signal_type AS type
ORDER BY d.signal_type, d.name;
```

---

## Comment ca s'assemble (vue graphe)

```
    Farm                        SignalType
   / | \                       /    |     \
WIF_  SOF_  GPH_        temperature  voltage  current  ...
  |     |                  /    \       |
  |     |     WIND_TURBINE  GENERATOR  INVERTER  ...     <-- EntityType
  |     |        |    |        |          |
   \    |       /    /        /          /
    HAS_TAG    HAS_CLASS   HAS_CLASS  HAS_CLASS
       \      /          /          /
        [DarwinClass]  [DarwinClass]  [DarwinClass]
           |
           |-- GeneratorWindingL1Temperature
           |-- NacelleTemperature
           |-- GearOilTemperature
           |-- MainBearingTemperatureRotorEnd
           |-- TransformerOilTemperature
           |-- ...
```

Un meme capteur peut etre sur **plusieurs equipements** :
- ActivePower est sur WIND_TURBINE, INVERTER, GRID_STATION, SOLARFARM...

Un meme capteur peut etre sur **plusieurs fermes** :
- ActivePower est observe sur la majorite des 788 fermes

```cypher
-- Sur combien d'equipements est ActivePower ?
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass {name: "ActivePower"})
RETURN count(e) AS nb_equipements, collect(e.name) AS liste;

-- Sur combien de fermes est ActivePower ?
MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass {name: "ActivePower"})
RETURN count(f) AS nb_fermes;
```

---

## Les chiffres cles

| | Nombre |
|---|---|
| Fermes (sites physiques) | **788** |
| Types d'equipements | **170** |
| Mesures (DarwinClass) | **1007** |
| Types de signaux | **14** |
| Liens equipement -> mesure (HAS_CLASS) | **2136** |
| Liens ferme -> mesure (HAS_TAG) | variable par ferme |
| Synonymes (typos corrigees) | **24** |

### Repartition des fermes par technologie

| Technologie | Nb de fermes |
|---|---|
| Eolien (WIF_) | 452 |
| Solaire (SOF_) | 289 |
| Hydraulique (GPH_) | 28 |
| Autre (BAF_ etc.) | 19 |

### Top 5 des equipements (par nombre de mesures)

| Equipement | Nb de mesures |
|---|---|
| WIND_TURBINE (eolienne) | 254 |
| INVERTER (onduleur) | 254 |
| ITS (tableau de commande) | 190 |
| GRID_STATION (poste livraison) | 154 |
| POWERBLOCK (bloc de puissance) | 123 |

### Repartition des types de signaux sur une eolienne

| Signal | Nb de mesures |
|---|---|
| temperature | 74 |
| other | 60 |
| energy | 29 |
| angle | 24 |
| status | 16 |
| current | 14 |
| voltage | 10 |
| power_active | 6 |
| wind_speed | 6 |

---

## Un exemple concret de bout en bout

Un technicien arrive sur le parc eolien **WIF_CAPLA**. L'eolienne WT03 vibre anormalement.

**Sans Darwin** : il doit chercher dans les tags SCADA bruts du fabricant,
qui ressemblent a `WT03.DRV.VIB_X_UPPER_BRG` ou `T3_VibrationRadialSupport`.
Incomprehensible sans le manuel du fabricant.

**Avec Darwin** : il demande "quels capteurs de vibration sur WIF_CAPLA ?"

```cypher
MATCH (f:Farm {name: "WIF_CAPLA"})-[:HAS_TAG]->(d:DarwinClass)
WHERE d.name CONTAINS "Vibration"
RETURN d.name AS capteur;
```

Reponse Darwin :
- VibrationsPositionRadialTurbine
- VibrationsSpeedAxialTurbineBearing
- VibrationsPositionAxialDisplacementX
- ...

Ces noms sont les memes **quel que soit le fabricant, quel que soit le parc**.
Le technicien sait exactement quoi chercher.

---

## Les synonymes

Parfois, deux noms Darwin designent la meme chose (typo ou variante) :

| Alias (erreur) | Nom correct | Raison |
|---|---|---|
| CommissioningCummulatedActiveEnergy | CommissioningCumulatedActiveEnergy | Typo : double 'm' |
| EarthingSwitchOpen | EarthingSwitchOpened | Variante : Open vs Opened |

Darwin les relie par un lien **EQUIVALENT** pour eviter la confusion.

---

## En resume

```
Darwin = un dictionnaire universel pour les capteurs SCADA d'Engie

4 concepts :
  - Farm        = site physique (WIF_CAPLA, SOF_PEINT, GPH_BRCAB...)
  - EntityType  = type d'equipement (WIND_TURBINE, GENERATOR...)
  - DarwinClass = nom de la mesure (ActivePower, GearOilTemperature...)
  - SignalType  = grandeur physique (temperature, voltage, current...)

3 relations centrales :
  Farm      --HAS_TAG-->   DarwinClass   (ce qu'on observe sur ce site)
  EntityType --HAS_CLASS--> DarwinClass   (ce qu'un equipement peut mesurer)
  DarwinClass --IS_TYPE-->  SignalType    (la grandeur physique mesuree)

Interet :
  Un seul langage pour tous les parcs, tous les fabricants, tous les pays
```

---

## Et dans Neo4j ?

Tout ca est stocke dans un graphe Neo4j avec le schema suivant :

**Noeuds :**
- `(:Farm)` -- 788 sites physiques (proprietes : name, technology, n_tags, n_classes)
- `(:EntityType)` -- 170 types d'equipements (propriete : name)
- `(:DarwinClass)` -- 1007 mesures (proprietes : name, signal_type, family)
- `(:SignalType)` -- 14 grandeurs physiques (propriete : name)

**Relations :**
- `(:Farm)-[:HAS_TAG]->(:DarwinClass)` -- les mesures observees sur un site
- `(:EntityType)-[:HAS_CLASS]->(:DarwinClass)` -- les mesures d'un equipement
- `(:DarwinClass)-[:IS_TYPE]->(:SignalType)` -- la grandeur physique d'une mesure
- `(:DarwinClass)-[:EQUIVALENT]->(:DarwinClass)` -- synonymes/typos

On peut l'interroger :

```cypher
-- Quels capteurs sur une eolienne ?
MATCH (e:EntityType {name: "WIND_TURBINE"})-[:HAS_CLASS]->(d:DarwinClass)
RETURN d.name, d.signal_type;

-- Quels equipements mesurent la temperature ?
MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {name: "temperature"})
RETURN DISTINCT e.name;

-- Tout ce qui concerne les roulements
MATCH (d:DarwinClass) WHERE d.name CONTAINS "Bearing"
RETURN d.name;

-- Combien de capteurs par ferme eolienne ? (top 10)
MATCH (f:Farm)-[:HAS_TAG]->(d:DarwinClass)
WHERE f.technology = "wind"
RETURN f.name AS ferme, count(d) AS nb_capteurs
ORDER BY nb_capteurs DESC LIMIT 10;
```

Voir `MODOP_NEO4J.md` pour les details d'acces et plus d'exemples.
