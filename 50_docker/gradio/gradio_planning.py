"""
Interface Gradio riche — Onglet "Planification Tournée"
=======================================================
Affiche le plan de journée avec des composants Gradio natifs :
- Bandeau résumé (HTML)
- Tableau itinéraire (Dataframe)
- Accordéons par intervention (HTML structuré)
- Timeline (HTML)
- Alertes (HTML)

Le tout est rendu depuis le JSON structuré retourné par l'agent Claude Opus 4.6.
"""

import gradio as gr
import json
import logging
import base64
import time
from datetime import datetime
from pathlib import Path
from agent_planification import run_agent_stream


# ─────────────────────── Coordonnées GPS connues ───────────────────────

COORDS = {
    # Fermes Darwin
    "WIF_CAPLA":  (43.0833, 2.1167),
    "SOF_PEINT":  (44.7333, 5.0167),
    "WIF_LHERM":  (43.0167, 1.5833),
    # Villes de départ courantes
    "toulouse":    (43.6047, 1.4442),
    "montpellier": (43.6108, 3.8767),
    "lyon":        (45.7640, 4.8357),
    "carcassonne": (43.2130, 2.3491),
    "bordeaux":    (44.8378, -0.5792),
    "valence":     (44.9334, 4.8924),
    "paris":       (48.8566, 2.3522),
    "marseille":   (43.2965, 5.3698),
    "nantes":      (47.2184, -1.5536),
    "perpignan":   (42.6887, 2.8948),
}


def _resolve_coords(name: str):
    """Résout un nom de lieu en (lat, lon) ou None."""
    # Essai direct (code ferme)
    if name.upper() in COORDS:
        return COORDS[name.upper()]
    # Essai en minuscule (ville)
    key = name.lower().split(",")[0].strip()
    if key in COORDS:
        return COORDS[key]
    return None


def render_map(plan: dict) -> str:
    """Génère une carte Google Maps Embed avec le trajet."""
    import os
    from urllib.parse import quote

    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "")
    if not api_key:
        return ""

    depart = plan.get("depart", "")
    if not depart:
        return ""

    itin = plan.get("itineraire", {})
    ordre = itin.get("ordre_optimise", [])
    interventions = {iv.get("farm_code"): iv for iv in plan.get("interventions", [])}

    # Construire les waypoints en coordonnées GPS (les noms de fermes ne sont pas des lieux Google)
    waypoint_coords = []
    waypoint_labels = []
    for farm_code in ordre:
        coords = _resolve_coords(farm_code)
        if coords:
            waypoint_coords.append(f"{coords[0]},{coords[1]}")
            iv = interventions.get(farm_code, {})
            waypoint_labels.append(iv.get("farm_name", farm_code).split(",")[0])

    if not waypoint_coords:
        return ""

    # Origin/destination en coordonnées aussi si possible, sinon nom de ville
    dep_coords = _resolve_coords(depart)
    origin = f"{dep_coords[0]},{dep_coords[1]}" if dep_coords else f"{depart}, France"
    destination = origin

    embed_url = (
        f"https://www.google.com/maps/embed/v1/directions"
        f"?key={api_key}"
        f"&origin={quote(origin)}"
        f"&destination={quote(destination)}"
        f"&waypoints={quote('|'.join(waypoint_coords))}"
        f"&mode=driving"
        f"&language=fr"
    )

    # Lien pour ouvrir en plein écran (avec coordonnées)
    all_stops = [origin] + waypoint_coords + [destination]
    dir_path = "/".join(quote(s) for s in all_stops)
    maps_url = f"https://www.google.com/maps/dir/{dir_path}"

    route_text = " → ".join([depart] + waypoint_labels + [depart])

    return (
        f'<div style="margin-bottom:20px;">'
        f'  <div style="border-radius:12px;overflow:hidden;border:1px solid var(--color-border-tertiary);">'
        f'    <iframe src="{embed_url}" '
        f'      style="width:100%;height:420px;border:none;" '
        f'      allowfullscreen loading="lazy" referrerpolicy="no-referrer-when-downgrade">'
        f'    </iframe>'
        f'  </div>'
        f'  <div style="display:flex;align-items:center;justify-content:space-between;'
        f'       margin-top:8px;padding:0 4px;">'
        f'    <span style="font-size:12px;color:var(--color-text-secondary);">'
        f'      {route_text}</span>'
        f'    <a href="{maps_url}" target="_blank" '
        f'       style="font-size:12px;color:#185FA5;text-decoration:none;font-weight:500;">'
        f'      Ouvrir dans Google Maps &#8599;</a>'
        f'  </div>'
        f'</div>'
    )


# ─────────────────────── Rendu HTML depuis le JSON structuré ───────────────────────

