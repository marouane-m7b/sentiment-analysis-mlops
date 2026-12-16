# sentiment-analysis-mlops

A sentiment analysis platform with a FastAPI inference API, a React dashboard,
and a reproducible IMDb baseline using TF-IDF and logistic regression.

- [Dataset, training, evaluation, and DVC artifact sharing](docs/dataset.md)
- [API contract](docs/api-contract.md)
- [Frontend development](docs/frontend/README.md)

The DVC remote shares the trained model and evaluation report. Each workstation
can prepare the review CSV locally from the checksum-verified Stanford archive.
