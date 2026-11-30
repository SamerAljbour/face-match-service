import io
import time
from contextlib import contextmanager
from types import SimpleNamespace

from fastapi.testclient import TestClient
from PIL import Image

from moderation.config import Settings
from moderation.main import create_app
from moderation.policy import Measurements


class FakeEngine:
    def __init__(self, _settings):
        self.ready = False
        self.bundle = None

    def load(self):
        self.ready = True
        self.bundle = SimpleNamespace(
            versions={
                "face": "fake",
                "content": "fake",
                "authenticity": "fake",
                "nsfw": "fake",
            }
        )

    def moderate(self, _pil_image, _rgb):
        return Measurements(
            1, 0.99, 0.25, 1.0, 5, True, 140.0, 120.0, 0.90, 0.03, None, 0.02, 0.02
        )


@contextmanager
def make_client(engine=FakeEngine, **setting_overrides):
    with TestClient(create_app(Settings(api_key="test-secret", **setting_overrides), engine)) as client:
        deadline = time.monotonic() + 2
        while client.get("/moderation/health").status_code != 200:
            assert time.monotonic() < deadline, "test engine did not become ready"
            time.sleep(0.01)
        yield client


AUTH = {"X-API-Key": "test-secret"}


def jpeg_bytes():
    output = io.BytesIO()
    Image.new("RGB", (320, 320), (120, 100, 80)).save(output, format="JPEG")
    return output.getvalue()


def test_health_is_ready_after_models_load():
    with make_client() as client:
        response = client.get("/moderation/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "ready": True}


def test_invalid_image_is_rejected():
    with make_client() as client:
        response = client.post(
            "/moderate", headers=AUTH, files={"image": ("bad.jpg", b"not an image")}
        )

    assert response.status_code == 400
    assert response.json()["reasons"] == ["invalid_image"]


def test_oversized_image_is_rejected():
    with make_client(max_file_bytes=10) as client:
        response = client.post(
            "/moderate", headers=AUTH, files={"image": ("large.jpg", b"x" * 11)}
        )

    assert response.status_code == 413
    assert response.json()["reasons"] == ["image_too_large"]


def test_decoded_format_not_filename_is_enforced():
    output = io.BytesIO()
    Image.new("RGB", (2, 2)).save(output, format="GIF")
    with make_client() as client:
        response = client.post(
            "/moderate", headers=AUTH, files={"image": ("fake.jpg", output.getvalue())}
        )

    assert response.status_code == 415
    assert response.json()["reasons"] == ["unsupported_image"]


def test_safe_image_is_approved():
    with make_client() as client:
        response = client.post(
            "/moderate", headers=AUTH, files={"image": ("photo.jpg", jpeg_bytes())}
        )

    assert response.status_code == 200
    assert response.json()["decision"] == "approved"


def test_model_load_failure_is_not_ready_or_approved(caplog):
    class BrokenEngine(FakeEngine):
        def load(self):
            raise RuntimeError("boom")

    app = create_app(Settings(api_key="test-secret"), BrokenEngine)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        health = client.get("/moderation/health")
        response = client.post(
            "/moderate", headers=AUTH, files={"image": ("photo.jpg", jpeg_bytes())}
        )

    assert health.status_code == 503
    assert response.status_code == 503
    assert response.json()["decision"] == "rejected"
    assert response.json()["reasons"] == ["service_error"]
    assert "moderation_model_initialization_failed exception_type=RuntimeError" in caplog.text
    assert "boom" not in caplog.text


def test_inference_failure_is_not_approved(caplog):
    class BrokenEngine(FakeEngine):
        def moderate(self, _pil_image, _rgb):
            raise RuntimeError("inference failed")

    with make_client(engine=BrokenEngine) as client:
        response = client.post(
            "/moderate", headers=AUTH, files={"image": ("photo.jpg", jpeg_bytes())}
        )

    assert response.status_code == 503
    assert response.json()["decision"] == "rejected"
    assert response.json()["reasons"] == ["service_error"]
    assert "moderation_inference_failed exception_type=RuntimeError" in caplog.text
    assert "inference failed" not in caplog.text


def test_moderation_requires_api_key():
    with make_client() as client:
        response = client.post("/moderate", files={"image": ("photo.jpg", jpeg_bytes())})
        wrong_key = client.post(
            "/moderate", headers={"X-API-Key": "wrong"}, files={"image": ("photo.jpg", jpeg_bytes())}
        )

    assert response.status_code == 401
    assert wrong_key.status_code == 401


def test_small_image_is_rejected_after_content_decode():
    output = io.BytesIO()
    Image.new("RGB", (100, 100)).save(output, format="PNG")
    with make_client() as client:
        response = client.post(
            "/moderate", headers=AUTH, files={"image": ("small.png", output.getvalue())}
        )

    assert response.status_code == 400
    assert response.json()["reasons"] == ["invalid_image"]

