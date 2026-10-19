import pytest

from moderation.config import Settings
from moderation.policy import Measurements, decide


VERSIONS = {
    "face": "test-face",
    "content": "test-content",
    "authenticity": "test-auth",
    "nsfw": "test-nsfw",
}


def measurements(**changes):
    values = {
        "face_count": 1,
        "face_confidence": 0.98,
        "face_ratio": 0.20,
        "face_visible_ratio": 1.0,
        "landmark_count": 5,
        "eyes_detected": True,
        "blur_score": 150.0,
        "brightness": 120.0,
        "human_photo_score": 0.90,
        "prohibited_content_score": 0.03,
        "prohibited_content_label": None,
        "synthetic_score": 0.05,
        "nsfw_score": 0.05,
    }
    values.update(changes)
    return Measurements(**values)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"face_count": 0, "face_confidence": None, "face_ratio": None}, "no_face"),
        ({"face_count": 2}, "multiple_faces"),
        ({"face_confidence": 0.50}, "low_face_confidence"),
        ({"face_ratio": 0.01}, "face_too_small"),
        ({"landmark_count": 3}, "face_not_clear"),
        ({"eyes_detected": False}, "face_not_clear"),
        ({"blur_score": 2.0}, "face_not_clear"),
        ({"brightness": 5.0}, "image_too_dark"),
        ({"brightness": 250.0}, "image_too_bright"),
        ({"human_photo_score": 0.20}, "not_real_human"),
        ({"prohibited_content_score": 0.80}, "not_real_human"),
        ({"synthetic_score": 0.95}, "synthetic_face"),
        ({"nsfw_score": 0.90}, "inappropriate_content"),
    ],
)
def test_rejection_rules(changes, reason):
    result = decide(measurements(**changes), Settings(), VERSIONS)

    assert result.decision == "rejected"
    assert reason in result.reasons


def test_safe_clear_single_face_is_approved():
    result = decide(measurements(), Settings(), VERSIONS)

    assert result.decision == "approved"
    assert result.reasons == []


def test_medium_nsfw_is_manual_review():
    result = decide(measurements(nsfw_score=0.70), Settings(), VERSIONS)

    assert result.decision == "manual_review"
    assert result.reasons == ["uncertain_content"]


@pytest.mark.parametrize(
    ("scenario", "changes", "expected_reason"),
    [
        ("cat_or_dog", {"human_photo_score": 0.05, "prohibited_content_score": 0.91}, "not_real_human"),
        ("anime_or_cartoon", {"human_photo_score": 0.08, "prohibited_content_score": 0.88}, "not_real_human"),
        ("landscape", {"face_count": 0}, "no_face"),
        ("multiple_people", {"face_count": 2}, "multiple_faces"),
        ("doll_or_mannequin", {"human_photo_score": 0.12, "prohibited_content_score": 0.83}, "not_real_human"),
        ("blurred_face", {"blur_score": 10.0}, "face_not_clear"),
        ("partially_covered_face", {"landmark_count": 3, "eyes_detected": False}, "face_not_clear"),
        ("high_confidence_ai_face", {"synthetic_score": 0.97}, "synthetic_face"),
    ],
)
def test_required_rejection_scenarios(_scenario, changes, expected_reason):
    result = decide(measurements(**changes), Settings(), VERSIONS)

    assert result.decision == "rejected"
    assert expected_reason in result.reasons


def test_uncertain_ai_score_does_not_claim_detection():
    result = decide(measurements(synthetic_score=0.60), Settings(), VERSIONS)

    assert result.decision == "approved"
    assert "synthetic_face" not in result.reasons

