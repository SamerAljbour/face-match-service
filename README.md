# Face match and image moderation services

This repository is a Render monorepo with two independent web services. Splitting
the processes prevents dlib face matching and the transformer moderation models
from sharing the same RAM allocation.

| Render service | Root directory | Endpoint | Secret |
|---|---|---|---|
| `tolba-face-match` | `services/face-match` | `POST /compare` | `FACE_MATCH_API_KEY` |
| `tolba-image-moderation` | `services/image-moderation` | `POST /moderate` | `MODERATION_API_KEY` |

Both services bind to Render's `PORT` with one Uvicorn worker. Do not increase
the worker count: every moderation worker loads another copy of all models.

The root `Dockerfile` remains temporarily as the legacy combined deployment.
This allows the two new services to be deployed and verified without changing
the service currently used by `tolba.world`.

## Safe Render migration

1. Push this version to the branch connected to Render. Leave the existing
   combined Render service and all current Tolba environment variables unchanged.
2. In Render, create a new **Web Service** from the same repository for face
   matching. Select Docker and set **Root Directory** to `services/face-match`.
   Keep Dockerfile Path as `./Dockerfile`, Docker Context as `.`, and Health Check
   Path as `/health`. Set `FACE_MATCH_API_KEY` to the exact value currently used
   by Tolba.
3. Create a second **Web Service** from the same repository for moderation. Set
   **Root Directory** to `services/image-moderation`, Dockerfile Path to
   `./Dockerfile`, Docker Context to `.`, and Health Check Path to
   `/moderation/health`. Set `MODERATION_API_KEY` to the exact value currently
   used by Tolba as `IMAGE_MODERATION_API_KEY`.
4. Alternatively, create both services as a Render Blueprint from `render.yaml`.
   Render will prompt for both secrets because they are marked `sync: false`.
5. Use one instance and one worker per service. Start face matching on the
   smallest suitable instance. Moderation holds three transformer models, so
   watch its peak memory during startup and a real request; select an instance
   with enough RAM if 512 MB still produces an out-of-memory restart.
6. Wait for both deployments to become healthy. Verify the face service:

   ```console
   curl -fsS https://FACE-SERVICE.onrender.com/health
   curl -i -X POST https://FACE-SERVICE.onrender.com/compare \
     -H "X-API-Key: FACE_KEY" \
     -F "profile_photo=@profile.jpg" \
     -F "selfie=@selfie.jpg"
   ```

7. Verify moderation only after `/moderation/health` returns HTTP 200 and
   `{"status":"ok","ready":true}`:

   ```console
   curl -i https://MODERATION-SERVICE.onrender.com/moderation/health
   curl -i -X POST https://MODERATION-SERVICE.onrender.com/moderate \
     -H "X-API-Key: MODERATION_KEY" \
     -F "image=@profile.jpg"
   ```

8. In the Tolba/Laravel production environment, change only the face-match base
   URL to the new face service URL. Clear and rebuild the Laravel configuration
   cache, then test the face-match flow on `tolba.world`. Do not change DNS or
   the `tolba.world` custom domain.
9. Change only the image-moderation base URL to the new moderation service URL.
   Clear/rebuild configuration cache again, then test upload, rejection, and
   approval flows. The API keys and endpoint paths remain unchanged.
10. Keep the legacy combined service running during an observation window. If a
    problem occurs, restore the previous Laravel URL and rebuild its config cache.
    Delete the legacy service only after production logs and Render memory graphs
    are stable.

The exact Laravel variable names are application-specific. In the earlier
integration they were the face-match service base URL and moderation service
base URL, with `FACE_MATCH_API_KEY` and `IMAGE_MODERATION_API_KEY` holding the
matching secrets. Never expose either service secret to browser JavaScript.

Render treats commands, Dockerfile paths, and build context as relative to each
service root. Changes below one root deploy only that service. See the
[moderation contract](services/image-moderation/README.md) for response handling.
