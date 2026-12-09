# Face match service

`POST /compare` requires multipart fields `profile_photo` and `selfie`, plus an
`X-API-Key` header matching `FACE_MATCH_API_KEY`. It returns the same numeric
`distance` and no-face error values as the legacy combined service.

This repository is the standalone face-match project. Image moderation lives in
the separate `image-moderation-service` project and has no runtime or Python
dependency on this service.

Deploy this repository directly to Render using `render.yaml`, or as a Docker
web service with the repository root as its Docker context. Use `/health` as the
health check and keep one Uvicorn worker to constrain memory use.

