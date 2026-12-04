"""Accueil, architecture IoT et données synthétiques."""

import pandas as pd
import streamlit as st

from waterguard.charts import courbe
from waterguard.data import PAS, PAS_MIN, jours_normaux, periodes_limites
from waterguard.ui import cadrer, cartes, entete, graphique, heure, journee, nombre, schema, telecharger, troncon

CHAINE = [
    ("Compteur virtuel", "Débit en L/min"),
    ("Collecte des données", "Une mesure toutes les 5 min"),
    ("Traitement Python", "Historique et fenêtres"),
    ("Détection d’anomalies", "Règles et modèle ML"),
    ("Alerte", "Journal et évaluation"),
]
COUCHES = [
    ("Perception", "Un débitmètre virtuel mesure le débit moyen en L/min."),
    ("Communication", "Une mesure toutes les cinq minutes est transmise localement via Python et un CSV."),
    ("Traitement", "Pandas prépare les relevés. Python applique les règles, la moyenne glissante et le modèle."),
    ("Application", "Streamlit affiche les alertes, leur journal et les résultats de l’évaluation."),
]


def cartes_simulation(donnees):
    duree = donnees.mesures.timestamp.iloc[-1] + PAS - donnees.mesures.timestamp.iloc[0]
    cartes([
        ("Durée simulée", f"{nombre(duree / pd.Timedelta(days=1))} jours", "Une habitation virtuelle", "blue"),
        ("Mesures produites", nombre(len(donnees.mesures)), "Débit moyen par intervalle", "blue"),
        ("Pas d’acquisition", f"{PAS_MIN} min", "Entre deux relevés", "green"),
        ("Fuites injectées", nombre(len(donnees.fuites)), "Événements connus pour l’évaluation", "red"),
    ])


def accueil(donnees, pages):
    st.html("""
      <section class="wg-hero">
        <div>
          <div class="wg-kicker">PROJET IOT · SIMULATION PYTHON</div>
          <h1>WaterGuard ML</h1>
          <p><strong>Smart Detection. Less Waste.</strong><br>
          Détecter une fuite d’eau à partir des mesures d’un compteur virtuel.</p>
        </div>
        <div class="wg-wave" aria-hidden="true"><span class="wg-drop"></span></div>
      </section>
    """)
    cartes_simulation(donnees)
    st.subheader("Du compteur à l’alerte")
    schema(CHAINE, "Chaîne de traitement du compteur d’eau virtuel")
    gauche, droite = st.columns([1.35, 1])
    with gauche:
        with st.container(border=True):
            st.subheader("Le problème")
            st.write(
                "Une fuite discrète peut gaspiller de l’eau pendant des heures. Un débit prolongé "
                "peut aussi correspondre à un usage légitime. Comment les distinguer à partir des relevés ?"
            )
            st.write(
                "WaterGuard simule une habitation, signale les intervalles suspects et compare les alertes "
                "aux fuites injectées. Le résident ou le gestionnaire peut ensuite décider de vérifier "
                "l’installation. Le prototype fonctionne entièrement en Python, sans matériel physique."
            )
    with droite:
        with st.container(border=True):
            st.subheader("Parcours du projet")
            for page, texte in zip(pages, (
                "Architecture et hypothèses",
                "Débits et trois situations",
                "Règles, apprentissage et alertes",
                "Indicateurs et interprétation",
            )):
                st.page_link(page, help=texte, width="stretch")


def modelisation():
    entete(
        "ÉTAPE 1 · § 14.1", "Modélisation",
        "Suivre le trajet d’une mesure de débit, du capteur virtuel jusqu’à la décision de vérifier une fuite.",
    )
    st.subheader("Les quatre couches du système IoT")
    schema(COUCHES, "Perception, communication, traitement et application")
    gauche, droite = st.columns(2)
    with gauche:
        with st.container(border=True):
            st.subheader("Usagers et décisions")
            st.write("Un résident, un propriétaire ou une équipe de maintenance cherche à repérer un écoulement suspect.")
            st.write(
                "Chaque relevé indique l’heure de début de son intervalle et un débit moyen. Python "
                "analyse le débit courant et son historique, puis journalise le début et la fin d’une alerte. "
                "L’utilisateur peut vérifier le compteur ou la plomberie. L’action simulée s’arrête au signalement."
            )
        with st.container(border=True):
            st.subheader("Hypothèses")
            st.markdown("""
- Une habitation et un compteur virtuels.
- Une mesure de débit moyen disponible à la fin de chaque intervalle de cinq minutes.
- Des usages domestiques générés en Python et des fuites artificielles de débit constant.
- Une transmission locale de fichiers et une interface logicielle sur données simulées.
""")
    with droite:
        with st.container(border=True):
            st.subheader("Limites")
            st.write(
                "Un compteur unique mesure la consommation globale. Il ne localise pas la fuite. "
                "Un arrosage peut ressembler à une fuite continue, et une variation rapide est lissée "
                "par le débit moyen sur cinq minutes. Les mesures sont régulières et le jeu de référence "
                "ne simule ni bruit de capteur ni perte de relevés."
            )
            st.write(
                "L’architecture est entièrement simulée. Un déploiement physique demanderait un débitmètre, "
                "une transmission éprouvée et une validation sur site."
            )


