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
from agent_planification import run_agent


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
                    f'<div style="font-size:12px;color:#666;margin-top:4px;line-height:1.4;">{desc}</div>'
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
                f'    <div style="font-size:14px;font-weight:500;color:var(--color-text-primary);">{label}</div>'
                f'    {desc_html}'
                f'  </div>'
                f'</div>'
            )

        html_parts.append(
            f'<div style="margin-bottom:24px;">'
            f'  <div style="font-size:16px;font-weight:500;margin-bottom:12px;color:var(--color-text-primary);">'
            f'    Timeline de la journee</div>'
            f'  <div style="border-left:3px solid var(--color-border-tertiary);margin-left:52px;padding-left:0;">'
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


# ─────────────────────── Handler Gradio ───────────────────────

def run_planning_sync(user_input: str, progress=gr.Progress()):
    """Execute l'agent claude -p et rend le resultat en HTML riche."""

    if not user_input.strip():
        return '<div style="padding:20px;color:var(--color-text-secondary);">Decrivez vos interventions pour commencer.</div>'

    def on_status(msg):
        progress(0.5, desc=msg)

    try:
        progress(0.1, desc="Lancement de l'agent...")
        raw_result = run_agent(user_input, on_status)
        progress(0.9, desc="Rendu...")
    except Exception as e:
        return f'<div style="padding:20px;color:#c0392b;">Erreur agent : {str(e)}</div>'

    # Parser le JSON structure
    try:
        # Claude peut retourner le JSON entoure de texte — on extrait
        json_start = raw_result.find("{")
        json_end = raw_result.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            plan = json.loads(raw_result[json_start:json_end])
            return render_plan(plan)
        else:
            return f'<div style="padding:16px;white-space:pre-wrap;font-size:14px;color:var(--color-text-primary);">{raw_result}</div>'
    except json.JSONDecodeError:
        return f'<div style="padding:16px;white-space:pre-wrap;font-size:14px;color:var(--color-text-primary);">{raw_result}</div>'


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
