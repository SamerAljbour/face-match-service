# Face match service

`POST /compare` requires multipart fields `profile_photo` and `selfie`, plus an
`X-API-Key` header matching `FACE_MATCH_API_KEY`. It returns the same numeric
`distance` and no-face error values as the legacy combined service.

Deploy this directory as its own Render Docker root. Use `/health` as the health
check and keep one Uvicorn worker to constrain memory use.

