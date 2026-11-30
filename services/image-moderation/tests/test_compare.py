import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from moderation.config import Settings
from moderation.main import create_app


@pytest.mark.parametrize(
    ("encodings", "expected"),
    [
        ([[], []], {"error": "no_face_detected_in_profile_photo"}),
        ([[object()], []], {"error": "no_face_detected_in_selfie"}),
        ([[object()], [object()]], {"distance": 0.42}),
    ],
)
def test_compare_while_moderation_unavailable(monkeypatch, encodings, expected):
    monkeypatch.setenv("FACE_MATCH_API_KEY", "compare-test")
    monkeypatch.setitem(sys.modules, "face_recognition", SimpleNamespace(
        load_image_file=Mock(side_effect=lambda file: file.read()),
        face_encodings=Mock(side_effect=encodings),
        face_distance=Mock(return_value=[0.42]),
    ))
    with TestClient(create_app(Settings(api_key=""))) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/moderation/health").status_code == 503
        files = {"profile_photo": ("fixture.jpg", b"profile"), "selfie": ("fixture.jpg", b"selfie")}
        assert client.post("/compare", files=files, headers={"X-API-Key": "wrong"}).status_code == 401
        headers = {"X-API-Key": "compare-test"}
        assert client.post("/compare", headers=headers).json() == {"error": "missing_files"}
        response = client.post("/compare", files=files, headers=headers)
    assert response.status_code == 200
    assert response.json() == expected
