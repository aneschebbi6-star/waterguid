"""Composants communs de lecture du dashboard."""

from html import escape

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
    st.pyplot(figure, width="stretch", alt=interpretation)
    st.caption(interpretation)


def telecharger(table, libelle, fichier):
    st.download_button(libelle, table.to_csv(index=False).encode("utf-8-sig"), fichier, "text/csv")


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

