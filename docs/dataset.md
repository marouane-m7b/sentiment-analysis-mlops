# IMDb 50K baseline

The source is the [Stanford Large Movie Review Dataset v1.0](https://ai.stanford.edu/~amaas/data/sentiment/).
The preparation script uses [the original archive](https://ai.stanford.edu/~amaas/data/sentiment/aclImdb_v1.tar.gz)
with SHA-256 `c40f74a18d3b61f90feba1e17730e0d38e8b97c05fde7008942e91923d1658fe`.

Cite Andrew L. Maas, Raymond E. Daly, Peter T. Pham, Dan Huang, Andrew Y. Ng,
and Christopher Potts, *Learning Word Vectors for Sentiment Analysis*,
ACL 2011, pp. 142–150. [Paper and citation](https://aclanthology.org/P11-1015/)

Stanford distributes the dataset as a research benchmark. The source page and
bundled README request citation and do not specify a separate dataset license.
The underlying text comes from IMDb reviews. The project keeps the archive and
CSV local. Check the applicable terms and permissions before redistributing
review text or publishing a DVC remote for it. [Stanford terms of use](https://www.stanford.edu/site/terms/)

## Prepare and train

From the repository root, with Python 3.12 and uv available:

```sh
uv sync --locked
uv run --locked dvc repro
uv run --locked dvc status
```

To prepare just the CSV, run `uv run --locked python scripts/prepare_imdb.py`.
The script downloads the archive to `data/raw/aclImdb_v1.tar.gz` only when it
is missing. Each run checks the checksum and opens the archive. It streams
regular entries without extracting files to disk, checks labeled filenames,
ratings, UTF-8 text, review IDs and per-group counts, and writes the UTF-8 CSV
atomically in a deterministic order. The CSV columns are `text`, `sentiment`
and `split`. The 50,000 unlabeled reviews and the precomputed features are
outside this supervised dataset.

| Official split | Negative | Positive | Total |
| --- | ---: | ---: | ---: |
| Train | 12,500 | 12,500 | 25,000 |
| Test | 12,500 | 12,500 | 25,000 |
| Total | 25,000 | 25,000 | 50,000 |

The source contains 424 rows beyond the first occurrence of each normalized
token sequence, with 123 sequences shared by train and test and no conflicting
labels for identical sequences. The CSV retains all rows. Before fitting, the
pipeline logs and excludes training rows whose normalized token sequences
appear in the test split. The IMDb run excluded 123 training rows, leaving
24,877 for fitting and all 25,000 for evaluation. The holdout text is compared
only for overlap detection. The vectorizer and classifier fit on the remaining
training records. Datasets without a split column use the seeded stratified
fallback.

## Outputs and sharing

- `data/raw/sentiment.csv` is the DVC output of preparation.
- `models/baseline.joblib` is the fitted TF-IDF and logistic regression model.
- `reports/baseline-metrics.json` contains official test scores, per-class
  results, a confusion matrix ordered negative then positive, training row
  counts, and CPU fit duration. Top-level precision, recall and F1 refer to
  the positive class. Fit duration can vary between runs.

Git tracks the pipeline configuration and `dvc.lock`. DVC caches the data,
model and report locally. With no DVC remote configured, another machine can
download the verified source from Stanford and reproduce the pipeline with
`dvc repro`. Sharing cached artifacts across machines requires an authorized
remote and permission to distribute its contents.

`GET /api/v1/models` includes a numeric `metrics` object when the configured
report contains valid scores and matches the loaded model version and SHA-256.
The default report path is `reports/baseline-metrics.json`. Override it with
`SENTIMENT_METRICS_ARTIFACT` and restart the API after changing artifacts.
