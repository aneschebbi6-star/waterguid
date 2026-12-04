# WaterGuard ML — Cahier des charges et plan de réalisation pour Codex

## 1. Mission
Construire un prototype pédagogique IoT de détection de fuites d’eau, entièrement simulé en Python, exécutable dans Google Colab ou Jupyter. Comparer une méthode classique et une méthode Machine Learning, mesurer leurs performances et expliquer les résultats en français. Aucun matériel physique, abonnement payant ou réseau MQTT réel n’est requis.

### Sources locales et priorité
- `Projet.pdf` : cahier des charges officiel, section 11 (détection de fuite d’eau), sections 14 à 17 (travail commun, livrables, barème et règles).
- `WaterGuard_ML_plan_complet.md` : plan ML initial à compléter par la simulation IoT.
- `README.md` fourni : exemple méthodologique de surveillance industrielle uniquement ; ne pas reprendre son sujet ni écraser ce fichier.
- `data_cum.csv` : données déjà disponibles ; ne pas télécharger de nouveau ce fichier.
- Chapitres IoT 1 à 3 : références pédagogiques pour expliquer l’architecture.

## 2. Instructions d’exécution pour Codex
- Inspecter les fichiers existants avant toute modification ; préserver les données originales et le travail déjà réalisé.
- Créer un dossier `WaterGuard_ML/` et travailler progressivement selon les phases ci-dessous. Réutiliser un notebook existant s’il est pertinent, sans écraser l’original.
- Utiliser Python 3, NumPy, Pandas, Matplotlib, scikit-learn, Joblib ; Streamlit facultatif. Limiter les dépendances et les calculs coûteux.
- Écrire du code clair, commenté en français, avec fonctions courtes, paramètres configurables et graines fixes. Expliquer les notions avant le code dans le notebook.
- Exécuter les cellules et tests ; ne jamais inventer de scores, graphiques ou résultats. Signaler les étapes bloquées et les hypothèses non vérifiées.
- Après chaque phase, consigner dans `PROGRESS.md` les fichiers produits, commandes exécutées, résultats vérifiés et problèmes restants.

## 3. État initial vérifié
Lecture locale de `data_cum.csv` avec `pd.read_csv(..., header=None)` : 40 428 lignes, 288 colonnes, aucune valeur manquante détectée, minimum 0 et maximum 3. La dernière colonne contient 0, 1, 2 et 3 (respectivement 30 744, 3 565, 5 511 et 608 occurrences). Cela ne prouve pas qu’elle est une cible. Les unités, la fréquence, le sens de `cum`, la présence d’un en-tête et la signification des colonnes doivent être confirmés par la documentation. 288 mesures par jour à 5 minutes est une hypothèse, pas un fait établi.

Source envisagée dans le plan initial : https://github.com/rzese/Intra-Domestic-Water-Leaks-Dataset . Vérifier la provenance, la licence, le format et les fichiers d’étiquettes éventuels. Ne jamais fabriquer des étiquettes pour les données fournies. Ne pas convertir des codes ou valeurs cumulées en L/min sans justification.

## 4. Architecture fonctionnelle
```mermaid
flowchart TD
 A[Consommation domestique simulée] --> B[Capteur virtuel de débit]
 B --> C[Acquisition locale et CSV]
 C --> D[Prétraitement et fenêtres temporelles]
 D --> E[Détection classique]
 D --> F[Modèle ML]
 E --> G[Décision et alertes]
 F --> G
 G --> H[Historique, KPI et visualisation]
```
Couche perception : débitmètre virtuel. Couche communication : transfert local simulé, MQTT seulement conceptuel. Couche traitement : Python, règles et ML. Couche application : alertes et graphiques. Utilisateurs : occupants, propriétaires, responsables de maintenance. Une fermeture de vanne peut être simulée en extension, sans commande physique.

## 5. Phases de réalisation

### Phase 1 — Modélisation
- [ ] Décrire le problème, les utilisateurs, objectifs et limites.
- [ ] Documenter les entrées, sorties, capteurs, actions et architecture.
- [ ] Définir les situations normale, limite (usage légitime prolongé) et anormale (fuite continue).
- [ ] Documenter toutes les hypothèses et unités.
**Validation :** schéma et description compréhensibles sans lire le code.

### Phase 2 — Acquisition et audit des données
- [ ] Charger le CSV local, avec chemin configurable ; prévoir une cellule Colab pour téléverser le fichier si nécessaire.
- [ ] Vérifier dimensions, types, en-tête, doublons, valeurs manquantes, distributions, premières et dernières colonnes.
- [ ] Confirmer la structure et la cible à partir de la documentation ou d’un fichier de labels associé ; vérifier l’alignement exact des lignes.
- [ ] Documenter le dictionnaire des variables et la provenance.
**Décision obligatoire :** si les labels sont confirmés, autoriser une classification supervisée sur ce dataset ; sinon, l’utiliser seulement pour une exploration compatible avec sa sémantique confirmée ou une étude non supervisée explicitement séparée. Si la sémantique reste inconnue, limiter son utilisation à un audit descriptif. Continuer le projet principal avec des données simulées étiquetées indépendamment. Ne jamais présenter celles-ci comme des mesures réelles.

