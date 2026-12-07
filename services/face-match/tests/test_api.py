import sys
from types import SimpleNamespace
from unittest.mock import Mock

from fastapi.testclient import TestClient

from face_match.main import app


def test_compare_contract(monkeypatch):
    monkeypatch.setenv("FACE_MATCH_API_KEY", "test-key")
    monkeypatch.setitem(
        sys.modules,
        "face_recognition",
        SimpleNamespace(
            load_image_file=Mock(side_effect=lambda file: file.read()),
            face_encodings=Mock(side_effect=[[object()], [object()]]),
            face_distance=Mock(return_value=[0.42]),
        ),
    )
    files = {
        "profile_photo": ("profile.jpg", b"profile"),
        "selfie": ("selfie.jpg", b"selfie"),
    }
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.post("/compare", files=files).status_code == 401
        response = client.post(
            "/compare", files=files, headers={"X-API-Key": "test-key"}
        )

    assert response.status_code == 200
    assert response.json() == {"distance": 0.42}

