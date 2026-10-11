# face-match-service

The existing Flask `/compare` service remains at the repository root.

An independent, self-hosted profile-photo moderation service has been added at
[`services/image-moderation`](services/image-moderation/README.md). It runs as a
separate FastAPI process/container and does not replace face matching.
