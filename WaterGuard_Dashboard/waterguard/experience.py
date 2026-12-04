"""Expérimentation des règles et lecture du journal d'alertes."""

import pandas as pd
import streamlit as st

from waterguard.charts import courbe
from waterguard.data import CLASSIQUES, METHODES, PAS
from waterguard.detection import REGLE_REFERENCE, Reglage, detecter_classique
from waterguard.metrics import evaluer, intervalles
from waterguard.ui import (
    cartes, date_fr, decimal_fr, entete, graphique, journee, nombre,
    telecharger, troncon,
)


def choix_fuite(fuites, libelle, key):
    identifiant = st.selectbox(libelle, fuites.event_id, key=key,
                               format_func=lambda valeur: f"Fuite {valeur}")
    return fuites.set_index("event_id").loc[identifiant]


def resume_detection(bilan, nb_fuites, inclure_volume_total=False):
    volume_total = bilan["volume_total_l"]
    perte = bilan["perte_avant_l"]
    volume = ("Volume gaspillé estimé", f"{nombre(volume_total, 1)} L",
              f"Dont {nombre(perte, 1)} L avant alerte ou fin de fuite", "red")
    if not inclure_volume_total:
        volume = ("Volume avant détection", f"{nombre(perte, 1)} L", "Inclut les fuites manquées", "red")
    delai = bilan["delai_moyen_min"]
    cartes([
        ("Fuites détectées", f'{bilan["fuites_detectees"]} / {nb_fuites}', "Événements simulés", "green"),
        ("Fausses alertes", nombre(bilan["fausses_alertes"]), "Épisodes sans recouvrement", "orange"),
        ("Délai moyen", f"{nombre(delai, 1)} min" if pd.notna(delai) else "Non mesuré",
         "Sur les fuites détectées", "blue"),
        volume,
    ])


def plages_visibles(plages, domaine, decalage=pd.Timedelta(0)):
    return [(debut, fin) for debut, fin in plages
            if debut + decalage < domaine[1] and fin + decalage > domaine[0]]


