import os
import re
import math
import json
import base64
import time
import gradio as gr
import httpx
from neo4j import GraphDatabase
from openai import OpenAI

# --- Configuration ---
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://192.168.80.211:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "darwin2026")
VLLM_URL = os.getenv("VLLM_URL", "http://192.168.80.211:8200/v1")
VLLM_MODEL = os.getenv("VLLM_MODEL", "/models/darwin_text2cypher_D_qwen3_8b_merged_v5")

AGENT_API_URL = os.getenv("AGENT_API_URL", "http://localhost:8400")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
llm = OpenAI(base_url=VLLM_URL, api_key="dummy")

SYSTEM_PROMPT = (
    "Tu es un assistant expert en taxonomie SCADA Darwin pour les energies "
    "renouvelables. Tu traduis les questions de techniciens en requetes "
    "Cypher sur un graphe Neo4j et tu formules une reponse claire.\n\n"
    "Schema du graphe :\n"
    "(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> "
    "(:DarwinClass {name, signal_type, family})\n"
    "(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass)\n"
    "(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})\n"
    "(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)\n\n"
    "Nodes :\n"
    "- Farm (788) : parc eolien/solaire/hydro/batterie. Proprietes: name "
    "(ex: WIF_CAPLA), technology (WIND/SOLAR/HYDRO/BATTERY/OTHER), n_tags, "
    "n_classes.\n"
    "  Prefixes: WIF_=eolien, SOF_=solaire, GPH_=hydro, BAF_=batterie.\n"
    "- EntityType (170) : type d'equipement (WIND_TURBINE, INVERTER, "
    "GENERATOR...).\n"
    "- DarwinClass (1007) : mesure/capteur (ActivePower, "
    "BearingTemperature...).\n"
    "- SignalType (14) : categorie physique (temperature, voltage, alarm...).\n\n"
    "Relations :\n"
    "- (:Farm)-[:HAS_TAG]->(:DarwinClass) : la ferme a des tags de cette "
    "mesure. n_tags = nombre de tags.\n"
    "- (:EntityType)-[:HAS_CLASS]->(:DarwinClass) : l'equipement peut avoir "
    "cette mesure.\n"
    "- (:DarwinClass)-[:IS_TYPE]->(:SignalType) : la mesure est de ce type "
    "physique.\n"
    "- (:DarwinClass)-[:EQUIVALENT]->(:DarwinClass) : synonyme/alias.\n\n"
    "Reponds TOUJOURS en JSON avec ce format exact :\n"
    "{\n"
    '  "cypher": ["requete Cypher 1", "requete Cypher 2 (si necessaire)"],\n'
    '  "answer": "Reponse en francais pour le technicien",\n'
    '  "entities": ["ENTITY1", "FARM_NAME"]\n'
    "}\n\n"
    "Regles :\n"
    "- cypher : liste des requetes Cypher a executer (une ou plusieurs)\n"
    "- answer : explication claire et pratique pour un technicien terrain\n"
    "- entities : les EntityType ou Farm mentionnes dans la requete"
)

# Couleurs par signal type
SIGNAL_COLORS = {
    "temperature": "#e74c3c",
    "voltage": "#f39c12",
    "current": "#e67e22",
    "power_active": "#27ae60",
    "power_reactive": "#2ecc71",
    "energy": "#16a085",
    "status": "#3498db",
    "alarm": "#c0392b",
    "angle": "#9b59b6",
    "wind_speed": "#1abc9c",
    "wind_direction": "#17a589",
    "frequency": "#2980b9",
    "irradiance": "#f1c40f",
    "other": "#95a5a6",
}


# --- Neo4j ---
def run_cypher(query, params=None):
    with driver.session() as session:
        result = session.run(query, parameters=params or {})
        return [dict(r) for r in result]


def executer_cypher(cypher):
    try:
        records = run_cypher(cypher)
        return records, None
    except Exception as e:
        err = str(e)
        if "SyntaxError" in err or "syntax" in err.lower():
            return None, (
                f"**Erreur de syntaxe Cypher**\n\n"
                f"```\n{err}\n```\n\n"
                f"Le LLM a genere du Cypher invalide. Essayez de reformuler."
            )
        if "connection" in err.lower() or "refused" in err.lower():
            return None, (
                f"**Neo4j injoignable**\n\n"
                f"Le container `neo4j-darwin` ne repond pas sur `{NEO4J_URI}`.\n"
                f"```\ncd /srv/engie_ext/100_llm2graph/50_docker/neo4j && docker compose up -d\n```"
            )
        return None, f"**Erreur Neo4j :**\n```\n{err}\n```"


# --- LLM (JSON structured output) ---
def parse_llm_json(raw):
    """Parse le JSON retourne par le modele v5. Gere les thinking tokens Qwen3."""
    clean = raw.strip()

    # Supprimer les tokens <think>...</think> de Qwen3
    think_match = re.search(r"</think>\s*(.*)", clean, re.DOTALL)
    if think_match:
        clean = think_match.group(1).strip()

    # Tentative directe
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass

    # Extraire depuis un bloc markdown ```json ... ```
    json_block = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", clean, re.DOTALL)
    if json_block:
        try:
            return json.loads(json_block.group(1))
        except json.JSONDecodeError:
            pass

    # Chercher n'importe quel objet JSON dans la reponse
    json_match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", clean, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except json.JSONDecodeError:
            pass

    return None


