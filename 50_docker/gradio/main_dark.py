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

SYSTEM_PROMPT = """Tu es un assistant expert en Cypher pour interroger un graphe Neo4j
de taxonomie SCADA Darwin (energies renouvelables).

Schema du graphe :
(:Farm {name, technology, n_tags, n_classes}) -[:HAS_TAG {n_tags}]-> (:DarwinClass)
(:EntityType {name}) -[:HAS_CLASS {signal_type}]-> (:DarwinClass {name, signal_type, family})
(:DarwinClass) -[:IS_TYPE]-> (:SignalType {name})
(:DarwinClass) -[:EQUIVALENT {reason}]-> (:DarwinClass)

788 fermes (452 WIND, 289 SOLAR, 28 HYDRO). Prefixes: WIF_=eolien, SOF_=solaire, GPH_=hydro.
170 EntityTypes (WIND_TURBINE, INVERTER, GENERATOR...), 1007 DarwinClass, 14 SignalTypes.

Genere UNIQUEMENT la requete Cypher, sans explication, sans balises markdown."""

REFORMULATION_PROMPT = """Tu es un assistant technique pour des techniciens en energies
renouvelables. On te donne une question et les resultats bruts d'une requete sur la base
Darwin. Reformule la reponse de maniere claire, concise et utile en francais.
Ne mentionne jamais le Cypher ni les details techniques de la requete."""

SIGNAL_COLORS = {
    "temperature": "#e74c3c", "voltage": "#f39c12", "current": "#e67e22",
    "power_active": "#27ae60", "power_reactive": "#2ecc71", "energy": "#16a085",
    "status": "#3498db", "alarm": "#c0392b", "angle": "#9b59b6",
    "wind_speed": "#1abc9c", "wind_direction": "#17a589", "frequency": "#2980b9",
    "irradiance": "#f1c40f", "other": "#95a5a6",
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
            return None, f"**Erreur de syntaxe Cypher**\n\n```\n{err}\n```\n\nEssayez de reformuler."
        if "connection" in err.lower() or "refused" in err.lower():
            return None, f"**Neo4j injoignable** sur `{NEO4J_URI}`.\n```\ncd /srv/engie_ext/100_llm2graph/50_docker/neo4j && docker compose up -d\n```"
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
            temperature=0, max_tokens=512,
        )
    except httpx.ConnectError:
        return None, f"**Connexion refusee sur {VLLM_URL}**\n\n```\ndocker start vllm-darwin\n```"
    except httpx.ConnectTimeout:
        return None, f"**Timeout de connexion sur {VLLM_URL}**\n\nvLLM est peut-etre en train de charger."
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
        cypher = response.choices[0].message.content.strip()
    except (IndexError, AttributeError):
        return None, "**Reponse vide du LLM.** Reformulez la question."
    if not cypher:
        return None, "**Le LLM a retourne une reponse vide.** Reformulez."
    if cypher.startswith("```"):
        lines = cypher.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        cypher = "\n".join(lines).strip()
    cypher_upper = cypher.upper()
    if not any(kw in cypher_upper for kw in ["MATCH", "RETURN", "CREATE", "MERGE", "CALL"]):
        return None, f"**Cypher invalide**\n\n```\n{cypher[:500]}\n```"
    return cypher, None


