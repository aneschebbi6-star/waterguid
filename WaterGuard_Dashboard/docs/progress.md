# WaterGuard ML — Avancement

## État actuel

- **Audit du CSV : terminé.**
- **Séparation des mesures et du label : terminée**, d’après la concordance exacte des classes avec la documentation source.
- **Nettoyage : limité à l’ajout de noms de colonnes.** Aucune donnée, valeur extrême ou ligne dupliquée n’a été supprimée.
- **EDA : mise à jour initiale terminée** pour exclure le label des statistiques et visualisations, et représenter séparément les classes.
- **Entraînement ML et simulation IoT : non commencés**, conformément au périmètre demandé.

## Livrables de cette étape

- `data_cum.csv` : absent du dossier actuellement ; il n’a pas été modifié durant la préparation initiale.
- `data_cum_cleaned.csv` : copie avec `mesure_001` à `mesure_287` et `label`.
- `WaterGuard_ML.ipynb` : audit, séparation `X` / `y`, statistiques de mesures, distribution des classes et graphiques sans label comme mesure.
- `data_dictionary.md` : variables, classes et limites de sémantique.
- `data_quality_report.md` : résultats vérifiés et compatibilité IoT.

## Résultats vérifiés

- Dimensions : 40 428 × 288 (287 mesures + label).
- Classes : 0 = 30 744 ; 1 = 3 565 ; 2 = 5 511 ; 3 = 608.
- Valeurs manquantes, infinies et négatives : aucune détectée.
- Doublons complets : 2 820 ; groupes de profils répétés avec labels différents : 43.
- Relecture de `data_cum_cleaned.csv` : valeurs et lignes identiques à la source.
- SHA-256 de `data_cum.csv` inchangé après la préparation.
- Après accord, le notebook lit maintenant `data_cum_cleaned.csv` directement et ne tente pas de recréer le fichier source absent.
- Vérification graphique : comparaison testée avec cinq profils, deux profils et un DataFrame vide.

## Points à clarifier

1. `Projet.pdf` n’est pas présent ; `WaterGuard_ML_Phase_1.pdf` a servi de référence disponible.
2. Le README indique un pas de cinq minutes, mais 287 mesures ne correspondent pas aux 288 points attendus pour une journée de 24 heures.
3. L’unité des valeurs par mesure n’est pas confirmée ; la source parle à la fois de volumes cumulés et de débits.
4. La définition des classes se chevauche aux seuils de 1 et 10 L/h.
5. Quarante-trois groupes de profils identiques ont plusieurs labels ; ne pas dédupliquer avant d’avoir clarifié leur origine.

## Prochaine étape

Obtenir `Projet.pdf` et, si possible, la description précise du format source (horodatage, unité, correspondance des colonnes et règle de labellisation). Ensuite, poursuivre l’EDA sans présenter les profils statiques comme des événements IoT. La simulation indépendante devra produire ses propres horodatages, débits, événements et vérité terrain avant toute comparaison de règles et de modèles.

