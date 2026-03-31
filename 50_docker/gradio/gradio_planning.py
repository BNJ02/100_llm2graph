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
        for evt in timeline:
            heure = evt.get("heure", "")
            label = evt.get("label", "")
            typ = evt.get("type", "")

            # Couleurs par type
            colors = {
                "depart": ("#185FA5", "#E6F1FB"),
                "intervention": ("#0F6E56", "#E1F5EE"),
                "route": ("#5F5E5A", "#F1EFE8"),
                "pause": ("#854F0B", "#FAEEDA"),
                "fin": ("#0F6E56", "#E1F5EE"),
                "retour": ("#185FA5", "#E6F1FB"),
            }
            txt_c, bg_c = colors.get(typ, ("#5F5E5A", "#F1EFE8"))

            tl_items.append(
                f'<div style="display:flex;align-items:center;gap:12px;padding:8px 0;">'
                f'  <div style="min-width:55px;font-weight:500;font-size:14px;color:{txt_c};">{heure}</div>'
                f'  <div style="width:10px;height:10px;border-radius:50%;background:{txt_c};flex-shrink:0;"></div>'
                f'  <div style="flex:1;padding:8px 14px;border-radius:8px;background:{bg_c};'
                f'        font-size:14px;color:var(--color-text-primary);">{label}</div>'
                f'</div>'
            )

        html_parts.append(
            f'<div style="margin-bottom:20px;">'
            f'  <div style="font-size:16px;font-weight:500;margin-bottom:10px;color:var(--color-text-primary);">Timeline de la journee</div>'
            f'  <div style="border-left:2px solid var(--color-border-tertiary);margin-left:80px;padding-left:0;">'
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

            # Capteurs
            capteurs = interv.get("capteurs", [])
            capteurs_rows = ""
            for cap in capteurs:
                cprio = cap.get("priorite", "")
                cprio_icon = {"haute": "&#128308;", "moyenne": "&#128992;", "basse": "&#128994;"}.get(cprio, "&#9898;")
                capteurs_rows += (
                    f'<tr>'
                    f'  <td style="padding:8px 12px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;font-family:monospace;">{cap.get("nom","")}</td>'
                    f'  <td style="padding:8px 12px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;">{cap.get("signal_type","")}</td>'
                    f'  <td style="padding:8px 12px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;">{cprio_icon} {cprio}</td>'
                    f'  <td style="padding:8px 12px;border-bottom:1px solid var(--color-border-tertiary);font-size:13px;color:var(--color-text-secondary);">{cap.get("raison","")}</td>'
                    f'</tr>'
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
            <details style="margin-bottom:12px;border:1px solid var(--color-border-tertiary);border-radius:12px;overflow:hidden;">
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
                <div style="font-size:14px;color:var(--color-text-secondary);margin-bottom:12px;">
                  <strong style="color:var(--color-text-primary);">Probleme :</strong> {probleme}
                </div>

                <div style="font-size:14px;font-weight:500;margin-bottom:8px;color:var(--color-text-primary);">Capteurs a verifier</div>
                <table style="width:100%;border-collapse:collapse;margin-bottom:16px;
                              border:1px solid var(--color-border-tertiary);border-radius:8px;overflow:hidden;">
                  <thead>
                    <tr style="background:var(--color-background-secondary);">
                      <th style="padding:8px 12px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Capteur</th>
                      <th style="padding:8px 12px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Signal</th>
                      <th style="padding:8px 12px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Priorite</th>
                      <th style="padding:8px 12px;text-align:left;font-size:12px;color:var(--color-text-secondary);font-weight:500;">Raison</th>
                    </tr>
                  </thead>
                  <tbody>{capteurs_rows}</tbody>
                </table>

                <div style="font-size:14px;font-weight:500;margin-bottom:8px;color:var(--color-text-primary);">Recommandations terrain</div>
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


def create_planning_tab() -> gr.Blocks:
    """Cree l'onglet Gradio pour la planification de tournee."""

    with gr.Blocks(
        title="Planification Tournee Terrain",
        theme=gr.themes.Soft(primary_hue="blue", secondary_hue="orange")
    ) as planning_tab:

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

                gr.Examples(examples=EXAMPLES, inputs=input_text, label="Exemples")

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

    return planning_tab


if __name__ == "__main__":
    tab = create_planning_tab()
    tab.launch(server_name="0.0.0.0", server_port=7861, share=False)
