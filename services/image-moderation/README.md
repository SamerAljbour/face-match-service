# Image moderation service

This is an additive, private FastAPI service. It does not replace the existing
Flask face-match service. It accepts uploaded bytes only, retains no images, and
runs YuNet face detection plus the Falconsai NSFW classifier locally on CPU.

## Run locally

Copy `.env.example` to `.env`, place the pinned YuNet ONNX file at the configured
path, install `requirements-dev.txt`, and start from this directory:

```console
uvicorn moderation.main:app --host 127.0.0.1 --port 8000
pytest
```

For a reproducible production image (including pinned model downloads):

```console
docker build -t image-moderation:1.0.0 .
docker run --read-only --tmpfs /tmp --security-opt no-new-privileges \
  -p 127.0.0.1:8000:8000 image-moderation:1.0.0
```

`POST /moderate` accepts one multipart field named `image`; `GET /health`
returns HTTP 503 until both models load. All thresholds are initial operational
defaults, not universal accuracy guarantees, and can be tuned with the variables
in `.env.example`. Keep this endpoint on an internal network and enforce the
Laravel-side timeout and upload rate limit.

The classifier can miss unsafe material or produce false positives. Manual review
must remain available. This service does not attempt CSAM classification; that
requires specialized legal, safety, preservation, and reporting procedures.

Laravel integration is intentionally not present in this repository because it
contains no Laravel application. The Laravel app must quarantine and sanitize the
upload first, send only sanitized bytes, fail closed, and retain the current
approved photo until a moderation or administrator approval transaction succeeds.

See `LICENSES.md` for attribution and pinned model revisions.