def render_plan(plan: dict) -> str:
    """Convertit le JSON structuré de l'agent en HTML riche pour Gradio."""

    if "error" in plan:
        return f'<div style="padding:20px;color:#c0392b;font-size:16px;">Erreur : {plan["error"]}</div>'

    html_parts = []

    # —— Bandeau résumé ——
    resume = plan.get("resume", {})
    nb = plan.get("nombre_interventions", 0)
    dist = resume.get("distance_totale_km", "?")
    temps_r = resume.get("temps_route", "?")
    temps_i = resume.get("temps_interventions", "?")
    retour = resume.get("heure_retour_estimee", "?")

    html_parts.append(f"""
    <div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px;">
      <div style="flex:1;min-width:140px;padding:16px;border-radius:12px;
                  background:var(--color-background-secondary);border:1px solid var(--color-border-tertiary);">
        <div style="font-size:28px;font-weight:500;color:var(--color-text-primary);">{nb}</div>
        <div style="font-size:13px;color:var(--color-text-secondary);">interventions</div>
      </div>
      <div style="flex:1;min-width:140px;padding:16px;border-radius:12px;
                  background:var(--color-background-secondary);border:1px solid var(--color-border-tertiary);">
        <div style="font-size:28px;font-weight:500;color:var(--color-text-primary);">{dist} km</div>
        <div style="font-size:13px;color:var(--color-text-secondary);">distance totale</div>
      </div>
      <div style="flex:1;min-width:140px;padding:16px;border-radius:12px;
                  background:var(--color-background-secondary);border:1px solid var(--color-border-tertiary);">
        <div style="font-size:28px;font-weight:500;color:var(--color-text-primary);">{temps_r}</div>
        <div style="font-size:13px;color:var(--color-text-secondary);">temps de route</div>
      </div>
      <div style="flex:1;min-width:140px;padding:16px;border-radius:12px;
                  background:var(--color-background-secondary);border:1px solid var(--color-border-tertiary);">
        <div style="font-size:28px;font-weight:500;color:var(--color-text-primary);">{retour}</div>
        <div style="font-size:13px;color:var(--color-text-secondary);">retour estime</div>
      </div>
    </div>
    """)

    # —— Alertes ——
    alertes = resume.get("alertes", [])
    alerte_dist = plan.get("alerte_distance")
    if alerte_dist:
        alertes.insert(0, alerte_dist)
    if alertes:
        alertes_html = "".join(
            f'<div style="padding:10px 14px;margin-bottom:6px;border-radius:8px;font-size:14px;'
            f'background:#fef3cd;color:#856404;'
            f'border:1px solid #ffc107;">&#9888; {a}</div>'
            for a in alertes
        )
        html_parts.append(f'<div style="margin-bottom:16px;">{alertes_html}</div>')

    # —— Carte interactive ——
    map_html = render_map(plan)
    if map_html:
        html_parts.append(map_html)

    # —— Timeline ——
    timeline = plan.get("timeline", [])
    if timeline:
        tl_items = []
        # Icones par type
        icons = {
            "depart": "&#128205;",      # pin
            "route": "&#128663;",        # voiture
            "intervention": "&#128295;", # cle a molette
            "pause": "&#9749;",          # cafe
            "fin": "&#9989;",            # check
            "retour": "&#127968;",       # maison
        }
        colors = {
            "depart": ("#185FA5", "#E6F1FB"),
            "intervention": ("#0F6E56", "#E1F5EE"),
            "route": ("#5F5E5A", "#F1EFE8"),
            "pause": ("#854F0B", "#FAEEDA"),
            "fin": ("#0F6E56", "#E1F5EE"),
            "retour": ("#185FA5", "#E6F1FB"),
        }
        for evt in timeline:
            heure = evt.get("heure", "")
            label = evt.get("label", "")
            desc = evt.get("description", "")
            typ = evt.get("type", "")
            icon = icons.get(typ, "&#9679;")
            txt_c, bg_c = colors.get(typ, ("#5F5E5A", "#F1EFE8"))

            desc_html = ""
            if desc:
                desc_html = (
                    f'<div style="font-size:12px;color:#555;margin-top:4px;line-height:1.4;">{desc}</div>'
                )

            tl_items.append(
                f'<div style="display:flex;align-items:flex-start;gap:12px;padding:10px 0;'
                f'     border-bottom:1px solid rgba(0,0,0,0.06);">'
                f'  <div style="min-width:90px;font-weight:600;font-size:13px;color:{txt_c};'
                f'       padding-top:2px;font-family:monospace;">{heure}</div>'
                f'  <div style="width:28px;height:28px;border-radius:50%;background:{bg_c};'
                f'       display:flex;align-items:center;justify-content:center;flex-shrink:0;'
                f'       font-size:14px;border:2px solid {txt_c};">{icon}</div>'
                f'  <div style="flex:1;padding:6px 14px;border-radius:8px;background:{bg_c};">'
                f'    <div style="font-size:14px;font-weight:600;color:{txt_c};">{label}</div>'
                f'    {desc_html}'
                f'  </div>'
                f'</div>'
            )

        html_parts.append(
            f'<div style="margin-bottom:24px;">'
            f'  <div style="font-size:16px;font-weight:500;margin-bottom:12px;color:#1a1a1a;">'
            f'    Timeline de la journee</div>'
            f'  <div style="border-left:3px solid #e0e0e0;margin-left:52px;padding-left:0;">'
            f'    {"".join(tl_items)}'
            f'  </div>'
            f'</div>'
        )

    # —— Itinéraire ——
    itin = plan.get("itineraire", {})
    legs = itin.get("legs", [])
    if legs:
        rows = ""
        for i, leg in enumerate(legs):
            rows += (
                f'<tr>'
                f'  <td style="padding:10px 14px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;">{i+1}</td>'
                f'  <td style="padding:10px 14px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;">{leg.get("de","")}</td>'
                f'  <td style="padding:10px 14px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;">{leg.get("vers","")}</td>'
                f'  <td style="padding:10px 14px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;text-align:right;">{leg.get("distance_km","")} km</td>'
                f'  <td style="padding:10px 14px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;text-align:right;">{leg.get("duree","")}</td>'
                f'</tr>'
            )
        html_parts.append(f"""
        <div style="margin-bottom:20px;">
          <div style="font-size:16px;font-weight:500;margin-bottom:10px;color:var(--color-text-primary);">Itineraire optimise</div>
          <table style="width:100%;border-collapse:collapse;border-radius:8px;overflow:hidden;
                        border:1px solid var(--color-border-tertiary);">
            <thead>
              <tr style="background:var(--color-background-secondary);">
                <th style="padding:10px 14px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">#</th>
                <th style="padding:10px 14px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">De</th>
                <th style="padding:10px 14px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Vers</th>
                <th style="padding:10px 14px;text-align:right;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Distance</th>
                <th style="padding:10px 14px;text-align:right;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Duree</th>
              </tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
        """)

    # —— Interventions (accordéons) ——
    interventions = plan.get("interventions", [])
    if interventions:
        html_parts.append(
            '<div style="font-size:16px;font-weight:500;margin-bottom:10px;color:var(--color-text-primary);">Detail des interventions</div>'
        )
        for interv in interventions:
            ordre = interv.get("ordre", "")
            farm = interv.get("farm_code", "")
            farm_name = interv.get("farm_name", "")
            techno = interv.get("technologie", "")
            probleme = interv.get("probleme", "")
            priorite = interv.get("priorite", "")
            h_arr = interv.get("heure_arrivee", "")
            duree = interv.get("duree_estimee", "")

            # Badge technologie
            techno_colors = {
                "eolien": ("#0F6E56", "#E1F5EE"),
                "solaire": ("#854F0B", "#FAEEDA"),
                "hydro": ("#185FA5", "#E6F1FB"),
                "batteries": ("#534AB7", "#EEEDFE"),
            }
            tc, tbg = techno_colors.get(techno, ("#5F5E5A", "#F1EFE8"))

            # Badge priorité
            prio_colors = {
                "haute": ("#A32D2D", "#FCEBEB"),
                "moyenne": ("#854F0B", "#FAEEDA"),
                "basse": ("#0F6E56", "#E1F5EE"),
            }
            pc, pbg = prio_colors.get(priorite, ("#5F5E5A", "#F1EFE8"))

            # Capteurs à vérifier
            capteurs = interv.get("capteurs", [])
            capteurs_rows = ""
            for cap in capteurs:
                cprio = cap.get("priorite", "")
                cprio_icon = {"haute": "&#128308;", "moyenne": "&#128992;", "basse": "&#128994;",
                              "critique": "&#128308;"}.get(cprio, "&#9898;")
                # Seuils
                val_norm = cap.get("valeur_normale", "")
                seuil_al = cap.get("seuil_alarme", "")
                seuils_html = ""
                if val_norm or seuil_al:
                    parts = []
                    if val_norm:
                        parts.append(f'<span style="color:#0F6E56;">{val_norm}</span>')
                    if seuil_al:
                        parts.append(f'<span style="color:#A32D2D;">{seuil_al}</span>')
                    seuils_html = " / ".join(parts)
                # Synonymes
                synonymes = cap.get("synonymes", [])
                syn_html = ""
                if synonymes:
                    syn_list = ", ".join(f'<code style="font-size:11px;background:var(--color-background-secondary);'
                                         f'padding:1px 5px;border-radius:3px;">{s}</code>' for s in synonymes)
                    syn_html = f'<div style="font-size:11px;color:#888;margin-top:3px;">Synonymes : {syn_list}</div>'

                capteurs_rows += (
                    f'<tr>'
                    f'  <td style="padding:8px 12px;border-bottom:1px solid var(--color-border-tertiary);'
                    f'      font-size:13px;font-family:monospace;vertical-align:top;">'
                    f'    {cap.get("nom","")}{syn_html}</td>'
                    f'  <td style="padding:8px 12px;border-bottom:1px solid var(--color-border-tertiary);'
                    f'      font-size:13px;vertical-align:top;">{cap.get("signal_type","")}</td>'
                    f'  <td style="padding:8px 12px;border-bottom:1px solid var(--color-border-tertiary);'
                    f'      font-size:13px;vertical-align:top;white-space:nowrap;">{cprio_icon} {cprio}</td>'
                    f'  <td style="padding:8px 12px;border-bottom:1px solid var(--color-border-tertiary);'
                    f'      font-size:13px;vertical-align:top;">'
                    f'    <div style="color:var(--color-text-secondary);">{cap.get("raison","")}</div>'
                    f'    {"<div style=&quot;margin-top:4px;font-size:12px;&quot;>Seuils : " + seuils_html + "</div>" if seuils_html else ""}'
                    f'  </td>'
                    f'</tr>'
                )

            # Taxonomie du site
            taxo = interv.get("taxonomie_site", {})
            taxo_html = ""
            if taxo:
                n_cap = taxo.get("n_capteurs", "?")
                sig_types = taxo.get("signal_types", {})
                # Signal type badges
                sig_badges = []
                sig_colors = {
                    "temperature": "#e74c3c", "voltage": "#f39c12", "current": "#e67e22",
                    "power": "#27ae60", "speed": "#2980b9", "frequency": "#3498db",
                    "vibration": "#8e44ad", "pressure": "#16a085", "angle": "#9b59b6",
                    "alarm": "#c0392b", "status": "#2c3e50", "energy": "#1abc9c",
                    "wind": "#17a589", "irradiance": "#f1c40f",
                }
                for st, capteurs_list in sorted(sig_types.items(), key=lambda x: -len(x[1])):
                    color = sig_colors.get(st, "#95a5a6")
                    names = ", ".join(f'<code style="font-size:11px;">{c}</code>' for c in capteurs_list)
                    sig_badges.append(
                        f'<div style="margin-bottom:6px;">'
                        f'  <span style="display:inline-block;padding:2px 8px;border-radius:4px;'
                        f'    font-size:11px;font-weight:600;color:white;background:{color};'
                        f'    margin-right:6px;">{st} ({len(capteurs_list)})</span>'
                        f'  <span style="font-size:12px;color:var(--color-text-secondary);">{names}</span>'
                        f'</div>'
                    )
                taxo_html = (
                    f'<details style="margin-bottom:16px;border:1px solid var(--color-border-tertiary);'
                    f'  border-radius:8px;overflow:hidden;">'
                    f'  <summary style="padding:10px 14px;cursor:pointer;background:var(--color-background-secondary);'
                    f'    font-size:13px;font-weight:500;color:var(--color-text-primary);">'
                    f'    &#128202; Taxonomie du site — {n_cap} capteurs disponibles</summary>'
                    f'  <div style="padding:12px 14px;">{"".join(sig_badges)}</div>'
                    f'</details>'
                )

            # Recommandations
            recos = interv.get("recommandations", [])
            recos_html = "".join(
                f'<div style="padding:6px 0;font-size:13px;color:var(--color-text-primary);">'
                f'  <span style="color:var(--color-text-secondary);margin-right:6px;">{i+1}.</span> {r}'
                f'</div>'
                for i, r in enumerate(recos)
            )

            html_parts.append(f"""
            <details style="margin-bottom:12px;border:1px solid var(--color-border-tertiary);border-radius:12px;overflow:hidden;" open>
              <summary style="padding:16px;cursor:pointer;background:var(--color-background-secondary);
                             display:flex;align-items:center;gap:12px;font-size:15px;">
                <span style="font-weight:500;color:var(--color-text-primary);">
                  #{ordre} — {farm} ({farm_name})
                </span>
                <span style="padding:2px 8px;border-radius:6px;font-size:11px;background:{tbg};color:{tc};">{techno}</span>
                <span style="padding:2px 8px;border-radius:6px;font-size:11px;background:{pbg};color:{pc};">priorite {priorite}</span>
                <span style="margin-left:auto;font-size:13px;color:var(--color-text-secondary);">{h_arr} — {duree}</span>
              </summary>
              <div style="padding:16px;">
                <div style="font-size:14px;color:var(--color-text-secondary);margin-bottom:14px;">
                  <strong style="color:var(--color-text-primary);">Probleme :</strong> {probleme}
                </div>

                {taxo_html}

                <div style="font-size:14px;font-weight:500;margin-bottom:8px;color:var(--color-text-primary);">
                  &#128269; Capteurs a verifier pour ce probleme</div>
                <table style="width:100%;border-collapse:collapse;margin-bottom:16px;
                              border:1px solid var(--color-border-tertiary);border-radius:8px;overflow:hidden;">
                  <thead>
                    <tr style="background:var(--color-background-secondary);">
                      <th style="padding:8px 12px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Capteur</th>
                      <th style="padding:8px 12px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Signal</th>
                      <th style="padding:8px 12px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Priorite</th>
                      <th style="padding:8px 12px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Raison / Seuils</th>
                    </tr>
                  </thead>
                  <tbody>{capteurs_rows}</tbody>
                </table>

                <div style="font-size:14px;font-weight:500;margin-bottom:8px;color:var(--color-text-primary);">
                  &#128221; Recommandations terrain</div>
                <div style="padding:12px;border-radius:8px;background:var(--color-background-secondary);">
                  {recos_html}
                </div>
              </div>
            </details>
            """)

    return "".join(html_parts)


