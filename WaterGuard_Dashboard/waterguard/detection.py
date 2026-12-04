"""Règles causales du notebook 03 et caractéristiques du notebook 04."""

from dataclasses import dataclass
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.exceptions import InconsistentVersionWarning

from waterguard.data import PAS_MIN


@dataclass(frozen=True)
class Reglage:
    seuil: float = 0.10
    echantillons: int = 12

    @property
    def minutes(self):
        return self.echantillons * PAS_MIN


REGLE_REFERENCE = Reglage()


def longueur_sequence(condition):
    return condition.astype(int).groupby((~condition).cumsum()).cumsum()


def detecter_classique(debit, reglage=REGLE_REFERENCE):
    """Chaque ligne représente la décision prise à la fin de son intervalle."""
    fenetre = reglage.echantillons
    duree_fixe = longueur_sequence(debit.ge(reglage.seuil))
    moyenne = debit.rolling(fenetre, min_periods=fenetre).mean()
    historique = debit.shift(fenetre).rolling(288, min_periods=12).quantile(.20)
    seuil_adaptatif = (historique.fillna(0) + .05).clip(lower=reglage.seuil)
    duree_positive = longueur_sequence(debit.gt(0))
    return pd.DataFrame({
        "alerte_A": duree_fixe.ge(fenetre),
        "alerte_B": moyenne.ge(seuil_adaptatif) & duree_positive.ge(fenetre),
        "moyenne_glissante": moyenne,
        "seuil_adaptatif": seuil_adaptatif,
        "suspect_A": debit.ge(reglage.seuil),
        "suspect_B": moyenne.ge(seuil_adaptatif) & debit.gt(0),
    })


def caracteristiques(debit):
    """Construit les 14 entrées ML à partir du débit courant et passé uniquement."""
    variables = pd.DataFrame({"debit": debit})
    for taille in (3, 12, 24):
        fenetre = debit.rolling(taille, min_periods=1)
        variables[f"moy_{taille}"] = fenetre.mean()
        variables[f"min_{taille}"] = fenetre.min()
        variables[f"std_{taille}"] = fenetre.std(ddof=0)
        variables[f"positif_{taille}"] = debit.gt(.05).rolling(taille, min_periods=1).mean()
    variables["sequence"] = longueur_sequence(debit.gt(.05))
    return variables


@dataclass(frozen=True)
class Inference:
    methode: str
    alertes: pd.Series
    probabilites: pd.Series | None
    seuil: float
    cause_secours: str | None = None


def calculer_inference(debit, chemin_modele, choix_validation):
    """Infère localement avec l'artefact du projet ou applique la règle de secours."""
    try:
        # Joblib désérialise du code Python. Seul l'artefact local livré est accepté par l'interface.
        with warnings.catch_warnings():
            warnings.simplefilter("error", InconsistentVersionWarning)
            bundle = joblib.load(chemin_modele)
        variables = caracteristiques(debit)
        seuil = float(bundle["threshold"])
        modele = bundle["model"]
        if (
            list(variables.columns) != list(bundle["features"])
            or list(modele.classes_) != [0, 1]
            or bundle["name"] != choix_validation.modele
            or not np.isclose(seuil, choix_validation.seuil)
        ):
            raise ValueError("Le modèle ne correspond pas au protocole de validation fourni.")
        probabilites = pd.Series(modele.predict_proba(variables)[:, 1], index=debit.index)
        if not probabilites.between(0, 1).all():
            raise ValueError("Les probabilités calculées sont invalides.")
    except FileNotFoundError:
        cause = "Le modèle local est absent."
    except InconsistentVersionWarning:
        cause = "La version de scikit-learn diffère de celle utilisée pour entraîner le modèle."
    except Exception:
        cause = "Le modèle local est illisible ou incompatible avec le protocole fourni."
    else:
        return Inference(bundle["name"], probabilites.ge(seuil), probabilites, seuil)

    secours = longueur_sequence(debit.ge(REGLE_REFERENCE.seuil)).ge(REGLE_REFERENCE.echantillons)
    return Inference("alerte_A", secours, None, REGLE_REFERENCE.seuil, cause)

