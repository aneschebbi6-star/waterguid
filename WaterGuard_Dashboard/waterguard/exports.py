"""Exports CSV reproductibles depuis n'importe quelle instance ASGI."""

from functools import lru_cache

import pandas as pd
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.routing import Route

from waterguard.data import CLASSIQUES, METHODES, PAS_MIN, charger_donnees
from waterguard.detection import Reglage, detecter_classique
from waterguard.metrics import evaluer


@lru_cache(maxsize=1)
def _references():
    return charger_donnees()


def _mesures(params, donnees):
    debut, fin = params.get("debut"), params.get("fin")
    if debut is None and fin is None:
        return donnees.mesures, "simulated_data.csv"
    debut, fin = pd.Timestamp(debut), pd.Timestamp(fin)
    if pd.isna(debut) or pd.isna(fin) or debut.tz is not None or fin.tz is not None or debut >= fin:
        raise ValueError
    temps = donnees.mesures.timestamp
    table = donnees.mesures.loc[temps.ge(debut) & temps.lt(fin)]
    return table, "mesures_selection.csv"


def _evaluation(params, donnees):
    methode = params.get("methode")
    if methode not in METHODES:
        raise ValueError
    if "seuil" in params or "minutes" in params:
        seuil = float(params.get("seuil", "nan"))
        minutes = int(params.get("minutes", "0"))
        if methode not in CLASSIQUES or not 0.05 <= seuil <= 4 or not 5 <= minutes <= 180 or minutes % PAS_MIN:
            raise ValueError
        pred = detecter_classique(donnees.mesures.debit_l_min, Reglage(seuil, minutes // PAS_MIN))[methode]
    else:
        source = donnees.classiques if methode in CLASSIQUES else donnees.ml
        pred = source[methode]
    return evaluer(donnees.mesures, donnees.fuites, pred)


def exporter(request):
    nom = request.path_params["nom"]
    if nom not in {"mesures", "fuites", "bilan", "journal"}:
        raise HTTPException(404)
    donnees = _references()
    params = request.query_params
    try:
        if nom == "mesures":
            table, fichier = _mesures(params, donnees)
        elif nom == "fuites":
            table, fichier = donnees.fuites, "leak_events.csv"
        else:
            evaluation = _evaluation(params, donnees)
            if nom == "bilan":
                table = evaluation.evenements
                table = table.assign(statut=table.detectee.map({True: "Détectée", False: "Manquée"}))
                fichier = "bilan_fuites.csv"
            else:
                filtre = params.get("filtre", "Tous")
                if filtre not in {"Tous", "Recouvre une fuite", "Fausse alerte"}:
                    raise ValueError
                table = evaluation.alertes.assign(methode=METHODES[params["methode"]])
                if filtre != "Tous":
                    table = table.loc[table.statut.eq(filtre)]
                fichier = "journal_alertes.csv"
    except (ValueError, TypeError, OverflowError) as exc:
        raise HTTPException(400, "Paramètres d’export invalides.") from exc

    return Response(
        table.to_csv(index=False).encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{fichier}"'},
    )


routes = [Route("/exports/{nom}.csv", exporter)]
