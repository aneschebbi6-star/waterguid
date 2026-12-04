# WaterGuard ML

**Smart Detection. Less Waste.**

Prototype universitaire de détection de fuites d’eau avec un compteur virtuel. Le tableau de bord suit les quatre étapes du sujet de mini-projet IoT. Les débits, les fuites et les alertes sont simulés. L'application fonctionne en local avec Python et Streamlit.

## Lancer sous Windows

Dans PowerShell, depuis le dossier `WaterGuard_Dashboard` :

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Ouvrir `http://localhost:8501`. Sous macOS ou Linux, utiliser `.venv/bin/python`. Les dépendances sont listées dans `requirements.txt`. L'environnement de vérification utilise Python 3.14.8, Streamlit 1.68.0, NumPy 2.5.5, Pandas 2.3.3, Matplotlib 3.11.2 et scikit-learn 1.9.1. NumPy et Pandas traitent les relevés, Matplotlib produit les graphiques, scikit-learn entraîne et exécute le modèle, Joblib le recharge et ipykernel permet l’exécution dans Jupyter.

## Déployer sur Vercel

- Si le dépôt Git est importé dans Vercel, définir **Root Directory** sur `WaterGuard_Dashboard`. Pour ce projet, exécuter la CLI depuis la racine Git, un dossier au-dessus de `WaterGuard_Dashboard`. Le fichier `.vercelignore` de la racine Git filtre les fichiers transmis.
- Le préréglage **Python** charge `app.py` comme application ASGI. Le code des pages se trouve dans `streamlit_app.py`. Pour les déploiements automatiques depuis GitHub, affecter VERCEL_SUPPORT_LARGE_FUNCTIONS=1 au build du projet. La CLI passe cette option à chaque déploiement ci-dessous.
- `vercel.json` active Fluid Compute pour les sessions WebSocket. Chaque connexion a une durée maximale de 300 secondes dans cette configuration. Une reconnexion peut réinitialiser l'état de la démonstration.
- La version de Python est fixée à 3.14 et celle de scikit-learn correspond à l’artefact entraîné. Le déploiement embarque les données synthétiques nécessaires au tableau de bord. Les données brutes, notebooks, documents et fichiers de configuration privés sont exclus de l’envoi CLI.

```powershell
npx vercel@latest login
npx vercel@latest deploy --project waterguid --scope anes-3139 --build-env VERCEL_SUPPORT_LARGE_FUNCTIONS=1
# Après vérification de l'URL de prévisualisation
npx vercel@latest deploy --project waterguid --scope anes-3139 --build-env VERCEL_SUPPORT_LARGE_FUNCTIONS=1 --prod
```

## Déployer sur Cloudflare Containers

Cloudflare Containers nécessite un compte **Workers Paid**. Utiliser **Workers**, avec le Worker `waterguard-ml` défini dans `wrangler.jsonc`. Le Worker transmet les requêtes HTTP et WebSocket au serveur Streamlit dans le conteneur, sur le port 8501.

| Champ dans Workers Builds | Valeur |
| --- | --- |
| Root directory | `WaterGuard_Dashboard` |
| Build command | Vide |
| Deploy command | `npx wrangler deploy` |
| Builds de prévisualisation | Désactivés tant qu'un Worker de staging n'est pas configuré |

Le Dockerfile installe les dépendances Python et démarre l'application ASGI. Seuls le code, le modèle et les résultats synthétiques nécessaires sont copiés dans l'image. Pour tester la configuration et le bundle Worker sans publier, lancer `npm ci` puis `npm run check:cloudflare` dans le dossier `WaterGuard_Dashboard`. Pour publier depuis le poste, démarrer Docker puis lancer `npx wrangler deploy` dans ce même dossier.

## Parcours de soutenance

1. **Accueil et modélisation** — Introduire le problème, les usagers et les quatre couches IoT.
2. **Génération des données** — Choisir une journée normale, un usage prolongé et une fuite. Lire les unités, télécharger les relevés et expliquer la différence entre le CSV d’origine et la simulation.
3. **Traitement et décision** — Modifier le seuil et la durée, comparer les résultats de la règle sur la même série, puis ouvrir le journal des épisodes.
4. **Analyse des résultats** — Sélectionner une méthode et une fuite. Relier le délai au moment de disponibilité de la mesure, puis examiner le compromis entre délais, volumes et fausses alertes.
5. **Démonstration** — Rejouer l’une des trois situations. Démarrer, mettre en pause, réinitialiser ou avancer d’un relevé. Le modèle est exécuté localement sur la série synthétique avec ses caractéristiques causales. La règle fixe prend le relais si l’artefact est indisponible ou incompatible. Le débit et les décisions sont dévoilés progressivement.

