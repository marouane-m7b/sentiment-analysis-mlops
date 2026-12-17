# Sentiment Analysis MLOps

Classer des avis IMDb en anglais et servir le même modèle évalué depuis une API FastAPI et un tableau de bord React. Le projet relie un corpus identifié, un entraînement reproductible, des artefacts versionnés et un déploiement vérifié.

| Modèle | Test officiel IMDb | Exactitude | F1 positif |
| --- | ---: | ---: | ---: |
| `baseline-imdb-v1` · TF-IDF + régression logistique | 25 000 avis | **89,82 %** | **89,88 %** |

[Rapport académique PDF](output/pdf/rapport_sentiment_mlops.pdf) · [Sources LaTeX](rapport/rapport_sentiment_mlops.tex) · [Jeu de données](docs/dataset.md) · [Contrat API](docs/api-contract.md)

## Méthode et reproductibilité

1. Le [corpus IMDb de Stanford](https://ai.stanford.edu/~amaas/data/sentiment/) fournit 50 000 avis étiquetés, répartis en 25 000 avis d'entraînement et 25 000 avis de test. Chaque partition contient 12 500 avis négatifs et 12 500 positifs. Le script vérifie le SHA-256 de l'archive et conserve les affectations officielles dans le CSV.
2. Le prétraitement décode le HTML, normalise l'Unicode et la casse, retire les balises et les URL, puis extrait les jetons en conservant les contractions. Les empreintes des jetons normalisés ont révélé 123 lignes d'entraînement qui recoupaient le test. L'ajustement a utilisé les 24 877 lignes restantes.
3. Le vocabulaire TF-IDF est ajusté sur ces seules lignes. Il utilise des unigrammes et des bigrammes, avec un maximum de 20 000 caractéristiques. La régression logistique est ajustée sur CPU et le couple vectoriseur-classifieur est sérialisé dans `models/baseline.joblib`.
4. Le modèle sauvegardé est réévalué sur les 25 000 avis officiels de test, sans nouvel entraînement. Le rapport de référence est lié au SHA-256 de l'artefact de modèle.

Le CSV et l'archive restent locaux. Le dépôt partage les artefacts autorisés et les résultats agrégés. La [documentation du corpus](docs/dataset.md) présente la source, la citation et le périmètre de redistribution.

## Résultats de classification

| Classe ou moyenne | Précision | Rappel | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| Négative | 90,32 % | 89,20 % | 89,76 % | 12 500 |
| Positive | 89,33 % | 90,44 % | 89,88 % | 12 500 |
| Macro | 89,83 % | 89,82 % | 89,82 % | 25 000 |
| Pondérée | 89,83 % | 89,82 % | 89,82 % | 25 000 |

L'exactitude globale est de **89,82 %**. Les moyennes macro et pondérée coïncident à la précision affichée car le test est équilibré.

| Classe réelle | Prédite négative | Prédite positive |
| --- | ---: | ---: |
| Négative | 11 150 | 1 350 |
| Positive | 1 195 | 11 305 |

![Matrice de confusion du test officiel IMDb](reports/confusion-matrix.png)

**Analyse des erreurs.** Le modèle commet 2 545 erreurs, soit 10,18 % des avis de test. Le taux d'erreur atteint 10,80 % pour les avis négatifs et 9,56 % pour les avis positifs. Les marqueurs de contraste sont associés à davantage d'erreurs dans les deux classes. Les marqueurs de négation présentent des tendances opposées selon la classe réelle. Ces observations lexicales ne suffisent pas à expliquer les prédictions ni à identifier le sarcasme.

[Classification JSON](reports/classification-report.json) · [Classification texte](reports/classification-report.txt) · [Analyse des erreurs](reports/error-analysis.json)

La réévaluation a vérifié les empreintes DVC des trois artefacts locaux et comparé les prédictions du modèle sauvegardé aux résultats de référence. La compilation du rapport utilise les résultats agrégés et la figure. Elle ne nécessite ni corpus ni modèle.

## Parcours dans Sentiment Studio

Le tableau de bord distingue les trois avis enregistrés dans ce navigateur des
25 000 avis du test officiel. La confiance moyenne de 90,7 % concerne les trois
prédictions visibles. L’exactitude de 89,82 % provient du test IMDb.

![Tableau de bord avec deux prédictions positives et une négative](rapport/figures/screenshots/dashboard.png)

### Comment lire une prédiction

Dans cet avis, le spectateur apprécie le jeu des acteurs et la photographie,
mais critique le rythme et la fin. Le modèle attribue 76,4 % à la classe
positive et 23,6 % à la classe négative. Il propose uniquement ces deux classes.

![Analyse de l’avis partagé et répartition des scores](rapport/figures/screenshots/prediction-mixed.png)

Comparer avec [l’avis positif](rapport/figures/screenshots/prediction-positive.png)
et [l’avis négatif](rapport/figures/screenshots/prediction-negative.png).
L’[historique](rapport/figures/screenshots/prediction-history.png) associe chaque
résultat à une version. La [fiche du modèle](rapport/figures/screenshots/model-overview.png)
présente les quatre mesures d’évaluation de cette version.

## Architecture

```mermaid
flowchart LR
    Browser["Navigateur · React / TypeScript"] -->|"HTTP, même origine"| Nginx["Nginx · SPA et proxy"]
    Nginx -->|"Santé, modèles, prédiction"| API["FastAPI · préparation et inférence"]
    Model["Modèle Joblib"] -->|"Montage en lecture seule"| API
    Scores["Rapport de métriques"] -->|"Montage en lecture seule"| API
    B2["Backblaze B2 · remote privé"] -.->|"DVC pull ciblé"| Model
    B2 -.->|"DVC pull ciblé"| Scores
    Browser --> Store["Historique · localStorage"]
```

- **FastAPI** charge le modèle une fois au démarrage. Les métriques sont exposées seulement si leur version et leur empreinte SHA-256 correspondent au modèle chargé.
- **React et Vite** fournissent le tableau de bord, l'analyse et l'historique. Les résultats réels et le mode démo ont des affichages distincts. Jusqu'à 200 analyses réussies restent dans le navigateur, avec leur texte. L'utilisateur peut effacer cet historique.
- **Nginx** sert le bundle statique en production et relaie les appels à FastAPI. Le backend reste sur le réseau privé de Compose.

| Route | Rôle |
| --- | --- |
| `GET /health` | État du service |
| `GET /api/v1/models` | Disponibilité, version et, le cas échéant, métriques du modèle |
| `POST /api/v1/predict` | Analyse d'un texte et retour du label, des probabilités et de la latence |

La prédiction renvoie `503` si le modèle n'est pas disponible. Le détail des requêtes et réponses figure dans le [contrat API](docs/api-contract.md).

## Démarrage

### Préparer les artefacts

Utiliser `models/baseline.joblib` et `reports/baseline-metrics.json` s'ils sont déjà disponibles. Pour les récupérer d'un autre poste, renseigner les deux variables de [.env.example](.env.example) dans un fichier local `.env` ignoré par Git, avec une clé d'application autorisée. Puis télécharger uniquement le modèle et ses métriques.

```sh
uv run --isolated --no-project --python 3.12 --with dvc==3.67.1 --with dvc-s3==3.3.0 python scripts/dvc_with_env.py pull --remote b2storage models/baseline.joblib reports/baseline-metrics.json
```

### Docker Compose

Utiliser Docker avec Compose 2.24.4 ou une version ultérieure.

```sh
docker compose up -d --build --wait
```

- Tableau de bord `http://localhost:18080/`
- Documentation OpenAPI `http://localhost:18080/docs`

La configuration de production n'expose que le port du frontend. Les deux fichiers d'artefacts sont montés en lecture seule. Les images ne contiennent ni avis IMDb ni identifiants Backblaze. Après remplacement des artefacts, recréer le backend avec `docker compose up -d --force-recreate backend`.

Pour le développement, utiliser la surcharge avec rechargement automatique.

```sh
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build --wait
```

Le frontend Vite est accessible sur `http://localhost:5173/` et l'API de développement sur `http://localhost:18000/docs`. Utiliser les mêmes arguments `-f` avec `docker compose down` pour arrêter la variante de développement.

| Configuration | Valeur par défaut | Usage |
| --- | --- | --- |
| `APP_BIND_ADDRESS` | `127.0.0.1` | Adresse d'écoute du frontend de production |
| `APP_PORT` | `18080` | Port publié du frontend et du proxy |
| `MODEL_ARTIFACT_PATH` | `./models/baseline.joblib` | Modèle local de confiance |
| `METRICS_ARTIFACT_PATH` | `./reports/baseline-metrics.json` | Rapport associé |
| `VITE_PORT` / `API_PORT` | `5173` / `18000` | Ports hôtes de l'overlay de développement |
| `SENTIMENT_CORS_ALLOWED_ORIGINS` | `[]` dans Compose de production | Origines navigateur supplémentaires, au format tableau JSON |

### Développement sans Docker

Utiliser Python 3.12, uv et Node.js 24. Lancer le backend depuis la racine.

```sh
uv sync --locked
uv run --locked uvicorn sentiment_analysis.api.main:app --reload --host 127.0.0.1 --port 8000
```

Dans un second terminal, lancer le frontend.

```sh
cd frontend
npm ci
npm run dev
```

Si Windows réserve le port 8000, lancer Uvicorn sur 18000 et définir `VITE_API_URL=http://localhost:18000` dans `frontend/.env.local` avant de démarrer Vite. Cette URL est publique. Ne pas placer de secret dans une variable `VITE_*`. Voir la [documentation frontend](docs/frontend/README.md).

## Git, DVC et intégration continue

Les branches de fonctionnalité sont intégrées via pull request. Git conserve le code, les configurations et les fichiers de verrouillage. [dvc.yaml](dvc.yaml) décrit la préparation du CSV et l'entraînement. [dvc.lock](dvc.lock) enregistre leurs dépendances et empreintes. Le [workflow GitHub Actions](.github/workflows/ci.yml) vérifie Python, le frontend et la construction des deux images, sans dépendre du remote B2. Les trois tâches ont réussi dans [l'exécution de référence de la PR 6](https://github.com/marouane-m7b/sentiment-analysis-mlops/actions/runs/49909229174).

```sh
uv run --locked pytest -q -W error
uv run --locked ruff check .
uv run --locked ruff format --check .
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
docker compose build
```

La construction frontend inclut la vérification TypeScript.

## Rapport académique

Le [rapport PDF](output/pdf/rapport_sentiment_mlops.pdf) reprend la mise en page et le logo ENSET du [gabarit OWASP A02](https://github.com/marouane-m7b/OWASP_A02/tree/main/rapport). Pour recompiler, installer Tectonic ou une distribution incluant `pdflatex`, puis lancer le script depuis la racine.

```sh
python scripts/compile_report.py
```

Le [script de compilation](scripts/compile_report.py) construit les tableaux à partir des résultats JSON et incorpore la figure vérifiée. Il ne charge pas le modèle et ne relance pas l'entraînement. Utiliser `--engine pdflatex` pour choisir explicitement ce moteur.

## Limites

L'évaluation couvre des avis de films polarisés en anglais. Elle ne mesure ni la généralisation à d'autres domaines, ni la calibration des probabilités, ni la performance sous charge. Une mise à disposition publique nécessite une configuration TLS et des contrôles adaptés au contexte de déploiement.