def reformuler_resultats(question, records, cypher_used):
    """2eme appel LLM : reformule les resultats Neo4j en reponse naturelle."""
    import httpx

    if not records:
        return "Aucun resultat trouve pour cette question."

    # Formater les resultats pour le LLM (max 30 lignes pour pas exploser le contexte)
    sample = records[:30]
    results_text = json.dumps(sample, ensure_ascii=False, indent=2, default=str)
    if len(records) > 30:
        results_text += f"\n... ({len(records)} resultats au total)"

    prompt = (
        f"Tu es un assistant technique pour des techniciens terrain en energies renouvelables.\n\n"
        f"Le technicien a pose cette question :\n\"{question}\"\n\n"
        f"La requete Cypher executee :\n{cypher_used}\n\n"
        f"Resultats bruts de la base Neo4j :\n{results_text}\n\n"
        f"Donne une reponse claire, concise et utile en francais. "
        f"Resume les resultats de facon pratique pour un technicien terrain. "
        f"Mentionne les chiffres cles et les noms importants. "
        f"Ne dis pas 'Executez la requete Cypher'."
    )

    try:
        response = llm.chat.completions.create(
            model=VLLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=512,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
        raw = response.choices[0].message.content.strip()
        # Nettoyer les thinking tokens si presents
        think_match = re.search(r"</think>\s*(.*)", raw, re.DOTALL)
        if think_match:
            raw = think_match.group(1).strip()
        return raw if raw else None
    except Exception:
        return None


def request_llm(question):
    """Appelle le LLM et retourne (parsed_json, error).
    parsed_json = {"cypher": [...], "answer": "...", "entities": [...]}
    """
    import httpx

    try:
        response = llm.chat.completions.create(
            model=VLLM_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
            temperature=0,
            max_tokens=768,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
    except httpx.ConnectError:
        return None, (
            f"**Connexion refusee sur {VLLM_URL}**\n\n"
            f"Le serveur vLLM ne tourne pas. Lancez-le :\n"
            f"```\ndocker start vllm-darwin\n```\n"
            f"Puis attendez ~30s que le modele charge."
        )
    except httpx.ConnectTimeout:
        return None, (
            f"**Timeout de connexion sur {VLLM_URL}**\n\n"
            f"Le serveur vLLM est peut-etre en train de charger le modele.\n"
            f"Verifiez avec : `docker logs vllm-darwin -f`"
        )
    except httpx.ReadTimeout:
        return None, "**Timeout de lecture** — le modele met trop longtemps."
    except Exception as e:
        err_str = str(e)
        if "Connection refused" in err_str:
            return None, f"**vLLM arrete**\n\n```\ndocker start vllm-darwin\n```"
        if "404" in err_str or "not found" in err_str.lower():
            return None, f"**Modele introuvable : `{VLLM_MODEL}`**\n\n```\ncurl {VLLM_URL}/models\n```"
        return None, f"**Erreur LLM inattendue**\n\n`{err_str}`"

    try:
        raw = response.choices[0].message.content.strip()
    except (IndexError, AttributeError):
        return None, "**Reponse vide du LLM.** Reformulez la question."

    if not raw:
        return None, "**Le LLM a retourne une reponse vide.** Reformulez la question."

    # Parser le JSON structure
    parsed = parse_llm_json(raw)
    if parsed and "cypher" in parsed:
        return parsed, None

    # Fallback : si le modele a retourne du Cypher brut au lieu de JSON
    cypher_text = raw
    if cypher_text.startswith("```"):
        lines = cypher_text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        cypher_text = "\n".join(lines).strip()

    cypher_upper = cypher_text.upper().lstrip()
    if cypher_upper.startswith(("MATCH", "RETURN", "WITH", "CALL")):
        return {"cypher": [cypher_text], "answer": "", "entities": []}, None

    return None, "**Le LLM n'a pas genere de reponse valide.** Essayez de reformuler."


# --- ECharts Graph Visualization ---
def generate_equipment_svg(entity_or_farm):
    """Generate an interactive ECharts force-directed graph for an entity or farm."""
    is_farm = entity_or_farm.startswith(("WIF_", "SOF_", "GPH_", "BAF_", "HYF_"))

    if is_farm:
        records = run_cypher(
            "MATCH (f:Farm {name: $name})-[r:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType) "
            "RETURN s.name AS signal, d.name AS measure, r.n_tags AS n "
            "ORDER BY s.name, d.name",
            {"name": entity_or_farm},
        )
        meta = run_cypher(
            "MATCH (f:Farm {name: $name}) RETURN f.technology AS tech, f.n_tags AS n",
            {"name": entity_or_farm},
        )
        label = entity_or_farm
        sublabel = f"{meta[0]['tech']} — {meta[0]['n']} tags" if meta else ""
    else:
        records = run_cypher(
            "MATCH (e:EntityType {name: $name})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType) "
            "RETURN s.name AS signal, d.name AS measure "
            "ORDER BY s.name, d.name",
            {"name": entity_or_farm},
        )
        label = entity_or_farm
        sublabel = f"{len(records)} mesures"

    if not records:
        return ""

    groups = {}
    for r in records:
        sig = r["signal"]
        groups.setdefault(sig, []).append(r)

    # Build ECharts nodes and links
    nodes = []
    links = []

    # Central node
    nodes.append({
        "name": label,
        "symbolSize": 70,
        "category": 0,
        "itemStyle": {"color": "#1a1a2e", "shadowBlur": 20, "shadowColor": "rgba(26,26,46,0.5)"},
        "label": {"show": True, "fontSize": 15, "fontWeight": "bold", "color": "#fff"},
        "tooltip": sublabel,
    })

    categories = [{"name": label}]
    cat_idx = 1

    for sig, measures in sorted(groups.items(), key=lambda x: -len(x[1])):
        color = SIGNAL_COLORS.get(sig, "#95a5a6")
        categories.append({"name": sig})

        # Signal type node (intermediate)
        sig_node_name = f"{sig} ({len(measures)})"
        nodes.append({
            "name": sig_node_name,
            "symbolSize": 30 + min(len(measures) * 2, 30),
            "category": cat_idx,
            "itemStyle": {"color": color, "shadowBlur": 10, "shadowColor": color + "80"},
            "label": {"show": True, "fontSize": 12, "fontWeight": "bold", "color": "#fff"},
            "tooltip": f"{sig}: {len(measures)} mesures",
        })
        links.append({
            "source": label,
            "target": sig_node_name,
            "lineStyle": {"color": color, "width": 2 + min(len(measures), 6), "opacity": 0.4, "curveness": 0.1},
        })

        # Measure nodes
        for rec in measures:
            m_name = rec["measure"]
            n_tags = rec.get("n", "")
            tooltip_text = f"{m_name}"
            if n_tags:
                tooltip_text += f" — {n_tags} tags"

            nodes.append({
                "name": m_name,
                "symbolSize": 10,
                "category": cat_idx,
                "itemStyle": {"color": color, "opacity": 0.85},
                "label": {"show": False},
                "emphasis": {
                    "label": {"show": True, "fontSize": 13, "fontWeight": "bold", "color": "#333",
                              "backgroundColor": "#ffffffee", "padding": [4, 8], "borderRadius": 4,
                              "shadowBlur": 4, "shadowColor": "rgba(0,0,0,0.15)"},
                    "itemStyle": {"shadowBlur": 15, "shadowColor": color},
                },
                "tooltip": tooltip_text,
            })
            links.append({
                "source": sig_node_name,
                "target": m_name,
                "lineStyle": {"color": color, "width": 1, "opacity": 0.2, "curveness": 0.15},
            })

        cat_idx += 1

    nodes_json = json.dumps(nodes, ensure_ascii=False)
    links_json = json.dumps(links, ensure_ascii=False)
    categories_json = json.dumps(categories, ensure_ascii=False)
    n_signals = len(groups)
    n_measures = len(records)

    html = f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ background:#0d1117; font-family:'Inter','Segoe UI',system-ui,sans-serif; overflow:hidden; }}
  #chart {{ width:100vw; height:100vh; }}
  #header {{
    position:fixed; top:0; left:0; right:0; z-index:10;
    background:linear-gradient(180deg,rgba(13,17,23,0.95) 0%,rgba(13,17,23,0) 100%);
    padding:16px 24px 32px;
  }}
  #header h1 {{ font-size:20px; font-weight:600; color:#e6edf3; letter-spacing:-0.3px; }}
  #header p {{ font-size:13px; color:#7d8590; margin-top:4px; }}
  #legend {{
    position:fixed; bottom:16px; left:50%; transform:translateX(-50%); z-index:10;
    display:flex; gap:12px; flex-wrap:wrap; justify-content:center;
    background:rgba(13,17,23,0.85); backdrop-filter:blur(8px);
    padding:10px 20px; border-radius:12px; border:1px solid rgba(255,255,255,0.06);
  }}
  .legend-item {{ display:flex; align-items:center; gap:6px; font-size:12px; color:#7d8590; }}
  .legend-dot {{ width:10px; height:10px; border-radius:50%; }}
  #hint {{
    position:fixed; top:60px; right:20px; z-index:10;
    font-size:11px; color:#484f58; line-height:1.6;
  }}