### Phase 3 — Préparation et EDA
- [ ] Calculer statistiques, distributions et profils ; examiner les doublons sans suppression automatique.
- [ ] Visualiser plusieurs lignes avec axe « indice de mesure » tant que le temps et les unités ne sont pas confirmés.
- [ ] Étudier les classes uniquement si elles sont documentées.
- [ ] Documenter le nettoyage et les transformations ; conserver les fichiers bruts.
**Validation :** graphiques interprétés, aucune hypothèse cachée sur la cible.

### Phase 4 — Simulation IoT (obligatoire)
Créer un simulateur reproductible et indépendant des labels du CSV fourni. Paramètres initiaux proposés, modifiables : pas de 5 minutes, 30 jours par série, plusieurs séries indépendantes, débit en L/min. Ces paramètres concernent la simulation uniquement.
- [ ] Générer des usages domestiques intermittents (douche, robinet, etc.) et des périodes sans consommation.
- [ ] Générer des usages légitimes prolongés, des petites et grandes fuites continues, avec heures de début et durées variées.
- [ ] Ajouter bruit de mesure et, dans les tests de robustesse, valeurs manquantes ; distinguer mesure et débit physique simulé.
- [ ] Conserver une vérité terrain indépendante de l’algorithme : `series_id`, `timestamp`, `flow_l_min`, `normal_flow_l_min`, `leak_flow_l_min`, `is_leak`, `event_id`, `scenario`. Les colonnes de vérité terrain ne sont jamais des entrées du détecteur.
- [ ] Exporter `water_consumption.csv` et `leak_events.csv` (début, fin, intensité, volume).
- [ ] Vérifier non-négativité, pas temporel, cohérence des événements, reproductibilité et présence des trois situations.
**Validation :** courbes annotées et événements connus, unités explicites.

### Phase 5 — Détection classique
- [ ] Implémenter une règle de débit supérieur à un seuil pendant une durée minimale et/ou une moyenne glissante causale.
- [ ] Paramètres proposés à calibrer sur validation : seuil 0,2 L/min et persistance 30 minutes ; ne pas les présenter comme normes réelles.
- [ ] Utiliser uniquement les mesures présentes et passées ; ne pas centrer les fenêtres ni interpoler avec des valeurs futures en mode streaming.
- [ ] Regrouper les alertes consécutives en intervalles ; journaliser début, fin et méthode.
- [ ] Ajuster les seuils sur entraînement/validation, jamais sur test.
**Validation :** tests unitaires sur débit nul, usage bref, fuite continue et usage prolongé légitime.

### Phase 6 — Machine Learning
Objectif principal : comparer les deux détecteurs sur les mêmes séries simulées, à la même résolution temporelle et avec la même vérité terrain. L’étude du CSV fourni est complémentaire si sa structure permet une tâche valide.
- [ ] Construire des caractéristiques causales : débit courant, moyenne, minimum, maximum, écart-type, proportion de mesures non nulles et durée de débit continu sur fenêtres passées.
- [ ] Définir la cible binaire à l’instant courant ; exclure `is_leak`, `event_id`, débit de fuite réel et autres informations privilégiées des entrées.
- [ ] Séparer les séries indépendantes en entraînement, validation et test (proposition 60/20/20) avant de créer les fenêtres ; éviter les fenêtres chevauchantes entre ensembles. Si données réelles liées à un foyer, séparer par foyer si identifiant disponible ; sinon documenter la limite.
- [ ] Entraîner DummyClassifier, régression logistique, DecisionTreeClassifier et RandomForestClassifier. Prétraitement ajusté uniquement sur entraînement via Pipeline ; imputation et standardisation si nécessaires.
- [ ] Examiner le déséquilibre, tester `class_weight` si utile, sélectionner sur validation ou validation croisée par groupes. Réglage limité et reproductible.
- [ ] Choisir le modèle et son seuil d’alerte selon rappel des fuites, F1 et fausses alertes ; figer les choix avant le test final.
- [ ] Si labels du CSV d’origine confirmés, réaliser une expérience distincte adaptée à son format (binaire ou multiclasse). Ne pas comparer directement ses scores à ceux du simulateur ni prétendre qu’un modèle journalier détecte en temps réel.
**Validation :** pipeline entraîné, résultats de validation et protocole documentés.

