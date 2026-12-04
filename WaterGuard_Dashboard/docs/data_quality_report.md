# WaterGuard ML — Rapport d’audit de qualité

## Résumé

Le fichier `data_cum.csv` contient 40 428 lignes et 288 colonnes, sans ligne d’en-tête. Les 287 premières colonnes sont numériques (`float64`). La dernière est entière et porte les classes 0, 1, 2 et 3. La documentation du dépôt source donne les mêmes effectifs par classe que ceux calculés localement ; la séparation mesures / label est donc retenue.

La préparation n’a supprimé ni modifié aucune valeur. `data_cum_cleaned.csv` ne fait qu’ajouter des noms de colonnes explicites. Lors de la préparation, le CSV original n’a pas été modifié ; il est toutefois absent du dossier à présent. Le notebook a été configuré, avec accord de l’utilisateur, pour lire le fichier préparé existant.

## Contrôles effectués

| Contrôle | Résultat |
|---|---:|
| Dimensions du CSV original | 40 428 × 288 |
| Mesures / label | 287 / 1 |
| Valeurs manquantes | 0 |
| Valeurs infinies dans les mesures | 0 |
| Valeurs négatives dans les mesures | 0 |
| Minimum des mesures | 0 |
| Maximum des mesures | 0,223 |
| Quantiles globaux des mesures (50 %, 75 %, 90 %, 95 %, 99 %, 99,9 %) | 0 ; 0 ; 0,004 ; 0,010 ; 0,025 ; 0,067 |
| Lignes dupliquées complètes (après la première occurrence) | 2 820 |
| Profils de mesures dupliqués (après la première occurrence) | 2 863 |
| Groupes de profils de mesures répétés | 89 |
| Groupes de profils répétés avec plusieurs labels | 43 |

Les mesures sont très creuses : le premier et le troisième quartile globaux valent zéro. L’IQR global donnerait une borne supérieure égale à zéro et classerait toutes les mesures positives comme aberrantes ; ce test n’est donc pas pertinent ici. Le maximum de 0,223 est signalé, mais ne peut pas être déclaré erroné sans unité ni règle métier confirmée.

Les profils identiques portant des labels différents peuvent être significatifs pour l’évaluation ou signaler une ambiguïté d’étiquetage. Les doublons sont conservés et doivent être clarifiés avant tout entraînement supervisé ou toute déduplication.

## Répartition des classes

| Label | Effectif | Part |
|---:|---:|---:|
| 0 | 30 744 | 76,046 % |
| 1 | 3 565 | 8,818 % |
| 2 | 5 511 | 13,632 % |
| 3 | 608 | 1,504 % |

Ces nombres concordent exactement avec les effectifs du [README du dataset source](https://github.com/rzese/Intra-Domestic-Water-Leaks-Dataset#intra-domestic-water-leaks-dataset). Le README décrit 0 comme classe négative, puis les petites, moyennes et grandes fuites pour 1, 2 et 3. Les définitions de seuils se chevauchent à 1 et 10 L/h ; aucune règle de seuil plus précise n’a été inventée.

## Décisions de préparation

1. Lecture sans en-tête avec `header=None`.
2. Séparation de la dernière colonne confirmée dans `y` (`label`) et des 287 mesures dans `X`.
3. Attribution de noms génériques `mesure_001` à `mesure_287` ; aucun horodatage ni unité n’est supposé.
4. Création de `data_cum_cleaned.csv` avec les mêmes lignes et valeurs que l’original, plus un en-tête.
5. Aucune imputation, normalisation, suppression de valeur extrême ou suppression de doublon.
6. Mise à jour du notebook pour lire le fichier préparé, utiliser seulement `X` pour les statistiques et courbes de consommation, et afficher séparément la distribution de `y`.

La comparaison numérique après relecture de `data_cum_cleaned.csv` a réussi. Lors de la préparation, le SHA-256 de `data_cum.csv` avant et après cette opération était identique : `68888038c2f940a6eac07283d95845d917d61ca809dbc65ce9c936ea35ed46ca`. Le fichier source étant maintenant absent, ce hash est une trace de l’audit et non une vérification d’un fichier actuellement présent.

## Compatibilité avec les objectifs IoT

Le PDF disponible, [WaterGuard_ML_Phase_1.pdf](./WaterGuard_ML_Phase_1.pdf), propose une simulation de 30 jours, un pas de cinq minutes (8 640 points), des débits en L/min, des usages normaux et des fuites continues. Le fichier `Projet.pdf` mentionné dans les consignes locales n’est pas présent dans le dossier ; le PDF Phase 1 est donc la seule référence de conception consultée.

Le dataset peut appuyer une exploration ou une classification de profils journaliers selon son label, mais ne suffit pas à valider seul le fonctionnement d’un détecteur IoT événementiel :

| Exigence | Disponible dans le dataset ? | Limite |
|---|---|---|
| Profils négatifs et catégories de fuite | Partiellement | Labels par profil et catégories de fuite disponibles ; la notion de normalité et les seuils exacts restent limités à la description du README. |
| Fuite continue et intervalles anormaux | Non au niveau événementiel | Pas d’horodatage, de début/fin d’événement ni de vérité terrain à chaque mesure. |
| Fausses alertes | Non | Aucun résultat d’alerte ou scénario d’usage légitime prolongé associé. |
| Délai de détection | Non | Aucun début de fuite ni instant d’alerte. |
| Volume d’eau gaspillé | Non | Unité des mesures ambiguë et absence de débit de fuite et de durée par événement. |
| Série simulée de 30 jours | Non | Les exemples sont décrits comme des profils journaliers ; l’alignement exact des 287 colonnes sur une journée n’est pas documenté. |

Le simulateur devra produire et documenter séparément les horodatages, les débits en L/min, la consommation normale, la composante de fuite, la vérité terrain (`is_leak`), les événements et les scénarios. Ces données ne doivent pas être présentées comme des mesures réelles.

## Sources et limites

- [README et données du dépôt original](https://github.com/rzese/Intra-Domestic-Water-Leaks-Dataset)
- `WaterGuard_ML_Phase_1.pdf`, présent localement.
- `Projet.pdf`, absent du dossier ; ses exigences officielles n’ont donc pas pu être vérifiées.
- Le README emploie les expressions « cumulative volumes » et « flow rates » ; l’unité des colonnes n’est pas précisée. Il annonce 5 minutes par mesure tandis que le CSV ne contient que 287 mesures hors label, contre 288 attendues pour 24 heures. Aucune conversion physique ou affectation temporelle n’est appliquée.