# ─────────────────────── Rendu de la trace ───────────────────────

def render_trace(trace: list[dict]) -> str:
    """Convertit la trace des tool calls en HTML."""
    if not trace:
        return '<div style="padding:16px;color:var(--color-text-secondary);">Aucune trace disponible.</div>'

    items = []
    step = 0

    # Icones par type
    icons = {
        "tool_call": "&#128295;",   # cle
        "tool_result": "&#128230;", # boite
        "thinking": "&#128173;",    # bulle pensee
        "result": "&#127937;",      # drapeau arrivee
    }
    colors = {
        "tool_call": ("#185FA5", "#E6F1FB"),
        "tool_result": ("#5F5E5A", "#F1EFE8"),
        "thinking": ("#854F0B", "#FAEEDA"),
        "result": ("#0F6E56", "#E1F5EE"),
    }

    for entry in trace:
        t = entry.get("type", "")
        icon = icons.get(t, "&#9679;")
        txt_c, bg_c = colors.get(t, ("#5F5E5A", "#F1EFE8"))

        if t == "tool_call":
            step += 1
            name = entry.get("name", "?")
            inp = entry.get("input", {})
            # Afficher les parametres
            params_html = ""
            for k, v in inp.items():
                val = str(v)[:200]
                params_html += (
                    f'<div style="font-size:12px;margin-top:2px;">'
                    f'  <span style="color:#888;">{k}:</span> '
                    f'  <code style="font-size:11px;background:rgba(0,0,0,0.05);padding:1px 4px;border-radius:3px;">{val}</code>'
                    f'</div>'
                )
            # Nom court du tool
            short_name = name.replace("mcp__planning__", "")
            items.append(
                f'<div style="display:flex;gap:10px;padding:10px 0;border-bottom:1px solid rgba(0,0,0,0.06);">'
                f'  <div style="min-width:28px;text-align:center;font-size:14px;padding-top:2px;">{icon}</div>'
                f'  <div style="flex:1;">'
                f'    <div style="font-size:13px;font-weight:600;color:{txt_c};">'
                f'      [{step}] {short_name}</div>'
                f'    {params_html}'
                f'  </div>'
                f'</div>'
            )

        elif t == "tool_result":
            summary = entry.get("summary", "")
            items.append(
                f'<div style="display:flex;gap:10px;padding:6px 0 10px;border-bottom:1px solid rgba(0,0,0,0.06);">'
                f'  <div style="min-width:28px;text-align:center;font-size:14px;">{icon}</div>'
                f'  <div style="flex:1;font-size:12px;color:#666;background:{bg_c};'
                f'       padding:6px 10px;border-radius:6px;font-family:monospace;'
                f'       word-break:break-all;">{summary}</div>'
                f'</div>'
            )

        elif t == "thinking":
            text = entry.get("text", "")[:300]
            items.append(
                f'<div style="display:flex;gap:10px;padding:8px 0;border-bottom:1px solid rgba(0,0,0,0.06);">'
                f'  <div style="min-width:28px;text-align:center;font-size:14px;">{icon}</div>'
                f'  <div style="flex:1;font-size:12px;color:#854F0B;background:{bg_c};'
                f'       padding:8px 10px;border-radius:6px;font-style:italic;">{text}</div>'
                f'</div>'
            )

        elif t == "result":
            turns = entry.get("num_turns", 0)
            dur = entry.get("duration_ms", 0) / 1000
            cost = entry.get("cost_usd", 0)
            items.append(
                f'<div style="display:flex;gap:10px;padding:10px 0;">'
                f'  <div style="min-width:28px;text-align:center;font-size:14px;">{icon}</div>'
                f'  <div style="flex:1;font-size:13px;font-weight:500;color:{txt_c};background:{bg_c};'
                f'       padding:10px;border-radius:8px;">'
                f'    Termine — {step} appels MCP, {turns} turns, {dur:.1f}s, ${cost:.4f}'
                f'  </div>'
                f'</div>'
            )

    # Ordre inversé : le plus récent en haut → pas besoin de scroll
    items.reverse()

    return (
        f'<div style="font-size:14px;font-weight:500;margin-bottom:10px;color:var(--color-text-primary);">'
        f'  Trace de reflexion de l\'agent ({step} appel{"s" if step > 1 else ""})</div>'
        f'<div style="max-height:600px;overflow-y:auto;padding:8px;">{"".join(items)}</div>'
    )