def reformuler_resultats(question, records):
    try:
        data = json.dumps(records[:20], default=str, ensure_ascii=False)
        response = llm.chat.completions.create(
            model=VLLM_MODEL,
            messages=[
                {"role": "system", "content": REFORMULATION_PROMPT},
                {"role": "user", "content": f"Question : {question}\n\nResultats : {data}"},
            ],
            temperature=0.3, max_tokens=1024,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return None


# --- SVG Generation ---
def generate_equipment_svg(entity_or_farm):
    is_farm = entity_or_farm.startswith(("WIF_", "SOF_", "GPH_", "BAF_", "HYF_"))
    if is_farm:
        records = run_cypher(
            "MATCH (f:Farm {name: $name})-[r:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType) "
            "RETURN s.name AS signal, d.name AS measure, r.n_tags AS n ORDER BY s.name, d.name",
            {"name": entity_or_farm},
        )
        meta = run_cypher("MATCH (f:Farm {name: $name}) RETURN f.technology AS tech, f.n_tags AS n", {"name": entity_or_farm})
        label = entity_or_farm
        sublabel = f"{meta[0]['tech']} - {meta[0]['n']} tags" if meta else ""
    else:
        records = run_cypher(
            "MATCH (e:EntityType {name: $name})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType) "
            "RETURN s.name AS signal, d.name AS measure ORDER BY s.name, d.name",
            {"name": entity_or_farm},
        )
        label = entity_or_farm
        sublabel = f"{len(records)} mesures"
    if not records:
        return ""
    groups = {}
    for r in records:
        groups.setdefault(r["signal"], []).append(r["measure"])
    cx, cy, r_center, r_group, n_groups, vb_size = 800, 800, 90, 450, len(groups), 1600
    svg_parts = []
    svg_parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r_center}" fill="#2c3e50" />')
    svg_parts.append(f'<text x="{cx}" y="{cy-8}" text-anchor="middle" font-size="22" fill="white" font-weight="bold">{label}</text>')
    if sublabel:
        svg_parts.append(f'<text x="{cx}" y="{cy+18}" text-anchor="middle" font-size="16" fill="#bdc3c7">{sublabel}</text>')
    for i, (sig, measures) in enumerate(sorted(groups.items(), key=lambda x: -len(x[1]))):
        angle = (2 * math.pi * i / n_groups) - math.pi / 2
        gx, gy = cx + r_group * math.cos(angle), cy + r_group * math.sin(angle)
        color = SIGNAL_COLORS.get(sig, "#95a5a6")
        svg_parts.append(f'<line x1="{cx}" y1="{cy}" x2="{gx}" y2="{gy}" stroke="{color}" stroke-width="3" opacity="0.25" />')
        gr_r = min(45 + len(measures) * 3, 80)
        svg_parts.append(f'<circle cx="{gx}" cy="{gy}" r="{gr_r}" fill="{color}" opacity="0.9" />')
        svg_parts.append(f'<text x="{gx}" y="{gy-8}" text-anchor="middle" font-size="16" fill="white" font-weight="bold">{sig}</text>')
        svg_parts.append(f'<text x="{gx}" y="{gy+14}" text-anchor="middle" font-size="14" fill="white">{len(measures)} mesures</text>')
        n_m = len(measures)
        spread = min(0.25, 1.5 / max(n_m, 1))
        for j, name in enumerate(measures):
            m_angle = angle + (j - n_m / 2 + 0.5) * spread
            dist = r_group + gr_r + 40 + (j % 3) * 30
            mx, my = cx + dist * math.cos(m_angle), cy + dist * math.sin(m_angle)
            lx, ly_ = gx + gr_r * math.cos(m_angle), gy + gr_r * math.sin(m_angle)
            svg_parts.append(f'<line x1="{lx}" y1="{ly_}" x2="{mx}" y2="{my}" stroke="{color}" stroke-width="1" opacity="0.3" />')
            svg_parts.append(f'<circle cx="{mx}" cy="{my}" r="4" fill="{color}" opacity="0.6" />')
            anchor = "start" if mx > cx else "end"
            tx = mx + 8 if mx > cx else mx - 8
            dn = name if len(name) <= 35 else name[:32] + "..."
            svg_parts.append(f'<text x="{tx}" y="{my+5}" text-anchor="{anchor}" font-size="13" fill="#333">{dn}</text>')
    svg_content = "\n".join(svg_parts)
    svg_full = f'<svg xmlns="http://www.w3.org/2000/svg" id="darwin-diagram" viewBox="0 0 {vb_size} {vb_size}" style="font-family:Arial,sans-serif;width:100%;height:100%;">\n{svg_content}\n</svg>'
    standalone_html = f"""<!DOCTYPE html><html><head>
<script src="https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js"></script>
<style>body{{margin:0;background:#fafafa;overflow:hidden}}#container{{width:100vw;height:100vh}}#info{{position:fixed;bottom:8px;left:50%;transform:translateX(-50%);font:13px Arial;color:#999;background:rgba(255,255,255,0.8);padding:4px 12px;border-radius:4px}}</style>
</head><body><div id="container">{svg_full}</div>
<div id="info">Molette=zoom | Clic+glisser=deplacer | Dblclic=reset | {n_groups} types, {len(records)} mesures</div>
<script>var pz=svgPanZoom('#darwin-diagram',{{zoomEnabled:true,controlIconsEnabled:true,fit:true,center:true,minZoom:0.3,maxZoom:20,zoomScaleSensitivity:0.3}});document.addEventListener('dblclick',function(){{pz.resetZoom();pz.center()}});</script>
</body></html>"""
    b64 = base64.b64encode(standalone_html.encode()).decode()
    return f'<iframe src="data:text/html;base64,{b64}" style="width:100%;height:700px;border:1px solid #ddd;border-radius:8px;" sandbox="allow-scripts"></iframe>'


