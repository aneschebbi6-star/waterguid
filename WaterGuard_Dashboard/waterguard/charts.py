"""Graphiques académiques Matplotlib avec axes, unités et annotations."""

import matplotlib.dates as mdates
from matplotlib.figure import Figure
import numpy as np
import pandas as pd

from waterguard.data import PAS

BLEU = "#0284C7"
ENCRE = "#0F172A"
VERT = "#16A34A"
ORANGE = "#F59E0B"
ROUGE = "#DC2626"
ATTENUE = "#475569"
COULEURS = [BLEU, "#0369A1", "#475569", "#64748B", VERT]


def axes_base(largeur, hauteur):
    figure = Figure(figsize=(largeur, hauteur), layout="constrained", facecolor="white")
    axes = figure.subplots()
    axes.set_axisbelow(True)
    axes.grid(axis="y", color="#E2E8F0", linewidth=.8)
    axes.spines[["top", "right"]].set_visible(False)
    axes.spines[["left", "bottom"]].set_color("#CBD5E1")
    axes.tick_params(colors=ATTENUE, labelsize=9, length=0, pad=5)
    return figure, axes


def courbe(
    mesures, titre, *, fuites=(), limites=(), alertes=(), suspects=(),
    seuil=None, moyenne=None, detection=None, debut_fuite=None,
    plafond=None, domaine=None, compact=False, annoter_fuite=False,
):
    figure, axes = axes_base(5.0 if compact else 10.3, 3.05 if compact else 3.6)
    temps = mesures.timestamp
    axes.step(temps + PAS, mesures.debit_l_min, where="pre", color=BLEU, linewidth=1.6,
              label="Débit mesuré", zorder=3)
    if not mesures.empty:
        axes.hlines(mesures.debit_l_min.iloc[0], temps.iloc[0], temps.iloc[0] + PAS,
                    color=BLEU, linewidth=1.6, zorder=3)
    for plages, couleur, alpha, libelle, decaler in (
        (limites, ORANGE, .20, "Usage prolongé", False),
        (fuites, ROUGE, .14, "Fuite simulée", False),
        (suspects, ORANGE, .17, "Condition suspecte", False),
        (alertes, ROUGE, .10, "Alerte active", True),
    ):
        for i, (debut, fin) in enumerate(plages):
            if decaler:
                # La décision d'une mesure devient visible à la fin de l'intervalle.
                debut, fin = debut + PAS, fin + PAS
                axes.axvline(debut, color=ROUGE, linewidth=1, linestyle=":", alpha=.65)
            axes.axvspan(debut, fin, facecolor=couleur, alpha=alpha, lw=0,
                         edgecolor=couleur, hatch="///" if decaler else None,
                         label=libelle if i == 0 else None)
    if annoter_fuite:
        for debut, fin in fuites:
            for instant, libelle, decalage, alignement in (
                (debut, "Début", 4, "left"), (fin, "Fin", -4, "right"),
            ):
                axes.axvline(instant, color=ROUGE, linewidth=1, alpha=.7)
                axes.annotate(libelle, (instant, .88), xycoords=("data", "axes fraction"),
                              xytext=(decalage, 0), textcoords="offset points",
                              ha=alignement, color=ROUGE, fontsize=8)
    if seuil is not None:
        if np.isscalar(seuil):
            axes.axhline(seuil, color=ATTENUE, linewidth=1.15, linestyle="--", label="Seuil")
        else:
            axes.step(temps + PAS, seuil, where="pre", color=ATTENUE, linewidth=1.2,
                      linestyle="--", label="Seuil adaptatif")
    if moyenne is not None:
        axes.plot(temps + PAS, moyenne, color=VERT, linewidth=1.4, label="Moyenne glissante")
    if pd.notna(detection):
        axes.axvline(detection, color=ROUGE, linestyle="--", lw=1.5, label="Première détection")
        if debut_fuite is not None:
            delai = int((detection - debut_fuite).total_seconds() / 60)
            axes.annotate(f"{delai} min", (detection, .89), xycoords=("data", "axes fraction"),
                          xytext=(5, 0), textcoords="offset points", color=ROUGE, fontsize=10,
                          fontweight="semibold")
    if domaine is not None:
        axes.set_xlim(*domaine)
    axes.set_ylim(bottom=0, top=plafond)
    locator = mdates.AutoDateLocator(minticks=3, maxticks=6 if compact else 9)
    axes.xaxis.set_major_locator(locator)
    axes.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M" if domaine and
                                   domaine[1] - domaine[0] <= pd.Timedelta(days=1)
                                   else "%d/%m %H:%M"))
    axes.set_title(titre, loc="left", color=ENCRE, fontsize=13, fontweight="bold", pad=12)
    axes.set_xlabel("Heure simulée (h:min)", color=ATTENUE, fontsize=9)
    axes.set_ylabel("Débit (L/min)", color=ATTENUE, fontsize=9)
    if fuites or limites or alertes or suspects or seuil is not None or moyenne is not None:
        axes.legend(loc="upper center", bbox_to_anchor=(.5, -.23 if compact else -.22),
                    ncols=2 if compact else 3, frameon=False, fontsize=8)
    return figure


def barres(libelles, valeurs, titre, unite, decimales=0):
    figure, axes = axes_base(6.2, 2.8)
    valeurs = np.asarray(valeurs, dtype=float)
    positions = np.arange(len(libelles))
    rectangles = axes.barh(positions, np.nan_to_num(valeurs, nan=0), color=COULEURS[:len(libelles)],
                           height=.48)
    labels = [
        f"{v:.{decimales}f}".replace(".", ",") if np.isfinite(v) else "Non mesuré"
        for v in valeurs
    ]
    axes.bar_label(rectangles, labels=labels, padding=5, color=ENCRE, fontsize=9)
    axes.set_xlim(left=0, right=max(1, np.nan_to_num(valeurs).max()) * 1.28)
    axes.set_yticks(positions, labels=libelles)
    axes.invert_yaxis()
    axes.grid(False, axis="y")
    axes.grid(axis="x", color="#E2E8F0", linewidth=.8)
    axes.set_title(titre, loc="left", color=ENCRE, fontsize=13, fontweight="bold", pad=12)
    axes.set_xlabel(unite, color=ATTENUE, fontsize=9)
    axes.set_ylabel("Méthode", color=ATTENUE, fontsize=9)
    return figure