# ─────────────────────── Historique persistant ───────────────────────

HISTORY_FILE = Path(__file__).parent / "planning_history.json"


def _load_history() -> list[dict]:
    """Charge l'historique depuis le fichier JSON."""
    try:
        if HISTORY_FILE.exists():
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        pass
    return []


def _save_history(history: list[dict]):
    """Sauvegarde l'historique sur disque."""
    try:
        HISTORY_FILE.write_text(
            json.dumps(history, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError as e:
        logging.getLogger("darwin_agent").error("Impossible de sauver l'historique: %s", e)


def get_history_html() -> str:
    """Genere le HTML de l'historique."""
    _history = _load_history()
    if not _history:
        return '<div style="padding:40px;text-align:center;color:var(--color-text-secondary);font-size:14px;">Aucune requete pour le moment.</div>'

    items = []
    for i, entry in enumerate(reversed(_history)):
        idx = len(_history) - i
        ts = entry.get("timestamp", "")
        prompt = entry.get("prompt", "")[:150]
        n_tools = entry.get("n_tool_calls", 0)
        n_interv = entry.get("n_interventions", 0)
        duration = entry.get("duration_s", 0)
        cost = entry.get("cost_usd", 0)
        has_error = entry.get("has_error", False)

        status_badge = (
            '<span style="padding:2px 8px;border-radius:6px;font-size:11px;background:#FCEBEB;color:#A32D2D;">erreur</span>'
            if has_error else
            '<span style="padding:2px 8px;border-radius:6px;font-size:11px;background:#E1F5EE;color:#0F6E56;">succes</span>'
        )

        items.append(f"""
        <details style="margin-bottom:8px;border:1px solid var(--color-border-tertiary);border-radius:10px;overflow:hidden;">
          <summary style="padding:12px 16px;cursor:pointer;background:var(--color-background-secondary);
                         display:flex;align-items:center;gap:10px;font-size:14px;">
            <span style="font-weight:600;color:var(--color-text-primary);">#{idx}</span>
            <span style="font-size:12px;color:var(--color-text-secondary);">{ts}</span>
            {status_badge}
            <span style="font-size:12px;color:var(--color-text-secondary);">{n_tools} tools, {n_interv} interventions, {duration:.0f}s, ${cost:.4f}</span>
            <span style="margin-left:auto;font-size:12px;color:var(--color-text-secondary);max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{prompt}</span>
          </summary>
          <div style="padding:16px;">
            <div style="font-size:13px;font-weight:500;margin-bottom:8px;color:var(--color-text-primary);">Prompt</div>
            <div style="padding:10px;border-radius:8px;background:var(--color-background-secondary);font-size:13px;white-space:pre-wrap;margin-bottom:12px;">{entry.get("prompt", "")}</div>
            <div style="font-size:13px;font-weight:500;margin-bottom:8px;color:var(--color-text-primary);">Trace ({n_tools} appels MCP)</div>
            {render_trace(entry.get("trace", []))}
            <div style="font-size:13px;font-weight:500;margin:12px 0 8px;color:var(--color-text-primary);">Resultat</div>
            {entry.get("result_html", "")}
          </div>
        </details>
        """)

    return (
        f'<div style="font-size:13px;color:var(--color-text-secondary);margin-bottom:12px;">'
        f'  {len(_history)} requete(s) en historique</div>'
        + "".join(items)
    )


# ─────────────────────── Handler Gradio ───────────────────────

def run_planning_sync(user_input: str):
    """Générateur Gradio : yield (plan_html, trace_html, history_html) en temps réel."""
    log = logging.getLogger("darwin_planning")

    empty = '<div style="padding:20px;color:var(--color-text-secondary);">Decrivez vos interventions pour commencer.</div>'
    empty_trace = '<div style="padding:16px;color:var(--color-text-secondary);">La trace apparaitra ici apres une requete.</div>'

    if not user_input.strip():
        yield empty, empty_trace, get_history_html()
        return

    t0 = time.time()
    log.info("=== PLANIFICATION DEMANDÉE === prompt=%s", user_input[:100])

    _tick = [0]
    def _timer_html(n_tools=0):
        """Iframe autonome avec un compteur JS qui tourne chaque seconde.
        _tick incremente a chaque appel pour forcer Gradio a detecter un changement."""
        _tick[0] += 1
        elapsed = int(time.time() - t0)
        timer_page = f"""<!DOCTYPE html><html><head><style>
        body{{margin:0;display:flex;align-items:center;justify-content:center;height:100%;
             font-family:system-ui;background:transparent;color:#666;font-size:14px;}}
        </style></head><body><div id="t"></div><!-- tick={_tick[0]} --><script>
        var s={elapsed};
        function u(){{var m=Math.floor(s/60),r=s%60;
        document.getElementById('t').innerHTML=
        '&#9203; Agent en cours... {n_tools} outil(s) appele(s) — '+(m?m+'m'+String(r).padStart(2,'0')+'s':r+'s');
        s++;}}u();setInterval(u,1000);
        </script></body></html>"""
        b64 = base64.b64encode(timer_page.encode()).decode()
        return (
            f'<div style="text-align:center;">'
            f'  <iframe src="data:text/html;base64,{b64}" '
            f'    style="width:100%;height:40px;border:none;background:transparent;" '
            f'    sandbox="allow-scripts"></iframe>'
            f'</div>'
        )

    log.info("[%.1fs] yield initial (timer + empty trace)", time.time() - t0)
    yield _timer_html(0), empty_trace, get_history_html()

    final_text = None
    final_trace = []
    yield_count = 0

    try:
        for trace, text in run_agent_stream(user_input):
            final_trace = trace
            trace_html = render_trace(trace)
            yield_count += 1
            elapsed = time.time() - t0
            n_tools = sum(1 for t in trace if t.get("type") == "tool_call")

            if text is not None:
                final_text = text
                log.info("[%.1fs] yield #%d FINAL — %d tools, text=%d chars",
                         elapsed, yield_count, n_tools, len(text))
            else:
                log.info("[%.1fs] yield #%d — %d tools, %d trace entries (heartbeat=%s)",
                         elapsed, yield_count, n_tools, len(trace),
                         "yes" if len(trace) == len(final_trace) else "no")
                yield _timer_html(n_tools), trace_html, get_history_html()
    except GeneratorExit:
        log.error("[%.1fs] GeneratorExit — Gradio a coupé le générateur après %d yields !",
                  time.time() - t0, yield_count)
        return
    except Exception as e:
        log.error("[%.1fs] Exception dans le stream: %s", time.time() - t0, e, exc_info=True)
        err_html = f'<div style="padding:20px;color:#c0392b;">Erreur agent : {str(e)}</div>'
        yield err_html, render_trace(final_trace), get_history_html()
        return

    log.info("[%.1fs] Stream terminé — %d yields, final_text=%s",
             time.time() - t0, yield_count,
             f"{len(final_text)} chars" if final_text else "None")

    if final_text is None:
        final_text = json.dumps({"error": "Réponse vide"})

    # Rendre le plan
    result_html = ""
    has_error = False
    n_interventions = 0
    plan_data = None
    try:
        json_start = final_text.find("{")
        json_end = final_text.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            plan_data = json.loads(final_text[json_start:json_end])
            if "error" in plan_data:
                has_error = True
            n_interventions = plan_data.get("nombre_interventions", 0)
            result_html = render_plan(plan_data)
            log.info("[%.1fs] Plan rendu — %d interventions", time.time() - t0, n_interventions)
        else:
            log.warning("[%.1fs] Pas de JSON trouvé dans la réponse", time.time() - t0)
            result_html = f'<div style="padding:16px;white-space:pre-wrap;font-size:14px;color:var(--color-text-primary);">{final_text}</div>'
    except json.JSONDecodeError as e:
        log.error("[%.1fs] JSON parse error: %s", time.time() - t0, e)
        result_html = f'<div style="padding:16px;white-space:pre-wrap;font-size:14px;color:var(--color-text-primary);">{final_text}</div>'

    trace_html = render_trace(final_trace)

    # Stats pour l'historique
    n_tool_calls = sum(1 for t in final_trace if t.get("type") == "tool_call")
    result_entry = next((t for t in final_trace if t.get("type") == "result"), {})
    duration_s = result_entry.get("duration_ms", 0) / 1000
    cost_usd = result_entry.get("cost_usd", 0)

    # Sauver en historique
    history = _load_history()
    history.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "prompt": user_input,
        "trace": final_trace,
        "plan_data": plan_data,
        "result_html": result_html,
        "n_tool_calls": n_tool_calls,
        "n_interventions": n_interventions,
        "duration_s": duration_s,
        "cost_usd": cost_usd,
        "has_error": has_error,
    })
    _save_history(history)

    yield result_html, trace_html, get_history_html()


