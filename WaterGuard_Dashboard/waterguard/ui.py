"""Composants communs de lecture du dashboard."""

from base64 import b64encode
from html import escape
from io import BytesIO
from urllib.parse import urlencode

import pandas as pd
import streamlit as st

from waterguard.data import PAS


def nombre(valeur, decimales=0):
    if pd.isna(valeur):
        return "Non mesuré"
    return f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")


def heure(date, format="%d/%m à %H:%M"):
    return date.strftime(format) if pd.notna(date) else "—"


def entete(etape, titre, texte):
    st.html(f"""
        <header class="wg-page">
          <div class="wg-kicker">{escape(etape)}</div>
          <h1>{escape(titre)}</h1>
          <p>{escape(texte)}</p>
        </header>
    """)


def cartes(elements):
    blocs = [
        f'<div class="wg-card wg-{couleur}"><div class="wg-card-label">{escape(libelle)}</div>'
        f'<strong>{escape(valeur)}</strong><small>{escape(note)}</small></div>'
        for libelle, valeur, note, couleur in elements
    ]
    st.html('<div class="wg-kpis">' + "".join(blocs) + "</div>")


def schema(etapes, legende):
    blocs = [
        f'<div class="wg-flow-item"><b>{escape(titre)}</b><small>{escape(texte)}</small></div>'
        for titre, texte in etapes
    ]
    st.html(
        f'<div class="wg-flow" role="group" aria-label="{escape(legende)}" '
        f'style="--wg-cols:{len(etapes)}">' + "".join(blocs) + "</div>"
    )


def graphique(figure, interpretation):
    # Une URL en mémoire du serveur peut atteindre une autre instance Vercel.
    image = BytesIO()
    figure.savefig(image, format="png", dpi=150, bbox_inches="tight")
    source = b64encode(image.getvalue()).decode("ascii")
    st.html(f'<img style="display:block;width:100%;height:auto" '
            f'src="data:image/png;base64,{source}" alt="{escape(interpretation)}">')
    st.caption(interpretation)


def telecharger(libelle, export, **parametres):
    requete = "?" + urlencode(parametres) if parametres else ""
    url = f"/exports/{export}.csv{requete}"
    st.html(f'<a class="wg-export" href="{escape(url)}" download>{escape(libelle)}</a>')


def troncon(mesures, debut, fin):
    return mesures.loc[mesures.timestamp.ge(debut) & mesures.timestamp.lt(fin)]


def journee(jour):
    return jour, jour + pd.Timedelta(days=1)


def cadrer(mesures, debut, fin, marge=60):
    marge = pd.Timedelta(minutes=marge)
    return max(mesures.timestamp.iloc[0], debut - marge), min(mesures.timestamp.iloc[-1] + PAS, fin + marge)


def date_fr(libelle):
    return st.column_config.DatetimeColumn(libelle, format="DD/MM/YYYY HH:mm")


def decimal_fr(libelle, decimales=1):
    return st.column_config.NumberColumn(libelle, format=f"%.{decimales}f")

