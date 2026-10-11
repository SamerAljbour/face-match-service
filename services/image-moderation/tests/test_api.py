import io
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
        self.bundle = SimpleNamespace(versions={"face": "fake", "nsfw": "fake"})

    def moderate(self, _pil_image, _rgb):
        return Measurements(1, 0.99, 0.25, 1.0, 140.0, 120.0, 0.02)


def make_client(**setting_overrides):
    return TestClient(create_app(Settings(**setting_overrides), FakeEngine))


def jpeg_bytes():
    output = io.BytesIO()
    Image.new("RGB", (32, 32), (120, 100, 80)).save(output, format="JPEG")
    return output.getvalue()


def test_health_is_ready_after_models_load():
    with make_client() as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "ready": True}


def test_invalid_image_is_rejected():
    with make_client() as client:
        response = client.post("/moderate", files={"image": ("bad.jpg", b"not an image")})

    assert response.status_code == 400
    assert response.json()["reasons"] == ["invalid_image"]


def test_oversized_image_is_rejected():
    with make_client(max_file_bytes=10) as client:
        response = client.post("/moderate", files={"image": ("large.jpg", b"x" * 11)})

    assert response.status_code == 413
    assert response.json()["reasons"] == ["image_too_large"]


def test_decoded_format_not_filename_is_enforced():
    output = io.BytesIO()
    Image.new("RGB", (2, 2)).save(output, format="GIF")
    with make_client() as client:
        response = client.post("/moderate", files={"image": ("fake.jpg", output.getvalue())})

    assert response.status_code == 415
    assert response.json()["reasons"] == ["unsupported_image"]


def test_safe_image_is_approved():
    with make_client() as client:
        response = client.post("/moderate", files={"image": ("photo.jpg", jpeg_bytes())})

    assert response.status_code == 200
    assert response.json()["decision"] == "approved"


def test_model_load_failure_is_not_ready_or_approved():
    class BrokenEngine(FakeEngine):
        def load(self):
            raise RuntimeError("boom")

    app = create_app(Settings(), BrokenEngine)
    with TestClient(app) as client:
        health = client.get("/health")
        response = client.post("/moderate", files={"image": ("photo.jpg", jpeg_bytes())})

    assert health.status_code == 503
    assert response.status_code == 503
    assert response.json()["decision"] == "manual_review"
    assert response.json()["reasons"] == ["service_error"]


def test_inference_failure_is_not_approved():
    class BrokenEngine(FakeEngine):
        def moderate(self, _pil_image, _rgb):
            raise RuntimeError("inference failed")

    with TestClient(create_app(Settings(), BrokenEngine)) as client:
        response = client.post("/moderate", files={"image": ("photo.jpg", jpeg_bytes())})

    assert response.status_code == 503
    assert response.json()["decision"] == "manual_review"
    assert response.json()["reasons"] == ["service_error"]

