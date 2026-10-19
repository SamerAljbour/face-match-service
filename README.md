# face-match-service

The existing Flask `/compare` service remains at the repository root.

An independent, self-hosted strict human-photo validation service is available at
[`services/image-moderation`](services/image-moderation/README.md). It runs as a
separate FastAPI process/container and does not replace face matching.

This repository does not contain a Laravel application, so Laravel-side upload,
private-storage, localization, authorization, persistence, reveal, retention,
and rate-limit changes cannot be implemented here. The service README defines
the fail-closed integration contract those paths must enforce.