## Données et reproductibilité

Exécuter dans Jupyter avec le dépôt disponible localement, dans l’ordre **02 Simulation → 03 Détection classique → 04 Machine Learning → 05 Comparaison → 06 Intégration**. Dans Colab, rendre le dossier complet accessible et se placer dans `WaterGuard_Dashboard` avant d’exécuter les notebooks. Redémarrer Streamlit après avoir régénéré les CSV pour actualiser le cache. Le notebook `data-vis.ipynb` audite à part le fichier d’origine préparé. Son unité n’est pas confirmée. Le projet principal entraîne et teste les détecteurs sur les simulations, avec des séries indépendantes.

Le tableau de bord lit `data/simulation/`, `results/classical/classical_predictions.csv` et les prédictions et scores de validation de `results/ml/`. Il reconstruit les KPI à partir des prédictions alignées sur les mesures. Les copies historiques à la racine de `data/` restent archivées. La copie historique `data/comparison_kpi.csv` indique 25 fausses alertes pour la forêt aléatoire. Le calcul reproductible du notebook 05 et du dashboard en compte **24**. La démonstration lit exclusivement le modèle local livré dans `models/`. Si la version de scikit-learn diffère, utiliser la version de l’environnement de vérification ou régénérer le modèle avec le notebook 04 dans l’environnement utilisé pour Streamlit.

### Convention de calcul

Un relevé horodaté à 02 h 00 couvre [02 h 00, 02 h 05[. Le détecteur décide à 02 h 05. Le délai inclut donc la durée d’acquisition, conformément au notebook 05. Les tableaux intermédiaires du notebook classique 03 utilisent le début de l’intervalle. Un épisode positif sans recouvrement avec une fuite est une fausse alerte. Une fuite est détectée si au moins un relevé la recouvre pendant une alerte selon la convention du notebook 05. Le volume avant détection inclut le volume total des fuites manquées. L’économie potentielle suppose une intervention immédiate idéale.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Les tests recoupent les prédictions classiques, les KPI, les événements et les scénarios avec les CSV des notebooks. Ils contrôlent les réglages, le délai, la causalité des 14 entrées ML, l’égalité des prédictions et le secours classique.

## Matrice de conformité au sujet

| Exigence | Preuve dans le projet | État |
| --- | --- | --- |
| §11 · Simuler le débit en temps normal | Génération des données, notebook 02, CSV synthétiques | Couvert |
| §11 · Injecter un débit continu inhabituel | Génération des données, notebook 02, `leak_events.csv` | Couvert |
| §11 · Définir une règle ou une moyenne glissante | Traitement et décision, notebook 03, `waterguard/detection.py` | Couvert |
| §11 · Identifier les intervalles suspects | Graphique de traitement, journal d’alertes, notebook 03 | Couvert |
| §11 · Évaluer les alertes face aux fuites simulées et calculer les quatre indicateurs | Analyse, notebook 05, `waterguard/metrics.py` | Couvert |
| §14.1 · Problème, usagers, capteur, traitement, actions, architecture, hypothèses et limites | Accueil, Modélisation, PDF de phase 1 | Couvert |
| §14.2 · Jeu de données, unités, variables, trois situations, export CSV | Génération des données, notebook 02, dictionnaire à l’écran | Couvert |
| §14.3 · Programmer la décision, produire des alertes, calculer des indicateurs et comparer | Traitement et décision, Analyse, notebooks 03 à 05 | Couvert |
| §14.4 · Deux graphiques lisibles, interprétation, limites et deux améliorations | Analyse des résultats | Couvert |
| §15 · Code Python commenté et données générées | Notebooks 02 à 06, modules Python et CSV | Présents |
| §15 · Rapport final PDF de 6 à 10 pages | `docs/WaterGuard_ML_Phase_1.pdf` couvre la conception en quatre pages | Rapport final à remettre |
| §15 · Présentation orale synthétique | Parcours ci-dessus et page Démonstration | Oral à préparer et à présenter par le groupe |
| §16 · Évaluation sur 20 | Pages liées à la modélisation, simulation, aux KPI et aux graphiques | Note et maîtrise évaluées par l’enseignant |
| §17 · Exécution dans Colab ou Jupyter, dépendances, résultats issus du code, absence de matériel et d’abonnement | Notebooks, `requirements.txt`, résultats reproductibles, prototype local | Exécution locale vérifiée. Colab à vérifier si retenu pour la remise |
| §17 · Compréhension et vérification du code par le groupe | Pseudocode, paramètres, interprétations et tests | À démontrer en soutenance |

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py