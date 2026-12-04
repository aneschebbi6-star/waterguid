"""Point d'entrée Streamlit du prototype pédagogique WaterGuard ML."""

import streamlit as st

from waterguard.analyse import analyse
from waterguard.data import CLASSIQUES, MODELES, ROOT, charger_donnees
from waterguard.demo import demonstration
from waterguard.experience import traitement
from waterguard.metrics import evaluer
from waterguard.presentation import accueil, generation, modelisation

st.set_page_config(page_title="WaterGuard ML", page_icon=":material/water_drop:", layout="wide")


@st.cache_data(show_spinner=False)
def references():
    donnees = charger_donnees()
    analyses = {
        nom: evaluer(donnees.mesures, donnees.fuites, table[nom])
        for table, methodes in ((donnees.classiques, CLASSIQUES), (donnees.ml, MODELES))
        for nom in methodes
    }
    return donnees, analyses


def main():
    st.html(ROOT / "assets/dashboard.css")
    try:
        donnees, analyses = references()
    except (ValueError, TypeError) as exc:
        st.error(f"Données de référence indisponibles ou incohérentes. {exc}")
        st.info("Vérifiez que les dossiers data/simulation, results/classical et results/ml "
                "sont présents à côté de app.py. Le README indique l’ordre des notebooks pour les régénérer.")
        return

    etapes = [
        st.Page(modelisation, title="Modélisation", icon=":material/schema:", url_path="modelisation"),
        st.Page(lambda: generation(donnees), title="Génération des données",
                icon=":material/monitoring:", url_path="donnees"),
        st.Page(lambda: traitement(donnees, analyses), title="Traitement et décision",
                icon=":material/tune:", url_path="traitement"),
        st.Page(lambda: analyse(donnees, analyses), title="Analyse des résultats",
                icon=":material/analytics:", url_path="analyse"),
    ]
    intro = st.Page(lambda: accueil(donnees, etapes), title="Accueil",
                    icon=":material/home:", url_path="accueil", default=True)
    demo = st.Page(lambda: demonstration(donnees), title="Démonstration",
                   icon=":material/play_circle:", url_path="demonstration")
    page = st.navigation([intro, *etapes, demo], position="hidden")
    with st.sidebar:
        st.html("""
            <div class="wg-brand">
              <div class="wg-brand-icon" aria-hidden="true"><span class="wg-drop"></span></div>
              <div><div class="wg-brand-name">WaterGuard ML</div><small>Smart Detection. Less Waste.</small></div>
            </div>
        """)
        st.page_link(intro, width="stretch")
        st.caption("ÉTAPES DU PROJET")
        for etape in etapes:
            st.page_link(etape, width="stretch")
        st.divider()
        st.page_link(demo, width="stretch")
        st.caption("Prototype IoT · Simulations Python")
    page.run()


main()

