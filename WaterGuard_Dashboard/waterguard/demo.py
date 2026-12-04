"""Démonstration chronologique sur les débits de la simulation de référence."""

import pandas as pd
import streamlit as st

from waterguard.charts import courbe
from waterguard.data import METHODES, PAS, ROOT, SCENARIOS, jours_normaux, periodes_limites
from waterguard.detection import REGLE_REFERENCE, calculer_inference
from waterguard.metrics import intervalles
from waterguard.ui import cadrer, cartes, entete, graphique, heure, nombre, troncon


@st.cache_data(show_spinner=False)
def _inference(debit, choix_validation, version_modele):
    # version_modele invalide le cache après remplacement ou suppression du fichier.
    return calculer_inference(debit, ROOT / "models/waterguard_ml.joblib", choix_validation)


def _selection(donnees, scenario):
    mesures = donnees.mesures
    if scenario == "normal":
        jour = st.selectbox("Journée", jours_normaux(mesures), index=min(2, len(jours_normaux(mesures)) - 1),
                            format_func=lambda valeur: heure(valeur, "%d/%m/%Y"), key="demo_jour")
        debut = jour + pd.Timedelta(hours=5)
        return (debut, debut + pd.Timedelta(hours=6)), None

    if scenario == "limite":
        usage = st.selectbox("Usage prolongé", periodes_limites(mesures), key="demo_usage",
                             format_func=lambda plage: f"{heure(plage[0])} – {heure(plage[1], '%H:%M')}")
        return cadrer(mesures, *usage, marge=45), usage

    identifiant = st.selectbox("Fuite à simuler", donnees.fuites.event_id, key="demo_fuite")
    fuite = donnees.fuites.set_index("event_id").loc[identifiant]
    return cadrer(mesures, fuite.debut, fuite.fin_exclusive, marge=45), (fuite.debut, fuite.fin_exclusive)


def _commande(action):
    lecteur = st.session_state.lecteur
    if action == "lancer":
        lecteur["actif"] = True
        lecteur["position"] = min(lecteur["position"] + 1, lecteur["total"])
    elif action == "reinitialiser":
        lecteur.update(position=0, actif=False)
    elif action == "pas":
        lecteur["position"] = min(lecteur["position"] + 1, lecteur["total"])
    else:
        lecteur["actif"] = False


