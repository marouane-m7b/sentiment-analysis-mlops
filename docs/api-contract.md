# Sentiment API contract

The frontend defaults to `http://localhost:8000`. Set `VITE_API_URL` in
`frontend/.env.local` to override the origin. The backend must allow the
frontend development origin through CORS.

## GET /health

Returns a successful JSON response when the API is available. The client checks
the HTTP status and JSON validity. No particular health fields are required.

## GET /api/v1/models

Returns a JSON object containing a required `models` array.

```json
{
  "models": [
    { "name": "baseline", "version": null, "available": false }
  ]
}
```

Each entry requires a nonempty string `name`, a string or null `version` and
a boolean `available`. Send the name as the prediction request's `model`.
A null version means no version was reported. Availability controls selection
independently of version. Unavailable models remain visible and disabled.
An empty array is valid. Malformed lists or entries raise a client error.
An available model can include a `metrics` object with numeric `accuracy`,
`precision`, `recall`, and `f1` fields between 0 and 1. The API includes these
scores only when the report is valid and its version and SHA-256 match the
loaded model. An unavailable model has no metrics.

## POST /api/v1/predict

Send JSON with a nonempty text string and a model name.

```json
{
  "text": "This movie was excellent!",
  "model": "baseline"
}
```

A successful response has the following shape. Values below are examples.

```json
{
  "sentiment": "positive",
  "confidence": 0.95,
  "probabilities": { "positive": 0.95, "negative": 0.05 },
  "model_version": "baseline-v1",
  "latency_ms": 12.5
}
```

Sentiment is `positive` or `negative`. Confidence and probabilities are
numbers from 0 to 1. Latency is a nonnegative number in milliseconds.

## Errors and client behavior

The client blocks empty input and limits text to 10,000 characters. HTTP 422
indicates rejected input, HTTP 404 indicates an unknown model, and HTTP 503
indicates that no trained model is available. The client also handles HTTP 400
as rejected input. Network failures and requests exceeding 12 seconds produce
an unavailable message. Invalid prediction responses are rejected.
Users can retry after correcting the issue or restoring the API.

History holds up to 200 successful predictions, including input text, in
browser-local storage and survives page reload. If storage is unavailable,
new results remain in memory for the session. The demo workspace displays
illustrative data and disables analysis. Live mode loads model metadata from
the API.
