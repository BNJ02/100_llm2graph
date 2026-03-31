import os
import re
import math
import json
import base64
import gradio as gr
from neo4j import GraphDatabase
from openai import OpenAI

# --- Configuration ---
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://192.168.80.211:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "darwin2026")
VLLM_URL = os.getenv("VLLM_URL", "http://192.168.80.211:8100/v1")
VLLM_MODEL = os.getenv("VLLM_MODEL", "/models/qwen25-0.5b-instruct")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
llm = OpenAI(base_url=VLLM_URL, api_key="dummy")

SYSTEM_PROMPT = """ROLE: Cypher query generator. Output ONLY valid Cypher. No text, no explanation, no markdown.

GRAPH SCHEMA:
(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> (:DarwinClass)
(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass {name, signal_type, family})
(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})
(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)

DATA: 788 farms (452 WIND, 289 SOLAR, 28 HYDRO). Prefixes: WIF_=wind, SOF_=solar, GPH_=hydro.
170 EntityTypes (WIND_TURBINE, INVERTER, GENERATOR...), 1007 DarwinClass, 14 SignalTypes.

RULES:
- Output MUST start with MATCH, RETURN, CALL, or WITH
- NEVER output text, comments, or explanations
- NEVER use markdown fences"""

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


# --- LLM ---
def request_llm(question):
    import httpx

    try:
        response = llm.chat.completions.create(
            model=VLLM_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
            temperature=0,
            max_tokens=512,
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

    # Parse response
    try:
        cypher = response.choices[0].message.content.strip()
    except (IndexError, AttributeError):
        return None, "**Reponse vide du LLM.** Reformulez la question."

    if not cypher:
        return None, "**Le LLM a retourne une reponse vide.** Reformulez la question."

    # Clean markdown fences
    if cypher.startswith("```"):
        lines = cypher.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        cypher = "\n".join(lines).strip()

    # If the LLM mixed text + Cypher, try to extract just the Cypher part
    cypher_upper = cypher.upper()
    if not cypher_upper.lstrip().startswith(("MATCH", "RETURN", "WITH", "CALL", "CREATE", "MERGE")):
        match = re.search(r'(MATCH\b.*?RETURN\b[^;]*;?)', cypher, re.DOTALL | re.IGNORECASE)
        if match:
            cypher = match.group(1).strip()
            cypher_upper = cypher.upper()
        else:
            return None, "**Le LLM n'a pas genere de Cypher valide.** Essayez de reformuler."

    # Sanity check
    if not any(kw in cypher_upper for kw in ["MATCH", "RETURN", "CREATE", "MERGE", "CALL"]):
        return None, "**Cypher invalide.** Essayez de reformuler."

    return cypher, None


# --- Reformulation en langage naturel ---
def reformuler_resultats(question, records):
    try:
        data = json.dumps(records[:20], default=str, ensure_ascii=False)
        response = llm.chat.completions.create(
            model=VLLM_MODEL,
            messages=[
                {"role": "system", "content": "Tu es un assistant technique pour des techniciens en energies renouvelables. On te donne une question et les resultats bruts d'une requete sur la base Darwin. Reformule la reponse de maniere claire, concise et utile en francais. Ne mentionne jamais le Cypher ni les details techniques de la requete."},
                {"role": "user", "content": f"Question : {question}\n\nResultats : {data}"},
            ],
            temperature=0.3, max_tokens=1024,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return None


# --- SVG Generation (interactive pan/zoom) ---
def generate_equipment_svg(entity_or_farm):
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
        groups.setdefault(sig, []).append(r["measure"])

    cx, cy = 800, 800
    r_center = 90
    r_group = 450
    n_groups = len(groups)
    vb_size = 1600

    svg_parts = []

    svg_parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r_center}" fill="#2c3e50" />')
    svg_parts.append(f'<text x="{cx}" y="{cy-8}" text-anchor="middle" font-size="22" '
                     f'fill="white" font-weight="bold">{label}</text>')
    if sublabel:
        svg_parts.append(f'<text x="{cx}" y="{cy+18}" text-anchor="middle" font-size="16" '
                         f'fill="#bdc3c7">{sublabel}</text>')

    for i, (sig, measures) in enumerate(sorted(groups.items(), key=lambda x: -len(x[1]))):
        angle = (2 * math.pi * i / n_groups) - math.pi / 2
        gx = cx + r_group * math.cos(angle)
        gy = cy + r_group * math.sin(angle)
        color = SIGNAL_COLORS.get(sig, "#95a5a6")

        svg_parts.append(f'<line x1="{cx}" y1="{cy}" x2="{gx}" y2="{gy}" '
                         f'stroke="{color}" stroke-width="3" opacity="0.25" />')

        gr_r = min(45 + len(measures) * 3, 80)
        svg_parts.append(f'<circle cx="{gx}" cy="{gy}" r="{gr_r}" fill="{color}" opacity="0.9" />')
        svg_parts.append(f'<text x="{gx}" y="{gy-8}" text-anchor="middle" font-size="16" '
                         f'fill="white" font-weight="bold">{sig}</text>')
        svg_parts.append(f'<text x="{gx}" y="{gy+14}" text-anchor="middle" font-size="14" '
                         f'fill="white">{len(measures)} mesures</text>')

        n_measures = len(measures)
        spread = min(0.25, 1.5 / max(n_measures, 1))
        for j, name in enumerate(measures):
            m_angle = angle + (j - n_measures / 2 + 0.5) * spread
            dist = r_group + gr_r + 40 + (j % 3) * 30
            mx = cx + dist * math.cos(m_angle)
            my = cy + dist * math.sin(m_angle)

            lx = gx + gr_r * math.cos(m_angle)
            ly_ = gy + gr_r * math.sin(m_angle)
            svg_parts.append(f'<line x1="{lx}" y1="{ly_}" x2="{mx}" y2="{my}" '
                             f'stroke="{color}" stroke-width="1" opacity="0.3" />')

            svg_parts.append(f'<circle cx="{mx}" cy="{my}" r="4" fill="{color}" opacity="0.6" />')
            anchor = "start" if mx > cx else "end"
            tx = mx + 8 if mx > cx else mx - 8
            display_name = name if len(name) <= 35 else name[:32] + "..."
            svg_parts.append(f'<text x="{tx}" y="{my+5}" text-anchor="{anchor}" '
                             f'font-size="13" fill="#333">{display_name}</text>')

    svg_content = "\n".join(svg_parts)

    svg_full = (
        f'<svg xmlns="http://www.w3.org/2000/svg" id="darwin-diagram" '
        f'viewBox="0 0 {vb_size} {vb_size}" '
        f'style="font-family:Arial,sans-serif;width:100%;height:100%;">'
        f'\n{svg_content}\n</svg>'
    )

    standalone_html = f"""<!DOCTYPE html>
<html><head>
<script src="https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js"></script>
<style>
  body {{ margin:0; background:#fafafa; overflow:hidden; }}
  #container {{ width:100vw; height:100vh; }}
  #info {{ position:fixed; bottom:8px; left:50%; transform:translateX(-50%);
           font:13px Arial; color:#999; background:rgba(255,255,255,0.8);
           padding:4px 12px; border-radius:4px; }}
</style>
</head><body>
<div id="container">{svg_full}</div>
<div id="info">Molette = zoom | Clic + glisser = deplacer | Double-clic = reset |
{n_groups} types de signaux, {len(records)} mesures</div>
<script>
  var pz = svgPanZoom('#darwin-diagram', {{
    zoomEnabled: true, controlIconsEnabled: true, fit: true, center: true,
    minZoom: 0.3, maxZoom: 20, zoomScaleSensitivity: 0.3
  }});
  document.addEventListener('dblclick', function() {{ pz.resetZoom(); pz.center(); }});
</script>
</body></html>"""

    b64 = base64.b64encode(standalone_html.encode()).decode()
    return (f'<iframe src="data:text/html;base64,{b64}" '
            f'style="width:100%;height:700px;border:1px solid #ddd;border-radius:8px;" '
            f'sandbox="allow-scripts"></iframe>')


def detect_entity_or_farm(question, cypher, records):
    text = question + " " + (cypher or "")

    farm_match = re.search(r'\b([A-Z]{2,3}_[A-Z]{3,})\b', text)
    if farm_match:
        name = farm_match.group(1)
        check = run_cypher("MATCH (f:Farm {name: $n}) RETURN f.name", {"n": name})
        if check:
            return name

    et_match = re.search(r'"([A-Z_]{3,})"', cypher or "")
    if et_match:
        name = et_match.group(1)
        check = run_cypher("MATCH (e:EntityType {name: $n}) RETURN e.name", {"n": name})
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


# --- Pipeline ---
def traiter_question(question):
    """Returns (natural_response, svg, cypher, detail_table)"""
    if not question.strip():
        return "Posez une question.", "", "", ""

    # 1. Try LLM, fallback to pattern matching if unavailable
    cypher, err = request_llm(question)
    if err:
        cypher = generate_fallback_cypher(question)
        if not cypher:
            entity = detect_entity_or_farm(question, "", None)
            svg = generate_equipment_svg(entity) if entity else ""
            return err, svg, "", ""

    records, err = executer_cypher(cypher)
    if err:
        fallback = generate_fallback_cypher(question)
        if fallback:
            records, fb_err = executer_cypher(fallback)
            if records:
                cypher = fallback
                err = None
            else:
                entity = detect_entity_or_farm(question, cypher, None)
                svg = generate_equipment_svg(entity) if entity else ""
                return err, svg, cypher, ""
        else:
            entity = detect_entity_or_farm(question, cypher, None)
            svg = generate_equipment_svg(entity) if entity else ""
            return err, svg, cypher, ""

    if not records:
        fallback = generate_fallback_cypher(question)
        if fallback and fallback != cypher:
            fb_records, fb_err = executer_cypher(fallback)
            if fb_records:
                records = fb_records
                cypher = fallback
            else:
                entity = detect_entity_or_farm(question, cypher, None)
                svg = generate_equipment_svg(entity) if entity else ""
                return "Aucun resultat. Essayez de reformuler.", svg, cypher, ""
        else:
            entity = detect_entity_or_farm(question, cypher, None)
            svg = generate_equipment_svg(entity) if entity else ""
            return "Aucun resultat. Essayez de reformuler.", svg, cypher, ""

    # Natural language response
    natural = reformuler_resultats(question, records)
    if not natural:
        natural = f"**{len(records)} resultats trouves.**"

    # Format detail table
    keys = list(records[0].keys())
    header = "| " + " | ".join(keys) + " |"
    sep = "| " + " | ".join(["---"] * len(keys)) + " |"
    rows = []
    for r in records[:50]:
        row = "| " + " | ".join(str(r.get(k, "")) for k in keys) + " |"
        rows.append(row)
    table = header + "\n" + sep + "\n" + "\n".join(rows)
    if len(records) > 50:
        table += f"\n\n*... {len(records)} resultats au total*"

    # Generate SVG
    entity = detect_entity_or_farm(question, cypher, records)
    svg = generate_equipment_svg(entity) if entity else ""

    return natural, svg, cypher, table


# --- Examples ---
EXAMPLES = [
    "Quels capteurs de temperature sur le generateur ?",
    "L'eolienne de la ferme WIF_CAPLA ne produit pas, quels capteurs verifier ?",
    "Quelles mesures sur la ferme SOF_PEINT ?",
]


# --- Interface ---
with gr.Blocks(title="Darwin Explorer") as app:

    gr.Markdown("""
    # Darwin Explorer
    Interrogez la taxonomie SCADA Darwin en langage naturel.
    """)

    with gr.Row():
        question = gr.Textbox(
            placeholder="Ex: Quels capteurs de temperature sur le generateur ?",
            label="Question",
            scale=4,
        )
        bouton = gr.Button("Rechercher", variant="primary", scale=1)

    gr.Examples(
        examples=EXAMPLES,
        inputs=question,
        label="Essayez",
    )

    # Reponse en langage naturel (zone principale)
    gr.Markdown("### Reponse")
    reponse_output = gr.Markdown()

    # SVG diagramme equipement
    svg_output = gr.HTML()

    # Details techniques (caches par defaut)
    with gr.Accordion("Voir les details techniques", open=False):
        with gr.Row():
            with gr.Column():
                gr.Markdown("#### Requete Cypher")
                cypher_output = gr.Code(language="sql")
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

app.launch(server_name="0.0.0.0", server_port=7860)
