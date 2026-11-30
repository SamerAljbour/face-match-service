# face-match-service

One FastAPI process serves both `POST /compare` and `POST /moderate`.
Comparison accepts multipart `profile_photo` and `selfie` and returns a
numeric `distance` or the existing no-face error. Moderation accepts multipart
`image`. Both use the `X-API-Key` header with separate shared secrets.
See the [moderation contract](services/image-moderation/README.md).

Build from the repository root with `docker build -t face-match-service .`.
For a diagnostic container, supply both keys via a local env file outside the
build context and run:

```console
docker run --rm --memory=512m --memory-swap=512m --env-file /path/to/test.env -p 127.0.0.1:10000:10000 face-match-service
```

Check `GET /health` for liveness and `GET /moderation/health` for model readiness.
Run authenticated multipart requests to both endpoints before deploying. Monitor
container memory through startup and inference on both routes. The 512 MB limit
needs verification with the actual models loaded, including after both endpoints
have been exercised.

Use the existing Render Docker service with the repository root as its root
directory, `./Dockerfile`, the image's default command, and `/health` as the
health check path. Uvicorn binds to Render's `PORT`. Set `FACE_MATCH_API_KEY`
and `MODERATION_API_KEY` in Render's environment.

Set both Laravel service base URLs to the existing Render service URL. Laravel
`FACE_MATCH_API_KEY` must match Render `FACE_MATCH_API_KEY`. Laravel
`IMAGE_MODERATION_API_KEY` must match Render `MODERATION_API_KEY`. Point the
Laravel moderation health probe to `/moderation/health` and refresh Laravel's
configuration cache when applying these settings.

This repository does not contain a Laravel application, so Laravel-side upload,
private-storage, localization, authorization, persistence, reveal, retention,
and rate-limit changes cannot be implemented here. The service README defines
the fail-closed integration contract those paths must enforce.
