# Projet Text-to-Cypher — Assistant Darwin pour techniciens énergie renouvelable

## Contexte
Projet de groupe (5 personnes, 1 journée) pour le cours LLMOps. Objectif : un assistant conversationnel qui traduit des questions en langage naturel en requêtes Cypher sur la taxonomie Darwin (~1000 classes, 170 entity types, 15 signal types, 3400 edges).

**Ce qui existe déjà :**
- Taxonomie Darwin V5d complète dans `data/darwin_graph_v5d_completed.json` (1007 classes, 3399 crossings)
- Scripts de chargement graphe existants (Apache AGE) dans `pipeline_0/stage4_expert/load_darwin_graph_age.py`
- Un graph agent prototype dans `pipeline_0/evaluation/test_graph_agent.py`
- Qwen3-8B + 2 LoRA fine-tunés (scada-expert, scada-b2) dans `models/`
- 2× RTX 3090 sur corrin, vLLM et Ollama déjà configurés (containers existants, juste à relancer)
- Incus 705-projet avec Docker interne

**Contrainte critique :** le fine-tuning du LLM text-to-Cypher est le chemin critique — il faut le lancer le plus tôt possible (dès le weekend) car ça prend des heures d'entraînement.

## Architecture cible

```
Chemin principal (technicien) :
  [Utilisateur] → [Interface Gradio]
                          ↓
                [LLM fine-tuné (Qwen) via vLLM]  ← appel API direct
                "Quels capteurs sur un roulement ?" → MATCH (e:EntityType...)
                          ↓
                [Neo4j exécute le Cypher]
                          ↓
                [Résultat formaté + Cypher affiché]
                          ↓
                [Langfuse trace chaque appel]

Chemin bonus (agent avancé) :
  [LLM riche (Claude/GPT)] → appelle le MCP Server "Darwin Expert"
                                      ↓
                            [MCP Server = LLM fine-tuné + Neo4j encapsulés]
                                      ↓
                            Résultat structuré renvoyé au LLM riche
                            → prépare un plan d'intervention complet

Le MCP wrappe le PIPELINE COMPLET (Qwen fine-tuné + Neo4j), pas juste la DB.
Un LLM riche peut l'utiliser comme "skill" pour des tâches complexes
(ex: "prépare l'intervention sur la turbine WT03 qui vibre").
```

**Stack complète :**
- **Neo4j** : base de données graphe Darwin
- **vLLM** : sert le Qwen fine-tuné (GPU 0)
- **API Python** : pipeline LLM → Neo4j (appel direct, simple)
- **MCP Server "Darwin Expert"** : wrappe le pipeline complet comme skill pour LLMs externes
- **Langfuse** : observabilité LLM (traces, évaluation, métriques)
- **Gradio** : interface utilisateur
- **MLflow** : tracking du fine-tuning (déjà en place)

## Répartition des tâches (5 personnes)

### Julien — Infra & Architecture (préparation + jour J)
**Travail de préparation (Claude Code fait le gros du travail) :**
- [ ] Déployer Neo4j (Docker sur corrin)
- [ ] Adapter `load_darwin_graph_age.py` → script de chargement Neo4j
- [ ] Charger Darwin V5d complet (1007 classes, 3399 edges, 33 synonymes)
- [ ] Déployer Langfuse (ClickHouse + langfuse-worker + langfuse-web, réutiliser PostgreSQL et Valkey existants)
- [ ] Créer le MCP Server "Darwin Expert" (wrappe le pipeline LLM fine-tuné + Neo4j comme skill pour LLMs externes)
- [ ] Vérifier que vLLM est prêt (container existant, juste à relancer le jour J)

**Jour J :**
- `docker start vllm` avec le modèle LoRA fine-tuné
- Intégration finale, debugging, backup si un composant tombe

### Personne 2 — Dataset SFT + Fine-tuning comparatif (CHEMIN CRITIQUE)
**Travail de préparation (Claude Code génère le dataset et lance les fine-tunings) :**
- [ ] Claude Code génère 300-500 paires (question NL, requête Cypher)
  - Catégories : exploration équipements, recherche mesures, recherche inversée, filtrage, agrégation, navigation graphe
  - Basé sur le schéma Neo4j réel (EntityType, DarwinClass, SignalType, HAS_CLASS, IS_TYPE, EQUIVALENT)
- [ ] Claude Code formate en JSONL pour SFT
- [ ] **3 stratégies de fine-tuning à comparer :**

| Stratégie | Modèle | Méthode | GPU | Temps estimé |
|-----------|--------|---------|-----|-------------|
| A — Petit complet | Qwen2.5-1.5B | Full fine-tuning | RTX 3090 (24 Go) | ~30 min |
| B — LoRA sur 8B | Qwen2.5-7B | LoRA r=16 | RTX 3090 (24 Go) | ~1-2h |
| C — Gros complet | Qwen2.5-14B ou 32B | Full FT ou QLoRA | H100/H200 (vast.ai) | ~2-4h |

