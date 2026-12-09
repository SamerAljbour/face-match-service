import hmac
import logging
import os
from threading import Lock

from fastapi import FastAPI, Header, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from starlette.datastructures import UploadFile


logger = logging.getLogger(__name__)
compare_lock = Lock()
app = FastAPI(title="Face Match", version="1.0.0")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/compare")
async def compare(request: Request, x_api_key: str | None = Header(default=None)):
    key = os.environ.get("FACE_MATCH_API_KEY")
    if not key or not x_api_key or not hmac.compare_digest(x_api_key.encode(), key.encode()):
        return JSONResponse({"error": "unauthorized"}, status_code=401)

    try:
        async with request.form() as form:
            profile = form.get("profile_photo")
            selfie = form.get("selfie")
            if not isinstance(profile, UploadFile) or not isinstance(selfie, UploadFile):
                return JSONResponse({"error": "missing_files"}, status_code=400)
            return await run_in_threadpool(compare_images, profile.file, selfie.file)
    except Exception:
        logger.error("face_compare_failed")
        return JSONResponse({"error": "service_error"}, status_code=500)


def compare_images(profile_file, selfie_file):
    import face_recognition

    with compare_lock:
        try:
            profile_image = face_recognition.load_image_file(profile_file)
            selfie_image = face_recognition.load_image_file(selfie_file)
        except Exception:
            return JSONResponse({"error": "invalid_image"}, status_code=400)

        profile_encodings = face_recognition.face_encodings(profile_image)
        if not profile_encodings:
            return {"error": "no_face_detected_in_profile_photo"}

        selfie_encodings = face_recognition.face_encodings(selfie_image)
        if not selfie_encodings:
            return {"error": "no_face_detected_in_selfie"}

        distance = face_recognition.face_distance([profile_encodings[0]], selfie_encodings[0])[0]
        return {"distance": float(distance)}

