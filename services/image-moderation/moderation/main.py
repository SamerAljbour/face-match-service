import asyncio
import hmac
import logging
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import FastAPI, File, Header, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from .compare import router as compare_router
from .config import Settings, get_settings
from .image_io import InvalidImage, UnsupportedImage, decode_image
from .models import InferenceEngine
from .policy import decide
from .schemas import ModerationResult, error_result


logger = logging.getLogger(__name__)


class ImageTooLarge(ValueError):
    pass


def create_app(
    settings: Settings | None = None,
    engine_factory: Callable[[Settings], InferenceEngine] = InferenceEngine,
    include_compare: bool = True,
) -> FastAPI:
    config = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        application.state.engine = engine_factory(config)
        application.state.semaphore = asyncio.Semaphore(config.concurrency)

        async def load_models():
            try:
                await run_in_threadpool(application.state.engine.load)
            except Exception as exc:
                logger.error("moderation_model_initialization_failed exception_type=%s", type(exc).__name__)

        loading = asyncio.create_task(load_models()) if config.api_key else None
        try:
            yield
        finally:
            if loading is not None:
                await loading

    title = "Face Match and Image Moderation" if include_compare else "Image Moderation"
    application = FastAPI(title=title, version="1.0.0", lifespan=lifespan)
    if include_compare:
        application.include_router(compare_router)

    @application.get("/health")
    async def health():
        return {"status": "ok"}

    @application.get("/moderation/health")
    async def moderation_health():
        ready = bool(application.state.engine.ready and config.api_key)
        body = {"status": "ok" if ready else "not_ready", "ready": ready}
        return JSONResponse(body, status_code=200 if ready else 503)

    @application.post("/moderate", response_model=ModerationResult)
    async def moderate(
        image: UploadFile = File(...), x_api_key: str | None = Header(default=None)
    ):
        if not config.api_key:
            return JSONResponse(error_result("service_error").model_dump(), status_code=503)
        if x_api_key is None or not hmac.compare_digest(x_api_key.encode(), config.api_key.encode()):
            return JSONResponse({"detail": "unauthorized"}, status_code=401)
        if not application.state.engine.ready:
            return JSONResponse(error_result("service_error").model_dump(), status_code=503)

        try:
            data = await _read_limited(image, config.max_file_bytes)
        except ImageTooLarge:
            return JSONResponse(error_result("image_too_large").model_dump(), status_code=413)
        finally:
            await image.close()

        async with application.state.semaphore:
            try:
                pil_image, rgb = await run_in_threadpool(
                    decode_image,
                    data,
                    config.max_image_pixels,
                    config.min_image_width,
                    config.min_image_height,
                )
                values = await run_in_threadpool(application.state.engine.moderate, pil_image, rgb)
                return decide(values, config, application.state.engine.bundle.versions)
            except UnsupportedImage:
                return JSONResponse(error_result("unsupported_image").model_dump(), status_code=415)
            except InvalidImage:
                return JSONResponse(error_result("invalid_image").model_dump(), status_code=400)
            except Exception as exc:
                # Do not log the upload, filename, model output, API key, or user data.
                logger.error(
                    "moderation_inference_failed exception_type=%s",
                    type(exc).__name__,
                )
                return JSONResponse(
                    error_result(
                        "service_error", application.state.engine.bundle.versions
                    ).model_dump(),
                    status_code=503,
                )

    return application


async def _read_limited(upload: UploadFile, limit: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while chunk := await upload.read(min(1024 * 1024, limit + 1 - total)):
        total += len(chunk)
        if total > limit:
            await upload.close()
            raise ImageTooLarge
        chunks.append(chunk)
    return b"".join(chunks)


app = create_app()
moderation_app = create_app(include_compare=False)

