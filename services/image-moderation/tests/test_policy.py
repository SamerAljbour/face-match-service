import pytest

from moderation.config import Settings
from moderation.policy import Measurements, decide


VERSIONS = {"face": "test-face", "nsfw": "test-nsfw"}


def measurements(**changes):
    values = {
        "face_count": 1,
        "face_confidence": 0.98,
        "face_ratio": 0.20,
        "face_visible_ratio": 1.0,
        "blur_score": 150.0,
        "brightness": 120.0,
        "nsfw_score": 0.05,
    }
    values.update(changes)
    return Measurements(**values)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"face_count": 0, "face_confidence": None, "face_ratio": None}, "no_face"),
        ({"face_count": 2}, "multiple_faces"),
        ({"face_ratio": 0.01}, "face_too_small"),
        ({"blur_score": 2.0}, "face_not_clear"),
        ({"brightness": 5.0}, "image_too_dark"),
        ({"brightness": 250.0}, "image_too_bright"),
        ({"nsfw_score": 0.90}, "inappropriate_content"),
    ],
)
def test_rejection_rules(changes, reason):
    result = decide(measurements(**changes), Settings(), VERSIONS)

    assert result.decision == "rejected"
    assert reason in result.reasons


def test_medium_nsfw_is_manual_review():
    result = decide(measurements(nsfw_score=0.70), Settings(), VERSIONS)

    assert result.decision == "manual_review"
    assert result.reasons == ["uncertain_content"]


def test_safe_clear_single_face_is_approved():
    result = decide(measurements(), Settings(), VERSIONS)

    assert result.decision == "approved"
    assert result.reasons == []