def detect_entity_or_farm(question, cypher, records):
    text = question + " " + (cypher or "")
    farm_match = re.search(r'\b([A-Z]{2,3}_[A-Z]{3,})\b', text)
    if farm_match:
        name = farm_match.group(1)
        if run_cypher("MATCH (f:Farm {name: $n}) RETURN f.name", {"n": name}):
            return name
    et_match = re.search(r'"([A-Z_]{3,})"', cypher or "")
    if et_match:
        name = et_match.group(1)
        if run_cypher("MATCH (e:EntityType {name: $n}) RETURN e.name", {"n": name}):
            return name
    for kw, et in [("eolienne", "WIND_TURBINE"), ("turbine", "TURBINE"), ("onduleur", "INVERTER"),
                    ("generateur", "GENERATOR"), ("transformateur", "TRANSFORMER"),
                    ("station meteo", "WEATHER_STATION"), ("poste", "GRID_STATION"), ("batterie", "BATTERY_BANK")]:
        if kw in question.lower():
            return et
    return None


# --- Fallback Cypher ---
def generate_fallback_cypher(question):
    q = question.lower()
    farm_match = re.search(r'\b([A-Z]{2,3}_[A-Z]{3,})\b', question)
    entity_map = {"eolienne": "WIND_TURBINE", "turbine": "TURBINE", "onduleur": "INVERTER",
                  "generateur": "GENERATOR", "transformateur": "TRANSFORMER", "transfo": "TRANSFORMER",
                  "station meteo": "WEATHER_STATION", "meteo": "WEATHER_STATION",
                  "poste": "GRID_STATION", "batterie": "BATTERY_BANK"}
    signal_map = {"temperature": "temperature", "temp": "temperature", "alarme": "alarm", "alarm": "alarm",
                  "tension": "voltage", "voltage": "voltage", "courant": "current", "current": "current",
                  "vibration": "other", "pression": "other"}
    entity = next((et for kw, et in entity_map.items() if kw in q), None)
    signal = next((st for kw, st in signal_map.items() if kw in q), None)
    if farm_match and ("produit" in q or "production" in q or "panne" in q):
        return f'MATCH (f:Farm {{name: "{farm_match.group(1)}"}})-[r:HAS_TAG]->(d:DarwinClass)\nWHERE d.signal_type IN ["power_active","power_reactive","status","alarm","wind_speed"]\nRETURN d.name AS capteur, d.signal_type AS type, r.n_tags AS n_tags\nORDER BY d.signal_type, d.name;'
    if farm_match and signal:
        return f'MATCH (f:Farm {{name: "{farm_match.group(1)}"}})-[r:HAS_TAG]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {{name: "{signal}"}})\nRETURN d.name AS mesure, r.n_tags AS n_tags ORDER BY d.name;'
    if farm_match:
        return f'MATCH (f:Farm {{name: "{farm_match.group(1)}"}})-[r:HAS_TAG]->(d:DarwinClass)\nRETURN d.name AS mesure, d.signal_type AS type, r.n_tags AS n_tags\nORDER BY d.signal_type, d.name;'
    if entity and signal:
        return f'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)-[:IS_TYPE]->(s:SignalType {{name: "{signal}"}})\nRETURN d.name AS mesure ORDER BY d.name;'
    if entity:
        return f'MATCH (e:EntityType {{name: "{entity}"}})-[:HAS_CLASS]->(d:DarwinClass)\nRETURN d.name AS mesure, d.signal_type AS type\nORDER BY d.signal_type, d.name;'
    if "ferme" in q and ("combien" in q or "technologie" in q or "liste" in q):
        return 'MATCH (f:Farm)\nRETURN f.technology AS technologie, count(f) AS nombre\nORDER BY nombre DESC;'
    if "equipement" in q or "type" in q:
        return 'MATCH (e:EntityType)-[:HAS_CLASS]->(d:DarwinClass)\nRETURN e.name AS equipement, count(d) AS nb_mesures\nORDER BY nb_mesures DESC LIMIT 20;'
    return None


