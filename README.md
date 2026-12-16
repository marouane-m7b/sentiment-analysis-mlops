# sentiment-analysis-mlops

A sentiment analysis platform with a FastAPI inference API, a React dashboard,
and a reproducible IMDb baseline using TF-IDF and logistic regression.

- [Dataset, training, evaluation, and DVC artifact sharing](docs/dataset.md)
- [API contract](docs/api-contract.md)
- [Frontend development](docs/frontend/README.md)

## Model artifacts

Use the existing `models/baseline.joblib` and `reports/baseline-metrics.json` if
they are available. Otherwise, create a local `.env` from `.env.example`, set
the Backblaze application key there, and pull just the two artifacts:

```sh
uv run --isolated --no-project --python 3.12 --with dvc==3.67.1 --with dvc-s3==3.3.0 python scripts/dvc_with_env.py pull --remote b2storage models/baseline.joblib reports/baseline-metrics.json
```

Compose mounts both files read-only. The images and containers require no
Backblaze credentials or IMDb review CSV. After replacing the files, recreate
the backend so it loads the new model and evaluation report:

```sh
docker compose up -d --force-recreate backend
```

## Docker Compose

Use Docker with Compose 2.24.4 or newer. From the repository root:

```sh
docker compose up -d --build --wait
```

Open the [dashboard](http://localhost:18080/) or [API docs](http://localhost:18080/docs).
Nginx serves the production frontend and forwards API requests on the same
origin. Only the frontend port is published to the host. For public deployment,
put the stack behind a TLS-enabled proxy.

| Compose variable | Default | Purpose |
| --- | --- | --- |
| `APP_BIND_ADDRESS` | `127.0.0.1` | Host address for the published production frontend |
| `APP_PORT` | `18080` | Host port for the production frontend and API proxy |
| `MODEL_ARTIFACT_PATH` | `./models/baseline.joblib` | Host path to the trusted model file |
| `METRICS_ARTIFACT_PATH` | `./reports/baseline-metrics.json` | Host path to the matching metrics report |
| `SENTIMENT_CORS_ALLOWED_ORIGINS` | `[]` | JSON array of extra browser origins for the backend. The same-origin setup needs none. |

Use the development overlay for live source reload:

```sh
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build --wait
```

The [Vite dashboard](http://localhost:5173/) connects to the [development API](http://localhost:18000/docs).
Override `VITE_PORT` or `API_PORT` if those ports are occupied. The overlay
updates the frontend API URL and backend CORS settings accordingly. Rebuild
after dependency changes. To stop either stack, use `docker compose down` with
the same `-f` arguments used to start it.

## Local development without Docker

Use Python 3.12, uv, and Node.js 24. From the repository root:

```sh
uv sync --locked
uv run --locked uvicorn sentiment_analysis.api.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```sh
cd frontend
npm ci
npm run dev
```

Open [localhost:5173](http://localhost:5173/) and
[localhost:8000/docs](http://localhost:8000/docs). If Windows reserves port
`8000`, run Uvicorn on `18000` and set `VITE_API_URL=http://localhost:18000`
in `frontend/.env.local` before starting Vite. `VITE_API_URL` is public
browser configuration. The Compose production build sets it to `/`.

## Tests and CI

Run from the repository root:

```sh
uv run --locked pytest -q -W error
uv run --locked ruff check .
uv run --locked ruff format --check .
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
docker compose build
```

The frontend build includes TypeScript validation. GitHub Actions runs the
backend and frontend checks and verifies the production image builds without
model artifacts, the IMDb dataset, or Backblaze credentials.
