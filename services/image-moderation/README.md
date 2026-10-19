# Strict human-photo validation service

This private FastAPI service validates photos before FaceMatch stores or compares
them. It retains no images or embeddings. It combines YuNet one-face/five-landmark
detection, confidence and quality checks, CLIP content classification, and a
separate face-authenticity classifier.

JPEG and PNG are the only accepted decoded formats. Checks use decoded content,
byte size, pixel count, and dimensions rather than trusting filenames or request
MIME types. Missing models and inference errors fail closed.

## API and deployment

`POST /moderate` accepts one multipart field named `image` and requires an
`X-API-Key` matching `MODERATION_API_KEY`. `GET /health` returns HTTP 503 until
all models load and the key is configured. Approve only when the response is
HTTP 200, `decision` is `approved`, and `reasons` is empty.

Copy `.env.example` to `.env`, set a strong random API key, place the pinned
YuNet file at the configured path, install `requirements-dev.txt`, then run:

```console
uvicorn moderation.main:app --host 127.0.0.1 --port 8000
pytest
```

Or build the reproducible image, which downloads the pinned models:

```console
docker build -t image-moderation:2.0.0 .
docker run --read-only --tmpfs /tmp --security-opt no-new-privileges \
  -e MODERATION_API_KEY='a-long-random-secret' \
  -p 127.0.0.1:8000 image-moderation:2.0.0
```

Keep the endpoint on an internal network.

## User-facing reason mapping

Map codes through Laravel's existing translation system. Do not expose scores,
thresholds, or model versions to end users.

| Reason | English | Arabic |
|---|---|---|
| `no_face` | No human face was detected. | لم يتم اكتشاف وجه بشري. |
| `multiple_faces` | Only one person is allowed in the photo. | يُسمح بشخص واحد فقط في الصورة. |
| `not_real_human` | Cartoon, avatar, and animal images are not allowed. | لا يُسمح بصور الرسوم المتحركة أو الصور الرمزية أو الحيوانات. |
| face/quality reasons | The face is unclear. Please upload another photo. | الوجه غير واضح. يرجى تحميل صورة أخرى. |
| `synthetic_face` and file/service errors | Please upload a clear photo of a real human face. | يرجى تحميل صورة واضحة لوجه بشري حقيقي. |

Thresholds are operational defaults requiring calibration on representative,
consented images. Authenticity detection has false positives and false negatives;
rejection occurs only above the configured high-confidence threshold, and an
approval is never proof that an image is authentic.

## Required Laravel integration

This repository contains no Laravel application. The Laravel shared upload
service must quarantine files on a private disk, call this endpoint with short
connect/read timeouts, and persist a validation record tied to the exact object
(preferably by SHA-256). Every upload and reveal/compare path must require that
linked approval; never trust a client-provided status.

Keep the previous approved image until a replacement transaction succeeds. Apply
per-user and per-IP rate limits in Laravel, enforce retention for rejected and
quarantined files, and log request/user IDs plus reason codes—not images, crops,
landmarks, embeddings, or scores.

See `LICENSES.md` for model attribution.
