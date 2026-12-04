"""Contrôles de parité avec les résultats de référence et des cas limites."""

import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

from waterguard.data import CLASSIQUES, METHODES, MODELES, PAS, ROOT, charger_donnees
from waterguard.detection import Reglage, calculer_inference, caracteristiques, detecter_classique
from waterguard.metrics import evaluer


class WaterGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.donnees = charger_donnees()
        cls.mesures = cls.donnees.mesures
        cls.debit = cls.mesures.debit_l_min
        validation = cls.donnees.validation
        cls.choix = validation.loc[validation.f1_validation.idxmax()]

    def test_regles_et_reglages(self):
        regles = detecter_classique(self.debit)
        for methode in CLASSIQUES:
            np.testing.assert_array_equal(regles[methode], self.donnees.classiques[methode])
        exemple = pd.Series([0, .11, .11, .11, 0, .12, .12, 0])
        court = detecter_classique(exemple, Reglage(.10, 2))
        long = detecter_classique(exemple, Reglage(.10, 3))
        haut = detecter_classique(exemple, Reglage(.15, 2))
        self.assertEqual(court.alerte_A.tolist(), [False, False, True, True, False, False, True, False])
        self.assertEqual(long.alerte_A.tolist(), [False, False, False, True, False, False, False, False])
        self.assertFalse(haut.alerte_A.any())
        bilan_court = evaluer(self.mesures, self.donnees.fuites, detecter_classique(self.debit, Reglage(.1, 2)).alerte_A)
        bilan_ref = evaluer(self.mesures, self.donnees.fuites, regles.alerte_A)
        self.assertNotEqual(bilan_court.bilan["fausses_alertes"], bilan_ref.bilan["fausses_alertes"])

    def test_kpi_et_scenarios_reproduisent_notebook_05(self):
        mesures = self.mesures
        fuites = self.donnees.fuites
        kpis = pd.read_csv(ROOT / "results/comparison/comparison_kpi.csv").set_index("methode")
        events = pd.read_csv(ROOT / "results/comparison/comparison_events.csv")
        scenarios = pd.read_csv(ROOT / "results/comparison/comparison_scenarios.csv")
        for nom in METHODES:
            with self.subTest(methode=nom):
                pred = self.donnees.ml if nom in MODELES else self.donnees.classiques
                evaluation = evaluer(mesures, fuites, pred[nom])
                np.testing.assert_allclose([evaluation.bilan[cle] for cle in kpis.columns], kpis.loc[nom])
                self.assertEqual(evaluation.bilan["volume_total_l"], 846)
                df = evaluation.evenements.reset_index(drop=True)
                attendu = events.loc[events.methode.eq(nom), ["event_id", "detectee", "delai_min", "perte_avant_l"]]
                assert_frame_equal(df[attendu.columns], attendu.reset_index(drop=True), check_dtype=False)
                attendu = scenarios.loc[scenarios.methode.eq(nom)].set_index("scenario").drop(columns="methode")
                assert_frame_equal(evaluation.scenarios.sort_index(), attendu.sort_index())
                delais = (df.detection - df.debut).dt.total_seconds().div(60)
                np.testing.assert_allclose(df.delai_min, delais)
                self.assertTrue(df.loc[df.detectee, "detection"].le(df.loc[df.detectee, "fin_exclusive"]).all())

    def test_aucune_alerte_et_fuite_manquee(self):
        bilan = evaluer(self.mesures, self.donnees.fuites, pd.Series(False, index=self.mesures.index))
        self.assertTrue(bilan.alertes.empty)
        self.assertEqual(bilan.bilan["fuites_detectees"], 0)
        self.assertTrue(np.isnan(bilan.bilan["delai_moyen_min"]))
        self.assertEqual(bilan.bilan["perte_avant_l"], bilan.bilan["volume_total_l"])
        self.assertEqual(bilan.bilan["economie_potentielle_l"], 0)

    def test_causalite_jusqu_au_dernier_releve_disponible(self):
        avant = self.debit.iloc[:800]
        apres = self.debit.copy()
        apres.iloc[800:] = 1000
        assert_frame_equal(caracteristiques(avant), caracteristiques(apres).iloc[:800])
        assert_frame_equal(detecter_classique(avant), detecter_classique(apres).iloc[:800])
        self.assertEqual(len(caracteristiques(avant).columns), 14)

    def test_inference_locale_et_secours(self):
        reference = pd.read_csv(ROOT / "data/integrated_stream.csv", parse_dates=["timestamp", "disponible_a"])
        modele = calculer_inference(self.debit, ROOT / "models/waterguard_ml.joblib", self.choix)
        self.assertIsNone(modele.cause_secours)
        self.assertEqual(modele.methode, "GradientBoosting")
        np.testing.assert_array_equal(modele.alertes, reference.alerte)
        np.testing.assert_allclose(modele.probabilites, reference.probabilite)
        self.assertTrue((reference.disponible_a - reference.timestamp).eq(PAS).all())

        secours = calculer_inference(self.debit, ROOT / "tests/modèle_absent.joblib", self.choix)
        self.assertIsNotNone(secours.cause_secours)
        self.assertEqual(secours.methode, "alerte_A")
        self.assertIsNone(secours.probabilites)
        np.testing.assert_array_equal(secours.alertes, self.donnees.classiques.alerte_A)


if __name__ == "__main__":
    unittest.main()