- [ ] Évaluation comparative sur jeu de test (50 questions) : Cypher valide %, résultat correct %, latence
- [ ] Tracker les 3 runs dans MLflow pour la comparaison
- La personne supervise et valide les résultats

**Jour J :**
- Présenter la comparaison des 3 approches (tableau + graphiques)
- Servir le meilleur modèle via vLLM

### Personne 3 — Interface web (Gradio) + tests de charge
**Travail de préparation (Claude Code écrit le squelette) :**
- [ ] Claude Code crée le squelette Gradio : champ texte, bouton, zone résultat
- [ ] Affichage : la question, le Cypher généré, le résultat Neo4j formaté
- [ ] Visualisation interactive du sous-graphe (pyvis → HTML intégré dans Gradio via `gr.HTML`)
  - Ex: nœud BEARING au centre, mesures autour (température, vibration...), edges colorés par signal_type
  - Montre l'équipement avec toutes ses mesures possibles en un coup d'œil
- [ ] **Tests de montée en charge** : combien de techniciens peuvent interroger en parallèle ?
  - Script de charge avec `locust` ou `asyncio` (N requêtes simultanées)
  - Mesurer : latence p50/p95, throughput, point de saturation
  - Bottleneck probable : vLLM (GPU) pas Neo4j (graphe petit)
- La personne teste et ajuste le design

**Jour J :**
- Brancher sur vLLM + Neo4j, peaufiner le CSS/UX
- Présenter les résultats de charge (ex: "10 techniciens simultanés, p95 < 3s")

### Personne 4 — Intégration Neo4j (API + post-traitement)
**Travail de préparation (Claude Code écrit le pipeline) :**
- [ ] Claude Code écrit le script : recevoir le Cypher du LLM → exécuter sur Neo4j → formater le résultat
- [ ] Gestion d'erreur : si le Cypher est invalide, retry avec correction ou message propre
- [ ] Optionnel : enrichir la réponse (méta-données, unités, descriptions)
- La personne teste et valide

**Jour J :**
- Pipeline complet question → Cypher → exécution → réponse

### Personne 5 — Évaluation + Présentation
**Travail de préparation (Claude Code prépare les tests) :**
- [ ] Claude Code génère 50 questions de test avec réponses attendues
- [ ] Claude Code écrit le script d'évaluation : Cypher valide ? Résultat correct ? Temps de réponse ?
- [ ] La personne prépare le squelette de slides

**Jour J :**
- Lancer les métriques, préparer la démo live, finaliser les slides

## Données existantes à utiliser

| Fichier | Contenu | Usage |
|---------|---------|-------|
| `data/darwin_graph_v5d_completed.json` | Graphe complet (1007 cls, 3399 edges) | Charger dans Neo4j |
| `data/darwin_synonym_equivalences_v5d.json` | 33 groupes de synonymes | Edges EQUIVALENT |
| `data/darwin_decomposition.json` | 653 mesures avec familles | Enrichir les nœuds |
| `pipeline_0/stage4_expert/load_darwin_graph_age.py` | Script chargement AGE | Adapter pour Neo4j |
| `pipeline_0/stage4_expert/darwin_graph_db.py` | Classe Python queries | Patterns Cypher à réutiliser |
| `pipeline_0/evaluation/test_graph_agent.py` | Agent graph existant | Référence pour prompts |
| `pipeline_02/data/class_to_idx_v5d.json` | 645 classes validées | Liste de référence |

## Schéma Neo4j

```
(:EntityType {name})
  -[:HAS_CLASS {signal_type, source, count}]->
(:DarwinClass {name, signal_type, family})
  -[:IS_TYPE]->
(:SignalType {name})

(:DarwinClass)-[:EQUIVALENT {reason}]->(:DarwinClass)
```

- ~170 EntityType, ~1007 DarwinClass, ~15 SignalType
- ~3399 HAS_CLASS, ~1007 IS_TYPE, ~100 EQUIVALENT

## Timeline

```
Travail de préparation (dimanche soir → veille jour J) :
  Claude Code : dataset SFT généré, fine-tuning lancé, scripts écrits
  Julien : Neo4j up + données chargées, vLLM prêt
  Équipe : relecture, validation, slides squelette

Jour J :
  Matin : Intégration (brancher front ↔ vLLM ↔ Neo4j)
  Après-midi : Tests, démo, présentation
```

## Option 2ème démonstrateur (si temps)
Utiliser le 2ème GPU pour servir un autre LLM sur un autre cas d'usage (ex: GraphRAG contrats Covea). Même architecture, autre domaine → montre la généricité de l'approche.

## Vérification
- Le Cypher généré est-il syntaxiquement valide ?
- Exécuté sur Neo4j, retourne-t-il des résultats ?
- Les résultats correspondent-ils à la réponse attendue ?
- Temps de réponse < 3 secondes end-to-end ?
- Démo live qui tourne sans crash pendant 10 minutes ?
