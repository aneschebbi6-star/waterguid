"""Mesures d'évaluation communes aux règles et aux trois modèles de référence."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from waterguard.data import PAS, PAS_MIN


@dataclass(frozen=True)
class Evaluation:
    bilan: dict
    alertes: pd.DataFrame
    evenements: pd.DataFrame
    scenarios: pd.DataFrame


def intervalles(temps, signal):
    actif = signal.astype(bool)
    debuts = temps.loc[actif & ~actif.shift(fill_value=False)].to_numpy()
    fins = (temps.loc[actif & ~actif.shift(-1, fill_value=False)] + PAS).to_numpy()
    return list(zip(pd.to_datetime(debuts), pd.to_datetime(fins)))


def evaluer(mesures, fuites, prediction):
    prediction = prediction.astype(bool)
    if not prediction.index.equals(mesures.index):
        raise ValueError("Les décisions doivent être alignées sur les mesures de la simulation.")
    temps = mesures.timestamp
    reel = mesures.fuite_reelle.astype(bool)
    alertes = []
    # Les intervalles de débit sont [début, fin[. L'alerte devient visible un pas plus tard.
    for debut, fin in intervalles(temps, prediction):
        ids = fuites.loc[fuites.debut.lt(fin) & fuites.fin_exclusive.gt(debut), "event_id"].tolist()
        alertes.append({
            "debut": debut + PAS,
            "fin": fin + PAS,
            "duree_min": int((fin - debut).total_seconds() / 60),
            "fuites": ", ".join(ids),
            "statut": "Recouvre une fuite" if ids else "Fausse alerte",
        })

    evenements = []
    for fuite in fuites.itertuples(index=False):
        couverture = temps.ge(fuite.debut) & temps.lt(fuite.fin_exclusive)
        alertes_pendant = temps.loc[couverture & prediction]
        detection = alertes_pendant.iloc[0] + PAS if not alertes_pendant.empty else pd.NaT
        delai = (detection - fuite.debut).total_seconds() / 60 if pd.notna(detection) else np.nan
        avant = min(delai, fuite.duree_min) if pd.notna(delai) else fuite.duree_min
        evenements.append({
            "event_id": fuite.event_id, "debut": fuite.debut, "fin_exclusive": fuite.fin_exclusive,
            "volume_perdu_l": fuite.volume_perdu_l, "detection": detection,
            "detectee": pd.notna(detection), "delai_min": delai,
            "perte_avant_l": avant * fuite.debit_fuite_l_min,
        })

    journal = pd.DataFrame(alertes, columns=["debut", "fin", "duree_min", "fuites", "statut"])
    details = pd.DataFrame(evenements)
    tp = int((prediction & reel).sum())
    fp = int((prediction & ~reel).sum())
    fn = int((~prediction & reel).sum())
    perte_avant = details.perte_avant_l.sum()
    volume_total = fuites.volume_perdu_l.sum()
    scores = {
        "precision": tp / (tp + fp) if tp + fp else 0,
        "rappel": tp / (tp + fn) if tp + fn else 0,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0,
        "fp": fp, "fn": fn,
        "fuites_detectees": int(details.detectee.sum()),
        "fausses_alertes": int(journal.statut.eq("Fausse alerte").sum()),
        "delai_moyen_min": details.delai_min.mean(),
        "perte_avant_l": perte_avant,
        "volume_total_l": volume_total,
        "economie_potentielle_l": max(0, volume_total - perte_avant),
    }
    scenarios = mesures[["scenario"]].assign(alerte=prediction).groupby("scenario").alerte.agg(
        mesures="size", taux_alerte="mean"
    )
    return Evaluation(scores, journal, details, scenarios)