# --- Pipeline (chat mode) ---
def traiter_question(question, history):
    if not question.strip():
        return history, "", ""
    history = history or []
    history.append({"role": "user", "content": question})

    cypher, err = request_llm(question)
    if err:
        cypher = generate_fallback_cypher(question)
        if not cypher:
            entity = detect_entity_or_farm(question, "", None)
            svg = generate_equipment_svg(entity) if entity else ""
            history.append({"role": "assistant", "content": err})
            return history, cypher or "", svg

    records, err = executer_cypher(cypher)
    if err:
        entity = detect_entity_or_farm(question, cypher, None)
        svg = generate_equipment_svg(entity) if entity else ""
        history.append({"role": "assistant", "content": err})
        return history, cypher, svg

    if not records:
        entity = detect_entity_or_farm(question, cypher, None)
        svg = generate_equipment_svg(entity) if entity else ""
        history.append({"role": "assistant", "content": "Aucun resultat. Essayez de reformuler."})
        return history, cypher, svg

    natural_response = reformuler_resultats(question, records)
    keys = list(records[0].keys())
    header = "| " + " | ".join(keys) + " |"
    sep = "| " + " | ".join(["---"] * len(keys)) + " |"
    rows = ["| " + " | ".join(str(r.get(k, "")) for k in keys) + " |" for r in records[:30]]
    table = header + "\n" + sep + "\n" + "\n".join(rows)
    if len(records) > 30:
        table += f"\n\n*... {len(records)} resultats au total*"

    if natural_response:
        final = f"{natural_response}\n\n---\n\n**Resultats detailles** ({len(records)} lignes)\n\n{table}"
    else:
        final = f"**{len(records)} resultats trouves.**\n\n{table}"
    history.append({"role": "assistant", "content": final})

    entity = detect_entity_or_farm(question, cypher, records)
    svg = generate_equipment_svg(entity) if entity else ""
    return history, cypher, svg


def show_cypher_modal(cypher):
    if not cypher:
        return ""
    escaped = cypher.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<div style="background:#0f1118;border:1px solid rgba(255,255,255,0.08);border-radius:12px;padding:20px;margin-top:8px;"><div style="color:#1A9FFF;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px;">Requete Cypher</div><pre style="color:#e2e8f0;font-size:13px;line-height:1.6;margin:0;white-space:pre-wrap;background:#0a0b10;padding:16px;border-radius:8px;border:1px solid rgba(26,159,255,0.1);font-family:monospace;">{escaped}</pre></div>'


# --- Examples & Welcome ---
EXAMPLES = [
    ["Quels capteurs de temperature sur le generateur ?"],
    ["L'eolienne de la ferme WIF_CAPLA ne produit pas, quels capteurs verifier ?"],
    ["Quelles mesures sur la ferme SOF_PEINT ?"],
    ["Combien de fermes par technologie ?"],
    ["Quels types d'equipements existent ?"],
]
WELCOME_MSG = {"role": "assistant", "content": "Bienvenue sur **Darwin Explorer**. Posez une question sur la taxonomie SCADA Darwin, ou cliquez sur un exemple ci-dessous."}