# ─────────────────────── Construction de l'onglet ───────────────────────

EXAMPLES = [
    # 3 fermes mixtes (eolien + solaire), depart Toulouse
    [
        "Aujourd'hui je dois intervenir sur :\n"
        "- WIF_CAPLA (Capla, Aude) : pas de production depuis hier\n"
        "- SOF_PEINT (Peintres, Drome) : alarme onduleur\n"
        "- WIF_LHERM (L'Herm, Ariege) : vibrations anormales sur le generateur\n"
        "Mon point de depart : Toulouse"
    ],
    # 2 fermes avec priorite explicite, depart Montpellier
    [
        "Je pars de Montpellier, j'ai 2 interventions :\n"
        "- SOF_PEINT (Peintres, Drome) : baisse de rendement sur 3 onduleurs\n"
        "- WIF_CAPLA (Capla, Aude) : capteur de temperature HS sur nacelle\n"
        "Priorite : SOF_PEINT car alarme critique"
    ],
    # Urgence unique eolien
    [
        "Urgence : la ferme WIF_CAPLA (Capla, Aude) est a l'arret total depuis ce matin.\n"
        "Alarme critique sur le generateur. Je pars de Carcassonne."
    ],
    # Solaire uniquement — diagnostic rendement
    [
        "Je suis a Valence, je dois passer sur SOF_PEINT (Peintres, Drome) :\n"
        "- 3 onduleurs en alarme depuis 2 jours\n"
        "- Baisse de rendement de 40% sur le string 4\n"
        "- Surchauffe suspectee sur les panneaux sud\n"
        "Quels capteurs verifier en priorite ?"
    ],
    # Eolien — vibrations + bruit
    [
        "Depart Lyon. Deux eoliennes a inspecter :\n"
        "- WIF_LHERM (L'Herm, Ariege) : vibrations anormales detectees par le SCADA, suspicion roulement generateur\n"
        "- WIF_CAPLA (Capla, Aude) : bruit anormal signale par un riverain, a verifier\n"
        "Priorite aux vibrations de WIF_LHERM."
    ],
    # Tournee longue — test alerte distance
    [
        "Je pars de Bordeaux et je dois intervenir sur :\n"
        "- WIF_LHERM (L'Herm, Ariege) : perte de communication SCADA\n"
        "- WIF_CAPLA (Capla, Aude) : pitch bloque a 90 degres sur turbine 3\n"
        "- SOF_PEINT (Peintres, Drome) : tracker solaire bloque en position horizontale\n"
        "Est-ce que c'est faisable en une journee ?"
    ],
]