def demonstration(donnees):
    entete(
        "SOUTENANCE", "Démonstration interactive",
        "Rejouer les mesures d’un compteur virtuel et observer les décisions au fil du temps.",
    )
    gauche, droite, vitesse = st.columns([1.15, 1.25, .85])
    with gauche:
        scenario = st.selectbox("Situation", list(SCENARIOS), format_func=SCENARIOS.get, key="demo_scenario")
    with droite:
        domaine, plage = _selection(donnees, scenario)
    with vitesse:
        cadence = st.selectbox("Vitesse de lecture", [1, 3, 12], index=1,
                               format_func=lambda n: f"{n} relevé(s) par seconde")
    mesures = donnees.mesures
    vue = troncon(mesures, *domaine)
    chemin = ROOT / "models/waterguard_ml.joblib"
    try:
        date_modele = chemin.stat().st_mtime_ns
    except OSError:
        date_modele = None
    choix = donnees.validation.loc[donnees.validation.f1_validation.idxmax()]
    sortie = _inference(mesures.debit_l_min, choix, date_modele)

    if sortie.cause_secours:
        st.warning(f"Mode de secours · {sortie.cause_secours} Seuil fixe de "
                   f"{nombre(REGLE_REFERENCE.seuil, 2)} L/min sur {REGLE_REFERENCE.minutes} min.")
    else:
        st.caption(
            f"Relecture des débits synthétiques avec inférence locale sur le modèle entraîné "
            f"{METHODES[sortie.methode]}, au seuil de probabilité {nombre(sortie.seuil, 2)}. "
            "Seuls le débit du relevé et ses valeurs passées alimentent la décision."
        )

    identite = (scenario, *domaine)
    if "lecteur" not in st.session_state or st.session_state.lecteur["identite"] != identite:
        st.session_state.lecteur = {"identite": identite, "position": 0,
                                    "actif": False, "total": len(vue)}
    lecteur = st.session_state.lecteur
    en_cours = lecteur["actif"]
    fin = lecteur["position"] >= len(vue)
    boutons = st.columns(4)
    for colonne, libelle, action, indisponible in zip(
        boutons,
        ("Démarrer" if lecteur["position"] == 0 else "Reprendre", "Pause", "Réinitialiser", "Pas suivant"),
        ("lancer", "pause", "reinitialiser", "pas"),
        (en_cours or fin, not en_cours, False, en_cours or fin),
    ):
        with colonne:
            st.button(libelle, on_click=_commande, args=(action,), disabled=indisponible,
                      type="primary" if action == "lancer" else "secondary", width="stretch")

    @st.fragment(run_every=1 if en_cours else None)
    def lecture():
        etat = st.session_state.lecteur
        if etat["actif"]:
            # Streamlit exécute aussi le fragment pendant le rendu de la page.
            # Le premier relevé a déjà été avancé par le bouton Démarrer.
            if st.session_state.get("_demo_rendu_initial", False):
                st.session_state._demo_rendu_initial = False
            else:
                etat["position"] = min(etat["position"] + cadence, len(vue))
            if etat["position"] == len(vue):
                etat["actif"] = False
                st.rerun()
        _afficher_relecture(vue, domaine, scenario, plage, sortie, etat)

    st.session_state._demo_rendu_initial = en_cours
    lecture()


def _afficher_relecture(vue, domaine, scenario, plage, sortie, etat):
    position = etat["position"]
    st.progress(position / len(vue), text=f"{position} / {len(vue)} relevés reçus")
    if position == 0:
        st.info("Démarrez la lecture ou avancez d’un relevé pour recevoir les premières mesures.")
        return

    visible = vue.iloc[:position]
    derniere = visible.iloc[-1]
    temps_courant = derniere.timestamp + PAS
    alertes = sortie.alertes.loc[visible.index]
    active = bool(alertes.iloc[-1])
    decision = "Alerte fuite" if active else "Aucune alerte"
    probabilite = sortie.probabilites.loc[derniere.name] if sortie.probabilites is not None else None
    commentaire = f"Probabilité {nombre(100 * probabilite, 1)} %" if probabilite is not None else "Règle à seuil fixe"
    etat_texte = "Lecture terminée" if position == len(vue) else "En lecture" if etat["actif"] else "En pause"
    cartes([
        ("Débit du capteur", f"{nombre(derniere.debit_l_min, 2)} L/min", f"Disponible {heure(temps_courant)}", "blue"),
        ("État du système", etat_texte, SCENARIOS[scenario], "green"),
        ("Décision", decision, commentaire, "red" if active else "green"),
        ("Volume gaspillé estimé", f"{nombre(visible.volume_perdu_l.sum(), 1)} L",
         "Cumul simulé des relevés affichés", "red"),
    ])

    verite = [(plage[0], min(plage[1], temps_courant))] if plage and plage[0] < temps_courant else []
    graphique(
        courbe(visible, "Débit reçu pendant la démonstration", domaine=domaine,
               plafond=max(vue.debit_l_min.max() * 1.1, 0.1),
               alertes=intervalles(visible.timestamp, alertes),
               fuites=verite if scenario == "anormal" else [],
               limites=verite if scenario == "limite" else []),
        f"Dernier relevé disponible {heure(temps_courant)}. {decision}. "
        "Le volume de fuite est fourni par le simulateur et n’entre pas dans la décision.",
    )
    if alertes.any():
        premiers = [heure(debut + PAS) for debut, _ in intervalles(visible.timestamp, alertes)]
        st.caption("Début des épisodes visibles · " + " · ".join(premiers))