</style>
</head><body>
<div id="header">
  <h1>{label}</h1>
  <p>{sublabel} — {n_signals} types de signaux, {n_measures} mesures</p>
</div>
<div id="hint">
  Scroll = zoom<br>
  Clic + glisser = deplacer<br>
  Survol = details<br>
  Clic noeud = figer
</div>
<div id="chart"></div>
<div id="legend"></div>
<script>
var chart = echarts.init(document.getElementById('chart'), null, {{renderer:'canvas'}});

var nodes = {nodes_json};
var links = {links_json};
var categories = {categories_json};

var option = {{
  tooltip: {{
    trigger: 'item',
    backgroundColor: 'rgba(13,17,23,0.92)',
    borderColor: 'rgba(255,255,255,0.08)',
    textStyle: {{ color: '#e6edf3', fontSize: 13 }},
    padding: [10, 14],
    extraCssText: 'border-radius:8px;backdrop-filter:blur(8px);box-shadow:0 8px 32px rgba(0,0,0,0.4);',
    formatter: function(p) {{
      if (p.dataType === 'node') return '<b>' + p.name + '</b>' + (p.data.tooltip ? '<br/><span style="color:#7d8590">' + p.data.tooltip + '</span>' : '');
      return '';
    }}
  }},
  animationDuration: 1500,
  animationEasingUpdate: 'quinticInOut',
  series: [{{
    type: 'graph',
    layout: 'force',
    data: nodes,
    links: links,
    categories: categories,
    roam: true,
    draggable: true,
    force: {{
      repulsion: [200, 600],
      gravity: 0.04,
      edgeLength: [80, 250],
      friction: 0.15,
      layoutAnimation: true,
    }},
    emphasis: {{
      focus: 'adjacency',
      blurScope: 'global',
      lineStyle: {{ width: 3, opacity: 0.8 }},
    }},
    blur: {{
      itemStyle: {{ opacity: 0.08 }},
      lineStyle: {{ opacity: 0.03 }},
    }},
    lineStyle: {{ curveness: 0.15 }},
    label: {{ position: 'right', distance: 8 }},
    scaleLimit: {{ min: 0.3, max: 8 }},
  }}]
}};

chart.setOption(option);
window.addEventListener('resize', function() {{ chart.resize(); }});

