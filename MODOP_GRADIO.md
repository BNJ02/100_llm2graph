# Mode operatoire Gradio -- Farm Inter Xpress

## C'est quoi ?

Interface web pour interroger la taxonomie Darwin en langage naturel.
Le technicien pose une question, le LLM genere du Cypher, Neo4j retourne
les resultats, et un diagramme SVG interactif de l'equipement s'affiche.

```
[Technicien] → [Gradio] → [LLM vLLM] → [Cypher] → [Neo4j] → [Resultats + SVG]
```

---

## Acces

| | Valeur |
|---|---|
| **URL** | http://192.168.80.211:7860 |
| **Docker** | Container `gradio-darwin` dans l'incus engie |
| **Config** | `/srv/engie_ext/100_llm2graph/50_docker/gradio/` |

---

## Fonctionnement

### Pipeline

1. Le technicien tape une question en francais
2. La question est envoyee au LLM (vLLM) qui retourne un JSON :
   ```json
   {
     "cypher": ["requete 1", "requete 2"],
     "answer": "Reponse en francais pour le technicien",
     "entities": ["GENERATOR", "WIF_CAPLA"]
   }
   ```
3. Les requetes Cypher sont executees sur Neo4j (une ou plusieurs)
4. L'interface affiche :
   - La reponse en langage naturel du LLM
   - Le tableau des resultats Neo4j
   - Les diagrammes SVG interactifs des entites mentionnees

### Format de reponse du LLM

Le LLM doit retourner un JSON avec 3 champs :

| Champ | Type | Description |
|-------|------|-------------|
| `cypher` | liste de strings | La ou les requetes Cypher a executer sur Neo4j |
| `answer` | string | Reponse en francais pour le technicien, avec conseils pratiques |
| `entities` | liste de strings | Noms exacts des EntityType ou Farm pour les diagrammes SVG |

Exemples de noms valides dans `entities` :
- EntityType : `WIND_TURBINE`, `GENERATOR`, `INVERTER`, `TRANSFORMER`
- Farm : `WIF_CAPLA`, `SOF_PEINT`, `GPH_BRCAB`

Si le LLM retourne du Cypher brut (pas de JSON), le fallback l'accepte
et detecte les entites automatiquement.

### Mode fallback (LLM indisponible)

Si vLLM ne repond pas, l'app detecte des patterns dans la question et
genere le Cypher directement (sans LLM). Les 3 exemples cliquables
fonctionnent toujours, meme sans LLM.

Patterns reconnus en fallback :
- Nom de ferme (WIF_CAPLA, SOF_PEINT...) + type de signal
- Type d'equipement (eolienne, generateur...) + type de signal
- Questions sur les fermes par technologie
- Questions sur les types d'equipements

### Diagramme SVG

Le diagramme montre l'equipement ou la ferme au centre, entoure de
ses types de signaux (cercles colores), chacun avec la liste des mesures.

Controles :
- **Molette** = zoom in/out
- **Clic + glisser** = deplacer
- **Double-clic** = reset vue
- **Icones** en bas a droite = zoom +/-, fit, reset

---

## Fichiers

```
/srv/engie_ext/100_llm2graph/50_docker/gradio/
  docker-compose.yml    # Config Docker
  Dockerfile            # Image Python + deps
  main.py               # Code Gradio complet
  requirements.txt      # gradio, neo4j, httpx, openai
```

---

## Demarrer / Arreter

```bash
# Demarrer
cd /srv/engie_ext/100_llm2graph/50_docker/gradio
docker compose up -d

# Arreter
docker compose down

# Logs
docker logs gradio-darwin -f

# Rebuild apres modif du code
docker compose up -d --build
```

---

## Modifier l'interface

1. Editer `main.py` dans `/srv/engie_ext/100_llm2graph/50_docker/gradio/`
2. Rebuild : `docker compose up -d --build`
3. Rafraichir le navigateur

Le fichier `main.py` contient :
- La config (Neo4j, vLLM, system prompt)
- Le generateur SVG
- Le pipeline question → Cypher → resultats
- Le fallback quand le LLM est down
- L'interface Gradio

---

## Changer le modele LLM

Le modele utilise est defini par la variable d'environnement `VLLM_MODEL`
dans le `docker-compose.yml`. Pour changer :

1. Editer `docker-compose.yml` :
   ```yaml
   environment:
     - VLLM_MODEL=/models/votre_nouveau_modele
   ```
2. S'assurer que vLLM sert ce modele (voir MODOP_VLLM.md)
3. `docker compose up -d`

---

## Variables d'environnement

| Variable | Defaut | Description |
|----------|--------|-------------|
| `NEO4J_URI` | bolt://192.168.80.211:7687 | URI Neo4j |
| `NEO4J_USER` | neo4j | User Neo4j |
| `NEO4J_PASSWORD` | darwin2026 | Password Neo4j |
| `VLLM_URL` | http://192.168.80.211:8100/v1 | URL vLLM |
| `VLLM_MODEL` | /models/qwen25-0.5b-instruct | Modele vLLM |

---

## Couleurs des types de signaux

| Signal | Couleur |
|--------|---------|
| temperature | rouge |
| voltage | orange |
| current | orange fonce |
| power_active | vert |
| power_reactive | vert clair |
| energy | turquoise |
| status | bleu |
| alarm | rouge fonce |
| angle | violet |
| wind_speed | turquoise clair |
| frequency | bleu fonce |
| irradiance | jaune |
| other | gris |
