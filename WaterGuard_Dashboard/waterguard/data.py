"""Chargement et contrôles des séries utilisées pour la soutenance."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PAS_MIN = 5
PAS = pd.Timedelta(minutes=PAS_MIN)
CLASSIQUES = {"alerte_A": "Seuil fixe", "alerte_B": "Moyenne glissante"}
MODELES = {
    "LogisticRegression": "Régression logistique",
    "RandomForest": "Forêt aléatoire",
    "GradientBoosting": "Boosting de gradient",
}
METHODES = {**CLASSIQUES, **MODELES}
SCENARIOS = {"normal": "Normale", "limite": "Limite", "anormal": "Fuite simulée"}


@dataclass(frozen=True)
class Donnees:
    mesures: pd.DataFrame
    fuites: pd.DataFrame
    classiques: pd.DataFrame
    ml: pd.DataFrame
    validation: pd.DataFrame


def lire_csv(chemin, colonnes, dates=()):
    try:
        table = pd.read_csv(ROOT / chemin, parse_dates=list(dates))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Impossible de lire {chemin} ({exc}).") from exc
    manquantes = set(colonnes).difference(table.columns)
    if table.empty or manquantes or any(
        not pd.api.types.is_datetime64_any_dtype(table[colonne]) or table[colonne].isna().any()
        for colonne in dates
    ):
        raise ValueError(f"Format de données incomplet ou dates invalides dans {chemin}.")
    return table


def charger_donnees():
    mesures = lire_csv(
        "data/simulation/simulated_data.csv",
        ("timestamp", "scenario", "debit_normal_l_min", "debit_fuite_l_min", "fuite_reelle",
         "event_id", "debit_l_min", "volume_perdu_l"),
        ("timestamp",),
    )
    fuites = lire_csv(
        "data/simulation/leak_events.csv",
        ("event_id", "debut", "fin_exclusive", "duree_min", "debit_fuite_l_min", "volume_perdu_l"),
        ("debut", "fin_exclusive"),
    )
    classiques = lire_csv(
        "results/classical/classical_predictions.csv",
        ("timestamp", "debit_l_min", *CLASSIQUES),
        ("timestamp",),
    )
    ml = lire_csv(
        "results/ml/ml_predictions.csv", ("timestamp", "debit_l_min", *MODELES), ("timestamp",)
    )
    validation = lire_csv("results/ml/ml_validation.csv", ("modele", "seuil", "f1_validation"))

    if not mesures.timestamp.diff().dropna().eq(PAS).all():
        raise ValueError("Les mesures simulées doivent être ordonnées et espacées de cinq minutes.")
    if set(mesures.scenario) != set(SCENARIOS):
        raise ValueError("Les trois situations prévues doivent être présentes dans la simulation.")
    numeriques = mesures[["debit_l_min", "debit_normal_l_min", "debit_fuite_l_min", "volume_perdu_l"]]
    if not np.isfinite(numeriques).all().all() or numeriques.lt(0).any().any():
        raise ValueError("Les débits et volumes simulés doivent être finis et positifs ou nuls.")
    if (
        not np.allclose(mesures.debit_l_min, mesures.debit_normal_l_min + mesures.debit_fuite_l_min)
        or not np.allclose(mesures.volume_perdu_l, mesures.debit_fuite_l_min * PAS_MIN)
        or not mesures.fuite_reelle.eq(mesures.debit_fuite_l_min.gt(0)).all()
        or not mesures.scenario.eq("anormal").eq(mesures.fuite_reelle.eq(1)).all()
        or set(mesures.loc[mesures.fuite_reelle.eq(1), "event_id"]) != set(fuites.event_id)
        or not fuites.event_id.is_unique
    ):
        raise ValueError("Les mesures, les volumes et les événements de fuite ne concordent pas.")

    for evenement in fuites.itertuples(index=False):
        segment = mesures.loc[
            mesures.timestamp.ge(evenement.debut) & mesures.timestamp.lt(evenement.fin_exclusive)
        ]
        if (
            segment.empty or segment.timestamp.iloc[0] != evenement.debut
            or segment.timestamp.iloc[-1] + PAS != evenement.fin_exclusive
            or not segment.event_id.eq(evenement.event_id).all()
            or int(mesures.event_id.eq(evenement.event_id).sum()) != len(segment)
            or len(segment) * PAS_MIN != evenement.duree_min
            or not np.allclose(segment.debit_fuite_l_min, evenement.debit_fuite_l_min)
            or not np.isclose(segment.volume_perdu_l.sum(), evenement.volume_perdu_l)
        ):
            raise ValueError(f"Les bornes ou le volume de la fuite {evenement.event_id} sont incohérents.")

    for predictions, colonnes in ((classiques, CLASSIQUES), (ml, MODELES)):
        if (
            not predictions.timestamp.equals(mesures.timestamp)
            or not np.allclose(predictions.debit_l_min, mesures.debit_l_min)
            or not predictions[list(colonnes)].isin([0, 1]).all().all()
        ):
            raise ValueError("Les prédictions de référence ne correspondent pas aux mesures de test.")
    if (
        set(validation.modele) != set(MODELES) or not validation.modele.is_unique
        or not validation.seuil.between(0, 1).all()
        or not validation.f1_validation.between(0, 1).all()
    ):
        raise ValueError("Les paramètres et scores de validation sont incomplets ou invalides.")
    return Donnees(mesures, fuites, classiques, ml, validation)


def periodes_limites(mesures):
    temps = mesures.timestamp
    limite = mesures.scenario.eq("limite")
    debuts = temps[limite & ~limite.shift(fill_value=False)]
    fins = temps[limite & ~limite.shift(-1, fill_value=False)] + PAS
    return list(zip(debuts, fins))


def jours_normaux(mesures):
    normaux = mesures.scenario.eq("normal").groupby(mesures.timestamp.dt.normalize()).all()
    return normaux.index[normaux].tolist()

