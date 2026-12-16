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
This endpoint does not provide evaluation metrics.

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

The client blocks empty input and limits text to 5,000 characters. HTTP 400 and
422 indicate rejected input. Other unsuccessful statuses produce a server error
message with the status code. Network failures and requests exceeding 12 seconds
produce an unavailable message. Invalid prediction responses are rejected.
Users can retry after correcting the issue or restoring the API.

History contains up to 200 successful predictions in React memory and is cleared
on page reload. Demo workspace data is illustrative and never used to answer
an analysis request. Connecting to the API loads live model metadata.
