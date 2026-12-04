"""Lecture académique des résultats du test simulé commun."""

import pandas as pd
import streamlit as st

from waterguard.charts import barres, courbe
from waterguard.data import CLASSIQUES, METHODES, PAS, SCENARIOS
from waterguard.experience import plages_visibles, choix_fuite, resume_detection
from waterguard.metrics import intervalles
from waterguard.ui import cadrer, date_fr, decimal_fr, entete, graphique, heure, nombre, telecharger, troncon


def analyse(donnees, analyses):
    entete(
        "ÉTAPE 4 · § 14.4", "Analyse des résultats",
        "Mesurer le compromis entre les fuites détectées, les fausses alertes, le délai et le volume perdu.",
    )
    methode = st.selectbox("Méthode de référence", list(METHODES), format_func=METHODES.get)
    evaluation = analyses[methode]
    bilan = evaluation.bilan
    resume_detection(bilan, len(donnees.fuites), inclure_volume_total=True)

    with st.expander("Définition, calcul et interpretation des quatre indicateurs", expanded=True):
        _definitions(bilan, len(donnees.fuites))
    evenements, comparaison, scenarios = st.tabs(
        ["Fuites et détections", "Comparaison des stratégies", "Comparaison des situations"]
    )
    with evenements:
        _evenements(donnees, evaluation, methode)
    with comparaison:
        _comparaison(analyses)
    with scenarios:
        _scenarios(evaluation, methode)

    gauche, droite = st.columns(2)
    with gauche:
        with st.container(border=True):
            st.subheader("Limites du test")
            st.write(
                f"Les mesures sont synthétiques, sans capteur physique. Le test contient "
                f"{len(donnees.fuites)} fuites continues et peu de profils d’usage. Un débit prolongé "
                "d’origine légitime peut imiter une fuite. Les performances restent à valider "
                "dans des habitations réelles."
            )
    with droite:
        with st.container(border=True):
            st.subheader("Deux améliorations à tester")
            st.markdown("""
1. **Instrumenter plusieurs habitations** pour comparer les mesures d’un vrai débitmètre aux relevés simulés et documenter les alertes avec des événements vérifiés.
2. **Diversifier les simulations et le test indépendant** avec des fuites faibles ou intermittentes, des usages prolongés variés, du bruit et des relevés manquants.
""")


def _definitions(bilan, total_fuites):
    detectees = bilan["fuites_detectees"]
    fausses = bilan["fausses_alertes"]
    delai = bilan["delai_moyen_min"]
    lecture_delai = f"La moyenne est de {nombre(delai, 1)} min." if pd.notna(delai) else "Aucun délai n’est mesurable."
    st.markdown(f"""
- **Fuites détectées (événements)** — Compter les fuites dont au moins une mesure est classée en alerte pendant l’événement. **{detectees} sur {total_fuites}** sont repérées.
- **Fausses alertes (épisodes)** — Regrouper les mesures positives consécutives, puis compter les épisodes sans recouvrement avec une fuite simulée. **{fausses}** épisode(s) pourraient conduire à une vérification inutile.
- **Délai moyen (min)** — Soustraire le début de la fuite de l’heure de disponibilité du premier relevé en alerte. Le relevé devient disponible cinq minutes après le début de son intervalle. Si une alerte est déjà active, le premier relevé de la fuite confirme le recouvrement. La moyenne exclut les fuites manquées. {lecture_delai}
- **Volume gaspillé estimé (L)** — Additionner le débit de fuite simulé multiplié par 5 min pour chaque intervalle, soit **{nombre(bilan['volume_total_l'], 1)} L** sur le test. Le volume avant détection atteint **{nombre(bilan['perte_avant_l'], 1)} L** et inclut le volume entier des fuites manquées. Les **{nombre(bilan['economie_potentielle_l'], 1)} L** restants seraient économisables seulement avec une intervention immédiate idéale. Les alertes du prototype ne ferment aucune vanne.
""")


def _evenements(donnees, evaluation, methode):
    evenement = choix_fuite(donnees.fuites, "Événement à examiner", "analyse_fuite")
    detail = evaluation.evenements.set_index("event_id").loc[evenement.name]
    mesures = donnees.mesures
    domaine = cadrer(mesures, evenement.debut, evenement.fin_exclusive, marge=90)
    vue = troncon(mesures, *domaine)
    source = donnees.classiques if methode in CLASSIQUES else donnees.ml
    plages = plages_visibles(intervalles(mesures.timestamp, source[methode]), domaine, PAS)
    figure = courbe(
        vue, f"{evenement.name} · {METHODES[methode]}", domaine=domaine,
        fuites=[(evenement.debut, evenement.fin_exclusive)], alertes=plages,
        detection=detail.detection, debut_fuite=evenement.debut,
    )
    interpretation = (
        f"Première mesure en alerte disponible {heure(detail.detection)}, "
        f"soit {nombre(detail.delai_min)} min après le début."
        if detail.detectee else "Aucune mesure de cette fuite n’a déclenché d’alerte."
    )
    graphique(
        figure, f"La fuite est simulée de {heure(evenement.debut)} à {heure(evenement.fin_exclusive)}. "
        f"{interpretation} Le volume perdu avant détection ou fin de fuite est de "
        f"{nombre(detail.perte_avant_l, 2)} L."
    )
    table = evaluation.evenements.assign(
        statut=evaluation.evenements.detectee.map({True: "Détectée", False: "Manquée"})
    )
    st.dataframe(table, hide_index=True, width="stretch", column_order=[
        "event_id", "debut", "fin_exclusive", "statut", "detection",
        "delai_min", "volume_perdu_l", "perte_avant_l",
    ], column_config={
        "event_id": "Fuite", "debut": date_fr("Début"), "fin_exclusive": date_fr("Fin"),
        "statut": "Statut", "detection": date_fr("Première détection"),
        "delai_min": decimal_fr("Délai (min)"), "volume_perdu_l": decimal_fr("Volume total (L)", 2),
        "perte_avant_l": decimal_fr("Avant détection (L)", 2),
    })
    telecharger(table, "Télécharger le bilan des fuites", "bilan_fuites.csv")