### Phase 7 — Évaluation, comparaison et robustesse
- [ ] Appliquer les deux stratégies figées aux mêmes séries de test, sans modifier les paramètres ensuite.
- [ ] Calculer accuracy, precision, recall, F1 et matrice de confusion au niveau des mesures ; gérer les divisions par zéro.
- [ ] Calculer les KPI événementiels obligatoires : nombre de fuites détectées, fausses alertes, délai de détection et volume gaspillé estimé ; ajouter fuites manquées.
- [ ] Définir une correspondance événement/alerte par chevauchement, avec appariement un-à-un déterministe ; compter les alertes non appariées comme fausses alertes et les fuites non appariées comme manquées. Documenter les cas ambigus et conserver les métriques par mesure séparées.
- [ ] Délai = temps entre début de fuite et première alerte appariée pendant la fuite ; rapporter séparément les fuites manquées (pas de délai nul artificiel).
- [ ] Volume total de fuite = somme du débit de fuite réel simulé × durée du pas (litres). Volume avant détection = somme jusqu’à la détection, ou jusqu’à la fin si non détectée. Une économie potentielle suppose une intervention immédiate idéale ; sans intervention, les alertes seules ne réduisent pas le volume physique.
- [ ] Répéter les simulations de test sur plusieurs graines indépendantes (proposition 20 si raisonnable), sans réajuster les modèles ; rapporter moyenne, dispersion et résultats individuels.
- [ ] Tester petites fuites, usages légitimes prolongés, bruit, données manquantes et variations des profils.
- [ ] Produire au moins deux graphiques lisibles : séries temporelles annotées et comparaison des KPI ; ajouter matrices de confusion et graphiques de robustesse.
- [ ] Exporter `results.csv`, `alerts.csv`, `robustness.csv` et figures PNG. Interpréter les erreurs et proposer au moins deux améliorations.
**Validation :** résultats réellement exécutés, comparaison équitable ; accepter que le ML ne soit pas nécessairement supérieur.

### Phase 8 — Intégration
- [ ] Sauvegarder le pipeline final avec Joblib et les métadonnées (ordre des variables, unités, fenêtre, seuil, version).
- [ ] Tester le rechargement et l’égalité des prédictions ; ne charger que des modèles de confiance.
- [ ] Créer une fonction de prédiction validant les entrées, puis une boucle de lecture chronologique simulée avec historique d’alertes.
- [ ] Gérer le démarrage des fenêtres et les mesures manquantes sans inventer de données futures.
**Validation :** démonstration complète sur une série indépendante.

### Phase 9 — Dashboard facultatif
Priorité au notebook fonctionnel. Si le temps le permet, créer `app.py` avec Streamlit : sélection de scénario, courbe de débit, alertes, KPI, comparaison des méthodes. Afficher clairement « Simulation ». Pas de prétention de surveillance réelle. Ne pas bloquer les livrables obligatoires sur cette phase.

### Phase 10 — Documentation et soutenance
- [ ] Notebook `WaterGuard_ML.ipynb` commenté, exécutable du début à la fin dans Colab/Jupyter.
- [ ] Rapport PDF de 6 à 10 pages : contexte, architecture, simulation, algorithmes, résultats, graphiques, limites et améliorations.
- [ ] CSV générés et journal des alertes, résultats et figures.
- [ ] Présentation orale synthétique : problème, solution, démonstration, résultats, limites. Support PPTX proposé.
- [ ] README propre au nouveau projet, instructions d’installation et d’exécution, bibliothèques et versions, provenance des données.
- [ ] Vérifier que chaque membre peut expliquer le code et les résultats.

## 6. Structure cible
```text
WaterGuard_Dashboard/
  app.py
  README.md
  requirements.txt
  data/
    integrated_stream.csv
    integrated_notifications.csv
    comparison_kpi.csv
    leak_events.csv
    simulated_data.csv
    raw/
    simulation/
    processed/
  notebooks/
    02_Simulation_IoT.ipynb
    03_Detection_Classique.ipynb
    04_Machine_Learning.ipynb
    05_Comparaison_KPI.ipynb
    06_Integration_Systeme.ipynb
    data-vis.ipynb
  models/
  results/
    classical/
    ml/
    comparison/
    integration/
    figures/
  docs/
```
Les cinq CSV directement consommés par le dashboard restent à la racine de
`data/`. Les notebooks et rapports sont conservés dans leurs sous-dossiers ;
les exports produits par les notebooks ne remplacent pas automatiquement les
copies de données utilisées par l’application.

## 7. Barème officiel et contrôle final
| Critère | Points | Phases |
|---|---:|---|
| Compréhension du problème | 2 | 1 |
| Modélisation et architecture | 3 | 1 |
| Simulation et code Python | 5 | 2–6, 8 |
| Indicateurs et analyse | 4 | 7 |
| Graphiques et interprétation | 2 | 3, 7 |
| Rapport et documentation | 2 | 10 |
| Présentation et maîtrise | 2 | 10 |
| Total | 20 | |

Critères d’acceptation : trois situations simulées, deux stratégies comparées, quatre KPI spécifiques aux fuites, au moins deux graphiques avec titres/axes/unités, deux améliorations, résultats reproductibles, absence de fuite d’information, rapport 6–10 pages et code commenté. Le ML et Streamlit sont des extensions, pas des exigences officielles.

## 8. Première action demandée à Codex
Commencer par inspecter les fichiers locaux, créer `PROGRESS.md`, réaliser les phases 1 et 2 et établir un audit vérifiable du CSV. Puis poursuivre les phases dans l’ordre. Si les labels ou unités du fichier ne sont pas confirmés, ne pas bloquer la simulation indépendante et signaler clairement ce qui manque. Ne produire le rapport final et la présentation qu’après obtention de résultats exécutés et vérifiés.