def traitement(donnees, analyses):
    entete(
        "ÉTAPE 3 · § 14.3", "Traitement et décision",
        "Régler un détecteur classique et observer comment ses décisions changent sur les mêmes relevés.",
    )
    classiques, apprentissage, historique = st.tabs(
        ["Règles classiques", "Machine Learning", "Historique des alertes"]
    )
    with classiques:
        colonne_methode, colonne_seuil, colonne_fenetre = st.columns([1.25, 1, 1])
        with colonne_methode:
            methode = st.selectbox("Règle à appliquer", list(CLASSIQUES), format_func=CLASSIQUES.get)
        with colonne_seuil:
            seuil = st.slider("Seuil minimal (L/min)", .05, 4.0, REGLE_REFERENCE.seuil, .05)
        with colonne_fenetre:
            minutes = st.slider("Persistance / fenêtre (min)", 5, 180, REGLE_REFERENCE.minutes, 5)
        reglage = Reglage(seuil, minutes // 5)
        mesures = donnees.mesures
        calcule = detecter_classique(mesures.debit_l_min, reglage)
        experience = evaluer(mesures, donnees.fuites, calcule[methode])
        resume_detection(experience.bilan, len(donnees.fuites))
        st.caption(
            f"Résultats recalculés sur les {nombre(len(mesures))} mesures. Référence du notebook 03 "
            f"avec 0,10 L/min et 60 min. Réglage affiché sur {reglage.echantillons} mesure(s) de 5 min."
        )

        debut, fin = mesures.timestamp.iloc[[0, -1]]
        jour = st.date_input("Journée à afficher", donnees.fuites.debut.iloc[0].date(), debut.date(), fin.date())
        domaine = journee(pd.Timestamp(jour))
        vue = troncon(mesures, *domaine)
        detail = calcule.loc[vue.index]
        est_fixe = methode == "alerte_A"
        suspect = "suspect_A" if est_fixe else "suspect_B"
        zones_fuite = list(zip(donnees.fuites.debut, donnees.fuites.fin_exclusive))
        alertes = plages_visibles(intervalles(mesures.timestamp, calcule[methode]), domaine, PAS)
        figure = courbe(
            vue, f"{CLASSIQUES[methode]} · {jour:%d/%m/%Y}", domaine=domaine,
            fuites=plages_visibles(zones_fuite, domaine), alertes=alertes,
            suspects=plages_visibles(intervalles(mesures.timestamp, calcule[suspect]), domaine),
            seuil=seuil if est_fixe else detail.seuil_adaptatif,
            moyenne=None if est_fixe else detail.moyenne_glissante,
        )
        lecture = (
            f"{len(alertes)} épisode(s) visible(s) pour cette journée. Les zones orange signalent la "
            "condition de débit à surveiller. Le pointillé rouge marque le début d’une alerte confirmée. "
            "Une hausse du seuil ou de la persistance peut retarder ou supprimer une alerte."
        )
        graphique(figure, lecture)

        with st.expander("Pseudocode et paramètres", expanded=True):
            if est_fixe:
                st.code("""Pour chaque nouvelle mesure de débit
    Si débit ≥ seuil, ajouter 1 à la séquence de mesures
    Sinon remettre la séquence à 0
    Alerte active si séquence ≥ nombre de mesures requis""", language=None)
                st.write("À 12 mesures consécutives, 60 minutes d’écoulement ont été observées.")
            else:
                st.code("""Pour chaque nouvelle mesure de débit
    Calculer la moyenne des N mesures les plus récentes
    Calculer le 20e percentile de l’historique avant cette fenêtre
    seuil adaptatif = maximum(seuil minimal, percentile + 0,05 L/min)
    Alerte active si la moyenne atteint le seuil adaptatif
        et si les N débits de la fenêtre sont strictement positifs""", language=None)
                st.write(
                    "La moyenne attend N relevés et n’utilise aucune mesure future. "
                    "La référence utilise jusqu’à 288 relevés antérieurs à la fenêtre, "
                    "avec un minimum de 12 relevés. Si l’historique est trop court, le percentile vaut zéro."
                )

    with apprentissage:
        _apprentissage(donnees, analyses)

    with historique:
        choix = st.selectbox(
            "Méthode du journal", ["experience", *METHODES],
            format_func=lambda nom: "Règle et réglages interactifs" if nom == "experience" else METHODES[nom],
        )
        evaluation = experience if choix == "experience" else analyses[choix]
        parametres = {"seuil": seuil, "minutes": minutes} if choix == "experience" else {}
        journal(evaluation, methode if choix == "experience" else choix, parametres)


def _apprentissage(donnees, analyses):
    st.subheader("Des caractéristiques tirées du débit")
    st.write(
        "Une caractéristique résume un aspect des mesures. Le notebook utilise le débit courant, "
        "la moyenne, le minimum, l’écart-type et la proportion de valeurs au-dessus de 0,05 L/min "
        "sur les 3, 12 et 24 derniers relevés, puis la longueur de l’écoulement continu au-dessus "
        "de ce même seuil. Au démarrage, il calcule ces résumés avec les mesures déjà disponibles."
    )
    st.markdown("""
1. **Entraînement** — Huit séries simulées apprennent aux modèles à associer les caractéristiques à une fuite ou à son absence.
2. **Validation** — Trois autres séries servent à choisir le seuil de probabilité de chaque modèle en maximisant le score F1.
3. **Test** — Les 30 jours de référence servent à comparer les modèles et les règles classiques. La présence réelle de fuite, son débit et le scénario servent uniquement à évaluer les décisions.
""")
    st.write(
        "La régression logistique combine les caractéristiques. La forêt aléatoire agrège "
        "les décisions de plusieurs arbres. Le boosting de gradient ajoute des arbres successifs "
        "pour corriger les erreurs des précédents."
    )
    validation = donnees.validation.sort_values("f1_validation", ascending=False).copy()
    validation["f1_test"] = validation.modele.map({nom: ev.bilan["f1"] for nom, ev in analyses.items()})
    validation["modele"] = validation.modele.map(METHODES)
    st.dataframe(validation, hide_index=True, width="stretch", column_config={
        "modele": "Modèle", "seuil": decimal_fr("Seuil de probabilité", 2),
        "f1_validation": decimal_fr("F1 · validation", 3), "f1_test": decimal_fr("F1 · test", 3),
    })
    meilleur = validation.iloc[0]
    st.write(
        f"Le modèle retenu, **{meilleur.modele}**, a obtenu le meilleur F1 en validation "
        f"(**{nombre(meilleur.f1_validation, 3)}**) au seuil de "
        f"**{nombre(meilleur.seuil, 2)}**. Sur le test indépendant, son F1 vaut "
        f"**{nombre(meilleur.f1_test, 3)}**. Ce score de test n’a pas servi à choisir le modèle."
    )


def journal(evaluation, methode, parametres):
    st.subheader("Épisodes d’alerte")
    filtre = st.radio("Afficher", ["Tous", "Recouvre une fuite", "Fausse alerte"], horizontal=True)
    table = evaluation.alertes.assign(methode=METHODES[methode])
    if filtre != "Tous":
        table = table.loc[table.statut.eq(filtre)]
    st.dataframe(table, hide_index=True, width="stretch", column_order=[
        "debut", "fin", "duree_min", "methode", "fuites", "statut",
    ], column_config={
        "debut": date_fr("Début de l’alerte"), "fin": date_fr("Fin de l’alerte"),
        "duree_min": "Durée (min)", "methode": "Méthode", "fuites": "Fuite(s) recouverte(s)", "statut": "Statut",
    })
    st.caption(
        "L’alerte débute lorsque le relevé déclencheur est disponible et se termine lorsque le premier "
        "relevé hors alerte est disponible. Un épisode sans recouvrement avec une fuite est une fausse alerte."
    )
    telecharger("Télécharger le journal", "journal", methode=methode, filtre=filtre, **parametres)
    manquees = evaluation.evenements.loc[~evaluation.evenements.detectee]
    if manquees.empty:
        st.success("Toutes les fuites simulées ont été détectées avec cette stratégie.")
    else:
        st.warning(f"{len(manquees)} fuite(s) manquée(s).")
        st.dataframe(manquees[["event_id", "debut", "fin_exclusive", "volume_perdu_l"]], hide_index=True,
                     width="stretch", column_config={
                         "event_id": "Fuite", "debut": date_fr("Début"),
                         "fin_exclusive": date_fr("Fin"), "volume_perdu_l": decimal_fr("Volume perdu (L)"),
                     })

