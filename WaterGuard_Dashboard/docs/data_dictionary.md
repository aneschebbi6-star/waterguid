# WaterGuard ML — Dictionnaire des données

## Provenance

Le jeu de données est attribué au dépôt [Intra-Domestic Water Leaks Dataset](https://github.com/rzese/Intra-Domestic-Water-Leaks-Dataset). Son README décrit des profils résidentiels journaliers, anonymisés, avec un pas annoncé de cinq minutes. Le dépôt indique la licence CC BY-SA 4.0. Le fichier source `data_cum.csv` n’est actuellement pas présent dans le dossier ; le notebook utilise la copie préparée `data_cum_cleaned.csv`.

La documentation appelle les données à la fois des « volumes cumulés » et des « débits ». Elle ne confirme pas l’unité des valeurs de chaque colonne du CSV. Le nombre de mesures observé (287) diffère aussi des 288 mesures attendues pour 24 heures à cinq minutes. Aucune correspondance à des heures précises n’est donc attribuée aux colonnes.

## Structure vérifiée

| Élément | Description |
|---|---|
| Lignes | 40 428 profils |
| Colonnes du CSV original | 288, sans en-tête |
| Mesures | 287 colonnes numériques flottantes |
| Cible | Dernière colonne entière, confirmée par les valeurs et effectifs documentés |
| Données manquantes | Aucune observée |
| Identifiants / horodatages | Absents du CSV |

Dans `data_cum_cleaned.csv`, les colonnes sont nommées `mesure_001` à `mesure_287`, puis `label`. Les noms de mesures ne représentent ni un horodatage ni une unité. Les valeurs sont conservées sans normalisation, imputation ou suppression de lignes.

## Variables

| Variable | Type | Description | Unité / limites |
|---|---|---|---|
| `mesure_001` … `mesure_287` | `float64` | Valeurs du profil dans l’ordre des colonnes du fichier source | Unité non confirmée. Le README mentionne un pas de cinq minutes, mais le nombre de mesures ne correspond pas à 24 heures complètes. |
| `label` | `int64` | Classe associée au profil ; à exclure des variables de mesure et de tout graphique de consommation | Classes décrites dans le README. Les seuils de classe sont repris sans interprétation supplémentaire. |

## Classes documentées

| Label | Signification d’après le README | Effectif local vérifié |
|---:|---|---:|
| 0 | Exemple négatif | 30 744 |
| 1 | Petite fuite (≤ 1 L/h) | 3 565 |
| 2 | Fuite moyenne (1 à 10 L/h) | 5 511 |
| 3 | Grande fuite (≥ 10 L/h) | 608 |

Les limites de 1 et 10 L/h se chevauchent dans les formulations du README. La règle précise d’affectation aux classes 1, 2 et 3 n’est pas détaillée davantage dans le fichier de données. Le label décrit une catégorie par profil ; il ne fournit pas un instant de début ou de fin de fuite.

## Fichier préparé

`data_cum_cleaned.csv` est une copie de travail avec un en-tête explicite. Les 40 428 lignes et toutes les valeurs numériques ont été conservées. Seuls les noms des colonnes ont été ajoutés. Le notebook lit ce fichier et ne le réécrit pas.