def create_planning_tab():
    """Construit les composants de l'onglet planification (pas de gr.Blocks imbriqué)."""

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
            input_text = gr.Textbox(
                label="Description des interventions",
                placeholder=(
                    "Exemple :\n"
                    "Aujourd'hui je dois intervenir sur :\n"
                    "- WIF_CAPLA (Capla, Aude) : pas de production\n"
                    "- SOF_PEINT (Peintres, Drome) : alarme onduleur\n"
                    "Mon point de depart : Toulouse"
                ),
                lines=8,
                max_lines=15
            )
            submit_btn = gr.Button("Planifier la tournee", variant="primary", size="lg")

            gr.Examples(examples=EXAMPLES, inputs=input_text, label="Exemples de scenarios")

        with gr.Column(scale=2):
            output_html = gr.HTML(
                value='<div style="padding:40px;text-align:center;color:var(--color-text-secondary);font-size:14px;">'
                      'Le plan de journee apparaitra ici.</div>'
            )

    submit_btn.click(
        fn=run_planning_sync,
        inputs=[input_text],
        outputs=[output_html],
        show_progress="full"
    )
    input_text.submit(
        fn=run_planning_sync,
        inputs=[input_text],
        outputs=[output_html],
        show_progress="full"
    )


if __name__ == "__main__":
    with gr.Blocks() as demo:
        create_planning_tab()
    demo.launch(server_name="0.0.0.0", server_port=7861, share=False)