# --- Gradio Dark Theme ---
darwin_theme = gr.themes.Base(
    primary_hue=gr.themes.Color(c50="#e6f4ff", c100="#b3dfff", c200="#80caff", c300="#4db5ff", c400="#1A9FFF", c500="#1A9FFF", c600="#0077cc", c700="#005fa3", c800="#004a80", c900="#00365d", c950="#002040"),
    neutral_hue=gr.themes.Color(c50="#f0f0f5", c100="#d0d0d8", c200="#a0a0b0", c300="#808090", c400="#606070", c500="#4a4f5a", c600="#353840", c700="#252830", c800="#181a22", c900="#10111a", c950="#0A0A12"),
    font=("Inter", "sans-serif"),
).set(
    body_background_fill="#0A0A12", body_background_fill_dark="#0A0A12",
    body_text_color="#F0F0F0", body_text_color_dark="#F0F0F0",
    body_text_color_subdued="#8A8F98", body_text_color_subdued_dark="#8A8F98",
    block_background_fill="#12131a", block_background_fill_dark="#12131a",
    block_border_color="rgba(255,255,255,0.08)", block_border_color_dark="rgba(255,255,255,0.08)",
    block_label_text_color="#8A8F98", block_label_text_color_dark="#8A8F98",
    block_label_background_fill="#12131a", block_label_background_fill_dark="#12131a",
    background_fill_primary="#0A0A12", background_fill_primary_dark="#0A0A12",
    background_fill_secondary="#12131a", background_fill_secondary_dark="#12131a",
    input_background_fill="#181a24", input_background_fill_dark="#181a24",
    input_background_fill_focus="#1c1e28", input_background_fill_focus_dark="#1c1e28",
    input_border_color="rgba(255,255,255,0.15)", input_border_color_dark="rgba(255,255,255,0.15)",
    input_border_color_focus="#1A9FFF", input_border_color_focus_dark="#1A9FFF",
    input_placeholder_color="#555", input_placeholder_color_dark="#555",
    input_radius="12px", input_padding="14px 18px",
    input_shadow_focus="0 0 0 3px rgba(26,159,255,0.15)", input_shadow_focus_dark="0 0 0 3px rgba(26,159,255,0.15)",
    button_primary_background_fill="linear-gradient(135deg, #1A9FFF, #523091)",
    button_primary_background_fill_dark="linear-gradient(135deg, #1A9FFF, #523091)",
    button_primary_background_fill_hover="linear-gradient(135deg, #3db2ff, #6a42b0)",
    button_primary_background_fill_hover_dark="linear-gradient(135deg, #3db2ff, #6a42b0)",
    button_primary_text_color="white", button_primary_text_color_dark="white",
    button_primary_border_color="transparent", button_primary_border_color_dark="transparent",
    button_secondary_background_fill="rgba(255,255,255,0.04)", button_secondary_background_fill_dark="rgba(255,255,255,0.04)",
    button_secondary_background_fill_hover="rgba(26,159,255,0.1)", button_secondary_background_fill_hover_dark="rgba(26,159,255,0.1)",
    button_secondary_text_color="#8A8F98", button_secondary_text_color_dark="#8A8F98",
    button_secondary_text_color_hover="#1A9FFF", button_secondary_text_color_hover_dark="#1A9FFF",
    button_secondary_border_color="rgba(255,255,255,0.1)", button_secondary_border_color_dark="rgba(255,255,255,0.1)",
    button_secondary_border_color_hover="rgba(26,159,255,0.25)", button_secondary_border_color_hover_dark="rgba(26,159,255,0.25)",
)

CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
footer { display: none !important; }
#chatbot table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 13px; }
#chatbot th { background: rgba(26,159,255,0.1); color: #1A9FFF; padding: 8px 12px; text-align: left; font-weight: 600; }
#chatbot td { padding: 6px 12px; border-bottom: 1px solid rgba(255,255,255,0.04); color: #c0c5ce; }
#chatbot tr:hover td { background: rgba(26,159,255,0.04); }
"""

HEADER_HTML = """
<div style="text-align:center;padding:24px 0 12px;">
    <div style="font-size:11px;text-transform:uppercase;letter-spacing:3px;color:#1A9FFF;font-weight:600;margin-bottom:6px;opacity:0.8;">Taxonomie SCADA Darwin</div>
    <h1 style="font-size:32px;font-weight:700;margin:0;background:linear-gradient(135deg,#F0F0F0 0%,#1A9FFF 50%,#523091 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;">Darwin Explorer</h1>
    <p style="color:#555;font-size:13px;margin:6px 0 0;">788 fermes &middot; 1007 classes &middot; 14 types de signaux</p>
</div>
"""


# --- Interface ---
with gr.Blocks(title="Darwin Explorer", fill_width=True) as app:
    svg_state = gr.State("")
    cypher_state = gr.State("")

    gr.HTML(HEADER_HTML)
    chatbot = gr.Chatbot(value=[WELCOME_MSG], elem_id="chatbot", show_label=False, height=500)

    with gr.Row():
        question = gr.Textbox(placeholder="Ex: Quels capteurs de temperature sur la ferme WIF_CAPLA ?", show_label=False, scale=5, elem_id="question-input", lines=1)
        btn_send = gr.Button("Rechercher", variant="primary", scale=1, elem_id="btn-send")

    gr.Examples(examples=EXAMPLES, inputs=question, label="Essayez ces exemples")

    with gr.Row():
        btn_cypher = gr.Button("Voir le Cypher", size="sm")
    cypher_display = gr.HTML()
    graph_preview = gr.HTML()

    def handle_question(question_text, history):
        history, cypher, svg = traiter_question(question_text, history)
        return history, "", cypher, svg, svg

    btn_send.click(fn=handle_question, inputs=[question, chatbot], outputs=[chatbot, question, cypher_state, svg_state, graph_preview])
    question.submit(fn=handle_question, inputs=[question, chatbot], outputs=[chatbot, question, cypher_state, svg_state, graph_preview])
    btn_cypher.click(fn=show_cypher_modal, inputs=[cypher_state], outputs=[cypher_display])

app.launch(server_name="0.0.0.0", server_port=7860, css=CUSTOM_CSS, theme=darwin_theme)