// Build legend
var colors = {json.dumps(SIGNAL_COLORS, ensure_ascii=False)};
var legendEl = document.getElementById('legend');
categories.slice(1).forEach(function(c) {{
  var color = colors[c.name] || '#95a5a6';
  var item = document.createElement('div');
  item.className = 'legend-item';
  item.innerHTML = '<div class="legend-dot" style="background:' + color + '"></div>' + c.name;
  legendEl.appendChild(item);
}});
</script>
</body></html>"""

    b64 = base64.b64encode(html.encode()).decode()
    return (f'<iframe src="data:text/html;base64,{b64}" '
            f'style="width:100%;height:750px;border:1px solid rgba(255,255,255,0.06);border-radius:12px;background:#0d1117;" '
            f'sandbox="allow-scripts"></iframe>')


# --- Fallback Cypher (quand le LLM est indisponible) ---
def generate_fallback_cypher(question):
    q = question.lower()
    farm_match = re.search(r'\b([A-Z]{2,3}_[A-Z]{3,})\b', question)

    entity_map = {
        "eolienne": "WIND_TURBINE", "turbine": "TURBINE",
        "onduleur": "INVERTER", "generateur": "GENERATOR",
        "transformateur": "TRANSFORMER", "transfo": "TRANSFORMER",
        "station meteo": "WEATHER_STATION", "meteo": "WEATHER_STATION",
        "poste": "GRID_STATION", "batterie": "BATTERY_BANK",
    }

    signal_map = {
        "temperature": "temperature", "temp": "temperature",
        "alarme": "alarm", "alarm": "alarm",
        "tension": "voltage", "voltage": "voltage",
        "courant": "current", "current": "current",
        "vibration": "other", "pression": "other",
    }

    entity = None
    for kw, et in entity_map.items():
        if kw in q:
            entity = et
            break

    signal = None
    for kw, st in signal_map.items():
        if kw in q:
            signal = st
            break

    if farm_match and ("produit" in q or "production" in q or "panne" in q):
        return (f'MATCH (f:Farm {{name: "{farm_match.group(1)}"}})-[r:HAS_TAG]->(d:DarwinClass)\n'
                f'WHERE d.signal_type IN ["power_active", "power_reactive", "status", "alarm", "wind_speed"]\n'
                f'RETURN d.name AS capteur, d.signal_type AS type, r.n_tags AS n_tags\n'
                f'ORDER BY d.signal_type, d.name;')

    if farm_match and signal:
        return (f'MATCH (f:Farm {{name: "{farm_match.group(1)}"}})-[r:HAS_TAG]->(d:DarwinClass)'
                f'-[:IS_TYPE]->(s:SignalType {{name: "{signal}"}})\n'
                f'RETURN d.name AS mesure, r.n_tags AS n_tags ORDER BY d.name;')

    if farm_match:
        return (f'MATCH (f:Farm {{name: "{farm_match.group(1)}"}})-[r:HAS_TAG]->(d:DarwinClass)\n'
                f'RETURN d.name AS mesure, d.signal_type AS type, r.n_tags AS n_tags\n'
                f'ORDER BY d.signal_type, d.name;')

    if entity and signal:
        return (f'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)'
                f'-[:IS_TYPE]->(s:SignalType {{name: "{signal}"}})\n'
                f'RETURN d.name AS mesure ORDER BY d.name;')

    if entity:
        return (f'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)\n'
                f'RETURN d.name AS mesure, d.signal_type AS type\n'
                f'ORDER BY d.signal_type, d.name;')

    if "ferme" in q and ("combien" in q or "technologie" in q or "liste" in q):
        return ('MATCH (f:Farm)\n'
                'RETURN f.technology AS technologie, count(f) AS nombre\n'
                'ORDER BY nombre DESC;')

    if "equipement" in q or "type" in q:
        return ('MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)\n'
                'RETURN e.name AS equipement, count(d) AS nb_mesures\n'
                'ORDER BY nb_mesures DESC LIMIT 20;')

    return None


def detect_entity_fallback(question):
    """Fallback pour detecter une entite quand le LLM ne fournit pas entities."""
    farm_match = re.search(r'\b([A-Z]{2,3}_[A-Z]{3,})\b', question)
    if farm_match:
        name = farm_match.group(1)
        check = run_cypher("MATCH (f:Farm {name: $n}) RETURN f.name", {"n": name})
        if check:
            return name

    for kw, et in [
        ("eolienne", "WIND_TURBINE"), ("turbine", "TURBINE"),
        ("onduleur", "INVERTER"), ("generateur", "GENERATOR"),
        ("transformateur", "TRANSFORMER"), ("station meteo", "WEATHER_STATION"),
        ("poste", "GRID_STATION"), ("batterie", "BATTERY_BANK"),
    ]:
        if kw in question.lower():
            return et

    return None


# --- Pipeline ---
def traiter_question(question):
    """Returns (natural_response, svg, cypher, detail_table)"""
    if not question.strip():
        return "Posez une question.", "", "", ""

    # 1. Appel LLM → JSON structure {cypher, answer, entities}
    parsed, err = request_llm(question)
    if err:
        # LLM indisponible → fallback pattern matching
        cypher = generate_fallback_cypher(question)
        if not cypher:
            entity = detect_entity_fallback(question)
            svg = generate_equipment_svg(entity) if entity else ""
            return err, svg, "", ""
        # Executer le fallback
        records, exec_err = executer_cypher(cypher)
        if exec_err or not records:
            entity = detect_entity_fallback(question)
            svg = generate_equipment_svg(entity) if entity else ""
            return exec_err or "Aucun resultat.", svg, cypher, ""
        # Pas de reponse naturelle en mode fallback
        natural = f"**{len(records)} resultats trouves.** *(mode fallback — LLM indisponible)*"
        entity = detect_entity_fallback(question)
        svg = generate_equipment_svg(entity) if entity else ""
        keys = list(records[0].keys())
        header = "| " + " | ".join(keys) + " |"
        sep = "| " + " | ".join(["---"] * len(keys)) + " |"
        rows = ["| " + " | ".join(str(r.get(k, "")) for k in keys) + " |" for r in records[:50]]
        table = header + "\n" + sep + "\n" + "\n".join(rows)
        return natural, svg, cypher, table

    # 2. Extraire les champs du JSON
    cypher_list = parsed.get("cypher", [])
    answer = parsed.get("answer", "")
    entities = parsed.get("entities", [])

    if isinstance(cypher_list, str):
        cypher_list = [cypher_list]

    # 3. Executer chaque requete Cypher
    all_records = []
    first_cypher = ""
    for cypher_query in cypher_list:
        if not cypher_query.strip():
            continue
        if not first_cypher:
            first_cypher = cypher_query
        records, exec_err = executer_cypher(cypher_query)
        if exec_err:
            # Tenter le fallback si le Cypher du LLM echoue
            fallback = generate_fallback_cypher(question)
            if fallback:
                records, fb_err = executer_cypher(fallback)
                if records:
                    first_cypher = fallback
                    all_records.extend(records)
                    continue
            entity = entities[0] if entities else detect_entity_fallback(question)
            svg = generate_equipment_svg(entity) if entity else ""
            return exec_err, svg, cypher_query, ""
        if records:
            all_records.extend(records)

    # 4. Reponse en langage naturel (2eme appel LLM avec les resultats)
    cypher_display = "\n\n".join(cypher_list) if cypher_list else first_cypher
    if all_records:
        natural = reformuler_resultats(question, all_records, cypher_display)
        if not natural:
            natural = f"**{len(all_records)} resultats trouves.**"
    else:
        natural = "Aucun resultat. Essayez de reformuler."

    # 5. SVG — utiliser les entites du JSON, sinon fallback
    svg = ""
    for ent in entities:
        if ent:
            svg = generate_equipment_svg(ent)
            if svg:
                break
    if not svg:
        entity = detect_entity_fallback(question)
        if entity:
            svg = generate_equipment_svg(entity)

    # 6. Tableau de details
    table = ""
    if all_records:
        keys = list(all_records[0].keys())
        header = "| " + " | ".join(keys) + " |"
        sep = "| " + " | ".join(["---"] * len(keys)) + " |"
        rows = []
        for r in all_records[:50]:
            row = "| " + " | ".join(str(r.get(k, "")) for k in keys) + " |"
            rows.append(row)
        table = header + "\n" + sep + "\n" + "\n".join(rows)
        if len(all_records) > 50:
            table += f"\n\n*... {len(all_records)} resultats au total*"

    # Afficher toutes les requetes Cypher
    cypher_display = "\n\n".join(cypher_list) if cypher_list else first_cypher

    return natural, svg, cypher_display, table


# --- Text-to-Cypher Agentique (via FastAPI agent) ---
def traiter_question_v2(question):
    """V2: appelle FastAPI agent qui gere la boucle tool calling.
    Returns (natural_response, svg, cypher, detail_table, debug_info)
    """
    if not question.strip():
        return "Posez une question.", "", "", "", ""

    try:
        t0 = time.time()
        with httpx.Client(timeout=120) as client:
            resp = client.post(
                f"{AGENT_API_URL}/ask",
                json={"question": question},
            )
            resp.raise_for_status()
            data = resp.json()
        latency = time.time() - t0
    except httpx.ConnectError:
        return (
            f"**Agent FastAPI injoignable sur `{AGENT_API_URL}`**\n\n"
            f"```\ncd /srv/engie_ext/100_llm2graph/vast_8b/50_docker/agent && docker compose up -d\n```",
            "", "", "", "",
        )
    except httpx.ReadTimeout:
        return "**Timeout** — l'agent met trop longtemps a repondre.", "", "", "", ""
    except Exception as e:
        return f"**Erreur**: {e}", "", "", "", ""

    answer = data.get("answer", "Pas de reponse.")
    cypher_queries = data.get("cypher_queries", [])
    entities = data.get("entities", [])
    tool_calls = data.get("tool_calls", [])
    n_iterations = data.get("n_iterations", 0)
    agent_latency = data.get("latency_ms", 0)

    # SVG
    svg = ""
    for ent in entities:
        if ent:
            svg = generate_equipment_svg(ent)
            if svg:
                break
    if not svg:
        entity = detect_entity_fallback(question)
        if entity:
            svg = generate_equipment_svg(entity)

    # Cypher display
    cypher_display = "\n\n".join(cypher_queries) if cypher_queries else ""

    # Table: execute first cypher to get raw data for display
    table = ""
    if cypher_queries:
        records, err = executer_cypher(cypher_queries[0])
        if records:
            keys = list(records[0].keys())
            header = "| " + " | ".join(keys) + " |"
            sep = "| " + " | ".join(["---"] * len(keys)) + " |"
            rows = ["| " + " | ".join(str(r.get(k, "")) for k in keys) + " |" for r in records[:50]]
            table = header + "\n" + sep + "\n" + "\n".join(rows)
            if len(records) > 50:
                table += f"\n\n*... {len(records)} resultats au total*"

    # Debug info
    debug_lines = [f"**Agent**: {n_iterations} iteration(s), {agent_latency}ms"]
    for i, tc in enumerate(tool_calls):
        debug_lines.append(f"- Tool {i+1}: `{tc.get('name', '?')}` — {str(tc.get('args', {}))[:100]}")
    debug_info = "\n".join(debug_lines)

    return answer, svg, cypher_display, table, debug_info


EXAMPLES_V2 = [
    "Quels capteurs de temperature sur le generateur ?",
    "L'eolienne de la ferme WIF_CAPLA ne produit pas, quels capteurs verifier ?",
    "Compare les mesures de WIF_CAPLA et SOF_PEINT",
    "Combien de fermes eoliennes existent ?",
    "Quelles alarmes sont disponibles sur l'onduleur ?",
    "Quels capteurs sur un MOTEUR ?",
    "Quelle ferme a le plus de capteurs ?",
    "Quelles mesures de vibration sur la turbine ?",
]


# --- Examples ---
EXAMPLES = [
    "Quels capteurs de temperature sur le generateur ?",
    "L'eolienne de la ferme WIF_CAPLA ne produit pas, quels capteurs verifier ?",
    "Quelles mesures sur la ferme SOF_PEINT ?",
    "Combien de fermes eoliennes existent ?",
    "Quelles alarmes sont disponibles sur l'onduleur ?",
    "Quels types d'equipements existent dans la taxonomie ?",
    "Quelles mesures de vibration sur la turbine ?",
    "Quelles fermes solaires ont le plus de tags ?",
    "Quels capteurs de courant sur le transformateur ?",
]


# --- Planning tab import ---
from gradio_planning import run_planning_sync, get_history_html, EXAMPLES as PLANNING_EXAMPLES

# --- Interface ---
with gr.Blocks(title="Darwin Explorer") as app:

    gr.HTML("""
    <div style="
      text-align:center;
      padding:36px 24px 28px;
      margin-bottom:12px;
      position:relative;
      overflow:hidden;
      background:#0b1120;
    ">
      <!-- ambient glow behind title -->
      <div style="
        position:absolute;
        top:10px; left:50%; transform:translateX(-50%);
        width:280px; height:80px;
        background:radial-gradient(ellipse, rgba(16,185,129,0.08) 0%, transparent 70%);
        pointer-events:none;
      "></div>

      <!-- title -->
      <h1 style="
        font-size:38px;
        font-weight:800;
        letter-spacing:-1.5px;
        margin:0;
        line-height:1.1;
        font-family:'Inter','Segoe UI',system-ui,sans-serif;
        position:relative;
      ">
        <span style="
          background:linear-gradient(135deg, #10b981 0%, #34d399 50%, #6ee7b7 100%);
          -webkit-background-clip:text;
          -webkit-text-fill-color:transparent;
          filter:drop-shadow(0 0 18px rgba(16,185,129,0.3));
        ">Darwin</span>
        <span style="
          color:#e2e8f0;
          font-weight:300;
          letter-spacing:-0.5px;
        "> Explorer</span>
      </h1>

      <!-- subtitle -->
      <p style="
        font-size:11px;
        color:#4a5568;
        margin-top:12px;
        letter-spacing:4px;
        text-transform:uppercase;
        font-family:'JetBrains Mono','Fira Code','SF Mono',monospace;
        font-weight:500;
      ">taxonomie scada
        <span style="color:rgba(16,185,129,0.4);margin:0 2px;">&middot;</span>
        knowledge graph
        <span style="color:rgba(16,185,129,0.4);margin:0 2px;">&middot;</span>
        llm
      </p>

      <!-- badges -->
      <div style="
        display:inline-flex;
        gap:8px;
        margin-top:16px;
        padding:4px;
        border-radius:24px;
        background:rgba(16,185,129,0.03);
      ">
        <span style="
          font-size:10px; padding:5px 14px; border-radius:20px;
          border:1px solid rgba(16,185,129,0.25); color:#10b981;
          background:rgba(16,185,129,0.06);
          font-family:'JetBrains Mono','Fira Code',monospace;
          font-weight:600; letter-spacing:0.5px;
        ">Neo4j</span>
        <span style="
          font-size:10px; padding:5px 14px; border-radius:20px;
          border:1px solid rgba(16,185,129,0.25); color:#10b981;
          background:rgba(16,185,129,0.06);
          font-family:'JetBrains Mono','Fira Code',monospace;
          font-weight:600; letter-spacing:0.5px;
        ">vLLM</span>
      </div>

      <!-- bottom divider with glow -->
      <div style="
        position:absolute;
        bottom:0; left:0; right:0; height:1px;
        background:linear-gradient(90deg,
          transparent 5%,
          rgba(16,185,129,0.15) 30%,
          rgba(16,185,129,0.25) 50%,
          rgba(16,185,129,0.15) 70%,
          transparent 95%
        );
      "></div>
      <div style="
        position:absolute;
        bottom:-4px; left:20%; right:20%; height:8px;
        background:radial-gradient(ellipse at center, rgba(16,185,129,0.08) 0%, transparent 70%);
        pointer-events:none;
      "></div>
    </div>
    """)

    with gr.Tabs():
        with gr.Tab("Text-to-Cypher"):
            robot_html = """<!DOCTYPE html>
<html><head>
<script src="https://cdnjs.cloudflare.com/ajax/libs/lottie-web/5.12.2/lottie.min.js"></script>
<style>
  *{margin:0;padding:0;}
  body{background:transparent;display:flex;justify-content:center;align-items:center;height:100vh;overflow:hidden;}
  #robot{width:60px;height:60px;}
</style>
</head><body>
<div id="robot"></div>
<script>
  lottie.loadAnimation({
    container: document.getElementById('robot'),
    renderer: 'svg',
    loop: true,
    autoplay: true,
    path: 'https://assets2.lottiefiles.com/packages/lf20_GbabwrUY2k.json'
  });
</script>
</body></html>"""
            robot_b64 = base64.b64encode(robot_html.encode()).decode()
            with gr.Row():
                question = gr.Textbox(
                    placeholder="Ex: Quels capteurs de temperature sur le generateur ?",
                    label="Question",
                    scale=4,
                    elem_id="darwin-question",
                )
                with gr.Column(scale=1):
                    bouton = gr.Button("Rechercher", variant="primary", elem_id="darwin-search-btn")
                    gr.HTML(
                        f'<iframe src="data:text/html;base64,{robot_b64}" '
                        f'style="width:60px;height:60px;border:none;display:block;margin:4px auto 0;" '
                        f'sandbox="allow-scripts allow-same-origin"></iframe>'
                    )

            gr.Examples(
                examples=EXAMPLES,
                inputs=question,
                label="Essayez",
            )

            # Reponse en langage naturel (zone principale)
            with gr.Group(elem_id="darwin-response-card"):
                gr.HTML("""
                <div style="
                  display:flex;
                  align-items:center;
                  gap:10px;
                  padding-bottom:14px;
                  margin-bottom:8px;
                  border-bottom:1px solid #f1f5f9;
                ">
                  <div style="
                    width:4px; height:20px;
                    background:linear-gradient(180deg, #10b981, #059669);
                    border-radius:2px;
                  "></div>
                  <span style="
                    font-size:14px;
                    font-weight:600;
                    color:#1e293b;
                    letter-spacing:0.5px;
                    text-transform:uppercase;
                    font-family:'Inter','Segoe UI',system-ui,sans-serif;
                  ">Reponse</span>
                </div>
                """)
                reponse_output = gr.Markdown(elem_id="darwin-response-text")

            # SVG diagramme equipement
            svg_output = gr.HTML()

            # Details techniques (caches par defaut)
            with gr.Accordion("Voir les details techniques", open=False):
                with gr.Row():
                    with gr.Column():
                        gr.Markdown("#### Requete Cypher")
                        cypher_output = gr.Code(language="sql", elem_id="darwin-cypher-code")
                    with gr.Column():
                        gr.Markdown("#### Donnees brutes")
                        table_output = gr.Markdown()

            bouton.click(
                fn=traiter_question, inputs=question,
                outputs=[reponse_output, svg_output, cypher_output, table_output],
            )
            question.submit(
                fn=traiter_question, inputs=question,
                outputs=[reponse_output, svg_output, cypher_output, table_output],
            )

        with gr.Tab("Text-to-Cypher Agentique"):
            with gr.Row():
                question_v2 = gr.Textbox(
                    placeholder="Ex: Quels capteurs de temperature sur le generateur ?",
                    label="Question (V2 — Agent + Tool Calling)",
                    scale=4,
                    elem_id="darwin-question-v2",
                )
                with gr.Column(scale=1):
                    bouton_v2 = gr.Button("Rechercher", variant="primary")

            gr.Examples(
                examples=EXAMPLES_V2,
                inputs=question_v2,
                label="Essayez",
            )

            with gr.Group(elem_id="darwin-response-card"):
                gr.HTML("""
                <div style="
                  display:flex; align-items:center; gap:10px;
                  padding-bottom:14px; margin-bottom:8px;
                  border-bottom:1px solid #f1f5f9;
                ">
                  <div style="width:4px;height:20px;background:linear-gradient(180deg,#3b82f6,#2563eb);border-radius:2px;"></div>
                  <span style="font-size:14px;font-weight:600;color:#1e293b;letter-spacing:0.5px;text-transform:uppercase;
                    font-family:'Inter','Segoe UI',system-ui,sans-serif;">Reponse (Agent V2)</span>
                </div>
                """)
                reponse_v2 = gr.Markdown()

            svg_v2 = gr.HTML()

            with gr.Accordion("Details techniques", open=False):
                with gr.Row():
                    with gr.Column():
                        gr.Markdown("#### Requete Cypher")
                        cypher_v2 = gr.Code(language="sql")
                    with gr.Column():
                        gr.Markdown("#### Donnees brutes")
                        table_v2 = gr.Markdown()

            with gr.Accordion("Debug Agent", open=False):
                debug_v2 = gr.Markdown()

            bouton_v2.click(
                fn=traiter_question_v2, inputs=question_v2,
                outputs=[reponse_v2, svg_v2, cypher_v2, table_v2, debug_v2],
            )
            question_v2.submit(
                fn=traiter_question_v2, inputs=question_v2,
                outputs=[reponse_v2, svg_v2, cypher_v2, table_v2, debug_v2],
            )

        with gr.Tab("Planification Tournee"):
            gr.HTML("""
            <div style="padding:20px 0 10px;">
              <h2 style="margin:0;font-size:22px;font-weight:500;color:var(--color-text-primary);">
                Planification de tournee terrain
              </h2>
              <p style="margin:6px 0 0;font-size:14px;color:var(--color-text-secondary);">
                Agent Claude Opus 4.6 + taxonomie Darwin SCADA + Google Maps
              </p>
            </div>
            """)

            with gr.Row():
                with gr.Column(scale=1):
                    planning_input = gr.Textbox(
                        label="Description des interventions",
                        placeholder=(
                            "Exemple :\n"
                            "Aujourd'hui je dois intervenir sur :\n"
                            "- WIF_CAPLA (Capla, Aude) : pas de production\n"
                            "- SOF_PEINT (Peintres, Drome) : alarme onduleur\n"
                            "Mon point de depart : Toulouse"
                        ),
                        lines=8,
                        max_lines=15,
                    )
                    planning_btn = gr.Button("Planifier la tournee", variant="primary", size="lg")

                with gr.Column(scale=2):
                    planning_output = gr.HTML(
                        value='<div style="padding:40px;text-align:center;color:var(--color-text-secondary);'
                              'font-size:14px;">Le plan de journee apparaitra ici.</div>'
                    )

            gr.Examples(
                examples=PLANNING_EXAMPLES,
                inputs=planning_input,
                label="Scenarios de test (cliquez pour remplir)",
                example_labels=[
                    "3 fermes mixtes — Toulouse",
                    "2 fermes priorite — Montpellier",
                    "Urgence arret total — Carcassonne",
                    "Solaire rendement — Valence",
                    "Eolien vibrations — Lyon",
                    "Tournee longue — Bordeaux",
                ],
            )

            with gr.Accordion("Trace de reflexion de l'agent (temps reel)", open=True):
                planning_trace = gr.HTML(
                    value='<div style="padding:16px;color:var(--color-text-secondary);font-size:14px;">'
                          'La trace apparaitra ici en temps reel pendant l\'execution.</div>'
                )

        with gr.Tab("Historique Planification"):
            gr.HTML("""
            <div style="padding:20px 0 10px;">
              <h2 style="margin:0;font-size:22px;font-weight:500;color:var(--color-text-primary);">
                Historique des planifications
              </h2>
              <p style="margin:6px 0 0;font-size:14px;color:var(--color-text-secondary);">
                Prompts, traces MCP et resultats des requetes precedentes
              </p>
            </div>
            """)
            history_refresh_btn = gr.Button("Rafraichir", variant="secondary", size="sm")
            history_output = gr.HTML(
                value='<div style="padding:40px;text-align:center;color:var(--color-text-secondary);'
                      'font-size:14px;">Aucune requete pour le moment.</div>'
            )
            history_refresh_btn.click(
                fn=get_history_html,
                inputs=[],
                outputs=[history_output],
            )

    # Events (apres creation de tous les composants)
    planning_btn.click(
        fn=run_planning_sync,
        inputs=[planning_input],
        outputs=[planning_output, planning_trace, history_output],
    )
    planning_input.submit(
        fn=run_planning_sync,
        inputs=[planning_input],
        outputs=[planning_output, planning_trace, history_output],
    )

DARWIN_CSS = """
/* Response card — white clean card */
#darwin-response-card {
  background: #ffffff !important;
  border: 1px solid #e2e8f0 !important;
  border-radius: 16px !important;
  padding: 28px 32px !important;
  margin: 24px auto 0 !important;
  max-width: 90% !important;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
}
#darwin-response-card > div {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}
#darwin-response-text {
  line-height: 1.85 !important;
  font-size: 14.5px !important;
  color: #1e293b !important;
  padding: 16px 36px !important;
}
#darwin-response-text p {
  margin-bottom: 12px !important;
}
#darwin-response-text strong {
  color: #0f172a !important;
}
#darwin-response-text li {
  margin-bottom: 8px !important;
}
#darwin-response-text code {
  background: #f0fdf4 !important;
  color: #059669 !important;
  padding: 2px 6px !important;
  border-radius: 4px !important;
  font-size: 13px !important;
}
/* Cypher code block — dark dev panel */
#darwin-cypher-code {
  border-radius: 14px !important;
  overflow: hidden !important;
  border: 1px solid rgba(16,185,129,0.08) !important;
  box-shadow: 0 2px 8px rgba(0,0,0,0.12) !important;
}
#darwin-cypher-code > div,
#darwin-cypher-code .cm-editor,
#darwin-cypher-code .cm-gutters {
  background: #0b1120 !important;
  border: none !important;
}
#darwin-cypher-code .cm-content,
#darwin-cypher-code .cm-line {
  color: #e2e8f0 !important;
  font-family: 'JetBrains Mono','Fira Code','SF Mono',monospace !important;
  font-size: 13px !important;
  line-height: 1.7 !important;
}
#darwin-cypher-code .cm-gutterElement {
  color: rgba(16,185,129,0.3) !important;
  font-family: 'JetBrains Mono',monospace !important;
  font-size: 12px !important;
}
#darwin-cypher-code .cm-activeLine {
  background: rgba(16,185,129,0.04) !important;
}
#darwin-cypher-code .cm-selectionBackground {
  background: rgba(16,185,129,0.15) !important;
}
/* Syntax: keywords */
#darwin-cypher-code .cm-keyword,
#darwin-cypher-code .ͼb {
  color: #10b981 !important;
  font-weight: 600 !important;
}
/* Syntax: strings */
#darwin-cypher-code .cm-string,
#darwin-cypher-code .ͼd {
  color: #34d399 !important;
}
/* Syntax: numbers */
#darwin-cypher-code .cm-number,
#darwin-cypher-code .ͼe {
  color: #6ee7b7 !important;
}
/* Syntax: properties/variables */
#darwin-cypher-code .cm-variableName,
#darwin-cypher-code .cm-propertyName {
  color: #94a3b8 !important;
}
/* Header bar */
#darwin-cypher-code .code-block-header,
#darwin-cypher-code > div:first-child {
  background: #080e1a !important;
  border-bottom: 1px solid rgba(16,185,129,0.06) !important;
}
#darwin-question {
  background: #020617 !important;
  border: 1px solid rgba(16,185,129,0.06) !important;
  border-radius: 16px !important;
  padding: 20px !important;
  overflow: visible !important;
  box-shadow:
    0 0 6px 1px rgba(16,185,129,0.25),
    0 0 16px 4px rgba(16,185,129,0.15),
    0 0 36px 8px rgba(16,185,129,0.08),
    0 0 72px 16px rgba(16,185,129,0.04) !important;
}
#darwin-search-btn {
  background: linear-gradient(135deg, #10b981, #059669) !important;
  border: none !important;
  border-radius: 10px !important;
  color: #fff !important;
  font-weight: 600 !important;
  letter-spacing: 0.5px !important;
  box-shadow: 0 4px 14px rgba(16,185,129,0.25) !important;
  transition: all 0.3s ease !important;
}
#darwin-search-btn:hover {
  box-shadow: 0 6px 24px rgba(16,185,129,0.4), 0 0 16px rgba(16,185,129,0.15) !important;
  transform: translateY(-1px) !important;
}
"""

app.launch(server_name="0.0.0.0", server_port=int(os.getenv("GRADIO_SERVER_PORT", "7860")), css=DARWIN_CSS)