DICTIONNAIRE = [
    ("timestamp", "Début de l’intervalle. Mesure disponible cinq minutes plus tard.", "Date et heure"),
    ("debit_l_min", "Débit total mesuré par le capteur virtuel", "L/min"),
    ("debit_normal_l_min", "Part du débit liée aux usages légitimes", "L/min"),
    ("debit_fuite_l_min", "Débit de fuite connu du simulateur", "L/min"),
    ("volume_perdu_l", "Débit de fuite multiplié par la durée de l’intervalle", "L"),
    ("scenario", "Situation normale, limite ou anormale", "Catégorie"),
    ("fuite_reelle, event_id", "Présence et identifiant d’une fuite simulée", "0/1, identifiant"),
    ("heure, minute, jour, weekend", "Informations calendaires dérivées de l’horodatage", "Heure, minute, jour, 0/1"),
]


def generation(donnees):
    entete(
        "ÉTAPE 2 · § 14.2", "Génération des données",
        "Observer la signature d’un usage intermittent, d’un usage prolongé et d’une fuite continue.",
    )
    cartes_simulation(donnees)
    st.write(
        "Le notebook de simulation utilise la graine 42 pour placer les usages domestiques. "
        "Il répartit le volume de chaque usage selon son recouvrement avec les intervalles "
        "de cinq minutes. Il ajoute ensuite les usages prolongés et les fuites continues, avec "
        "leurs bornes connues pour contrôler les alertes."
    )
    normal, limite, fuite = st.columns(3)
    mesures = donnees.mesures
    periodes = periodes_limites(mesures)
    with normal:
        jour = st.selectbox("Journée normale", jours_normaux(mesures), index=2,
                            format_func=lambda date: heure(date, "%d/%m/%Y"))
    with limite:
        usage = st.selectbox("Usage prolongé", periodes,
                             format_func=lambda plage: f"{heure(plage[0])} – {heure(plage[1], '%H:%M')}")
    with fuite:
        identifiant = st.selectbox("Fuite simulée", donnees.fuites.event_id,
                                   format_func=lambda identifiant: f"Fuite {identifiant}")
    evenement = donnees.fuites.set_index("event_id").loc[identifiant]
    domaine_normal = journee(jour)
    domaine_limite = journee(usage[0].normalize())
    domaine_fuite = cadrer(mesures, evenement.debut, evenement.fin_exclusive, marge=120)
    echantillons = [troncon(mesures, *domaine) for domaine in (domaine_normal, domaine_limite, domaine_fuite)]
    plafond = max(d.debit_l_min.max() for d in echantillons) * 1.10
    with normal:
        graphique(courbe(echantillons[0], "Situation normale", plafond=plafond, domaine=domaine_normal, compact=True),
                  "Douches, robinets, toilettes et appareils créent des pics. Entre deux usages, le débit revient à zéro.")
    with limite:
        graphique(courbe(echantillons[1], "Situation limite", limites=[usage],
                         plafond=plafond, domaine=domaine_limite, compact=True),
                  f"L’usage légitime dure {nombre((usage[1] - usage[0]) / pd.Timedelta(minutes=1))} min. "
                  "Sa continuité peut être confondue avec une fuite.")
    with fuite:
        graphique(courbe(echantillons[2], f"Situation anormale · {identifiant}",
                         fuites=[(evenement.debut, evenement.fin_exclusive)],
                         plafond=plafond, domaine=domaine_fuite, compact=True, annoter_fuite=True),
                  f"Début {heure(evenement.debut)}, fin {heure(evenement.fin_exclusive)}. "
                  f"La fuite ajoute {nombre(evenement.debit_fuite_l_min, 2)} L/min en continu aux usages légitimes.")
    st.caption("Les trois graphiques partagent la même échelle de débit. Le troisième cadre la fuite sélectionnée.")

    dictionnaire, exports = st.tabs(["Variables et unités", "Aperçu et téléchargements"])
    with dictionnaire:
        st.dataframe(pd.DataFrame(DICTIONNAIRE, columns=["Variable CSV", "Signification", "Unité"]),
                     hide_index=True, width="stretch")
    with exports:
        selection = st.selectbox("Série à afficher", ["Normale", "Limite", "Fuite simulée"])
        vue = dict(zip(["Normale", "Limite", "Fuite simulée"], echantillons))[selection]
        st.dataframe(vue.head(20), hide_index=True, width="stretch")
        gauche, milieu, droite = st.columns(3)
        with gauche:
            telecharger("Télécharger la sélection", "mesures", debut=vue.timestamp.iloc[0].isoformat(),
                         fin=(vue.timestamp.iloc[-1] + PAS).isoformat())
        with milieu:
            telecharger("Télécharger toutes les mesures", "mesures")
        with droite:
            telecharger("Télécharger les fuites", "fuites")
    with st.expander("Jeu d’origine exploré dans data-vis.ipynb"):
        st.write(
            "Le fichier préparé data_cum_cleaned.csv contient des profils d’origine en colonnes, "
            "sans horodatage par relevé et avec une unité de mesure non confirmée. L’audit conserve "
            "les codes de classe tels quels. La simulation, l’entraînement montré ici et le test des "
            "alertes utilisent des séries synthétiques indépendantes de ce fichier."
        )