def _comparaison(analyses):
    bilans = pd.DataFrame.from_dict({nom: evaluation.bilan for nom, evaluation in analyses.items()}, orient="index")
    colonnes = [
        ("fuites_detectees", "Fuites détectées", "Nombre d’événements", 0),
        ("fausses_alertes", "Fausses alertes", "Nombre d’épisodes", 0),
        ("delai_moyen_min", "Délai moyen de détection", "Minutes", 1),
        ("perte_avant_l", "Volume perdu avant détection", "Litres", 1),
    ]
    detectees = bilans.fuites_detectees
    meilleur_fuites = ", ".join(METHODES[nom] for nom in detectees.index[detectees.eq(detectees.max())])
    lectures = [
        f"Le meilleur résultat sur ce test est de {nombre(detectees.max())} fuite(s) détectée(s) "
        f"({meilleur_fuites}). Ce total indique la couverture du test, indépendamment du temps d’attente.",
        f"La référence par seuil fixe déclenche {nombre(bilans.loc['alerte_A', 'fausses_alertes'])} "
        f"fausses alertes et le boosting de gradient {nombre(bilans.loc['GradientBoosting', 'fausses_alertes'])}. "
        "Les modèles réagissent aussi à certains usages légitimes.",
        f"Le boosting de gradient passe en moyenne à {nombre(bilans.loc['GradientBoosting', 'delai_moyen_min'], 1)} min "
        f"contre {nombre(bilans.loc['alerte_A', 'delai_moyen_min'], 1)} min pour le seuil fixe, "
        "qui attend la persistance. Les fuites manquées sont exclues de ces moyennes.",
        f"La forêt aléatoire laisse s’écouler {nombre(bilans.loc['RandomForest', 'perte_avant_l'], 2)} L "
        f"avant alerte ou fin de fuite et génère {nombre(bilans.loc['RandomForest', 'fausses_alertes'])} "
        "fausses alertes. Une détection plus précoce réduit ce volume estimé, avec un coût en vérifications.",
    ]
    gauche, droite = st.columns(2)
    for i, ((cle, titre, unite, decimales), lecture) in enumerate(zip(colonnes, lectures)):
        with (gauche if i % 2 == 0 else droite):
            with st.container(border=True):
                graphique(barres(list(METHODES.values()), bilans[cle], titre, unite, decimales), lecture)

    with st.expander("Précision, rappel et F1 par mesure"):
        scores = bilans[["precision", "rappel", "f1"]].rename(index=METHODES).rename_axis("Méthode").reset_index()
        st.dataframe(scores, hide_index=True, width="stretch", column_config={
            "precision": decimal_fr("Précision", 3), "rappel": decimal_fr("Rappel", 3), "f1": decimal_fr("F1", 3),
        })
        st.caption("La précision mesure la part d’alertes justes parmi les relevés en alerte. "
                   "Le rappel mesure la part de relevés de fuite repérés. Le F1 combine les deux.")

    st.caption("Les cinq stratégies sont comparées sur les mêmes débits. Les paramètres classiques "
               "ont été fixés par hypothèse, sans validation indépendante. "
               "Les réglages interactifs de l’étape 3 s’évaluent séparément.")


def _scenarios(evaluation, methode):
    table = evaluation.scenarios.reindex(SCENARIOS)
    taux = table.taux_alerte * 100
    figure = barres(list(SCENARIOS.values()), taux, f"Part des relevés en alerte · {METHODES[methode]}",
                    "Pourcentage de relevés de la situation (%)", 1)
    figure.axes[0].set_ylabel("Situation")
    graphique(
        figure, f"Le taux atteint {nombre(taux['limite'], 1)} % pour les usages prolongés légitimes "
        f"et {nombre(taux['anormal'], 1)} % pendant les fuites. "
        "Un usage légitime continu peut dépasser le seuil assez longtemps pour produire une alerte. "
        "Les taux sont rapportés à l’effectif de chaque situation."
    )
    table = table.rename(index=SCENARIOS).rename_axis("Situation").reset_index()
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        "mesures": "Nombre de mesures", "taux_alerte": st.column_config.NumberColumn("Part en alerte", format="percent"),
    })

