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
VLLM_URL = os.getenv("VLLM_URL", "http://192.168.80.211:8200/v1")
VLLM_MODEL = os.getenv("VLLM_MODEL", "/models/darwin_text2cypher_D_qwen3_8b_merged_v5")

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

    gr.Markdown("""
    # Darwin Explorer
    Interrogez la taxonomie SCADA Darwin en langage naturel.
    """)

    with gr.Tabs():
        with gr.Tab("Text-to-Cypher"):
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

            with gr.Accordion("Trace de reflexion de l'agent", open=False):
                planning_trace = gr.HTML(
                    value='<div style="padding:16px;color:var(--color-text-secondary);font-size:14px;">'
                          'La trace apparaitra ici apres une requete.</div>'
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
        show_progress="full",
    )
    planning_input.submit(
        fn=run_planning_sync,
        inputs=[planning_input],
        outputs=[planning_output, planning_trace, history_output],
        show_progress="full",
    )

app.launch(server_name="0.0.0.0", server_port=int(os.getenv("GRADIO_SERVER_PORT", "7860")))
