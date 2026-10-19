from dataclasses import dataclass

from .config import Settings
from .schemas import ModerationResult


@dataclass(frozen=True)
class Measurements:
    face_count: int
    face_confidence: float | None
    face_ratio: float | None
    face_visible_ratio: float | None
    landmark_count: int | None
    eyes_detected: bool | None
    blur_score: float | None
    brightness: float
    human_photo_score: float
    prohibited_content_score: float
    prohibited_content_label: str | None
    synthetic_score: float
    nsfw_score: float


def decide(values: Measurements, settings: Settings, versions: dict[str, str]) -> ModerationResult:
    reasons: list[str] = []

    if values.face_count == 0:
        reasons.append("no_face")
    elif values.face_count > 1:
        reasons.append("multiple_faces")
    else:
        if values.face_confidence is None or values.face_confidence < settings.face_confidence:
            reasons.append("low_face_confidence")
        if values.face_ratio is None or values.face_ratio < settings.min_face_ratio:
            reasons.append("face_too_small")
        if values.face_visible_ratio is None or values.face_visible_ratio < settings.min_face_visible_ratio:
            reasons.append("face_not_clear")
        if values.blur_score is None or values.blur_score < settings.min_blur_score:
            reasons.append("face_not_clear")
        if values.landmark_count is None or values.landmark_count < settings.min_landmarks:
            reasons.append("face_not_clear")
        if not values.eyes_detected:
            reasons.append("face_not_clear")

    if values.brightness < settings.min_brightness:
        reasons.append("image_too_dark")
    elif values.brightness > settings.max_brightness:
        reasons.append("image_too_bright")

    if (
        values.human_photo_score < settings.min_human_photo_score
        or values.prohibited_content_score >= settings.prohibited_content_score
    ):
        reasons.append("not_real_human")

    # Authenticity detectors are probabilistic. Only a high-confidence result is
    # rejected; a lower score is never represented as proof of authenticity.
    if values.synthetic_score >= settings.synthetic_reject_threshold:
        reasons.append("synthetic_face")

    if values.nsfw_score >= settings.nsfw_reject_threshold:
        reasons.append("inappropriate_content")
    elif values.nsfw_score >= settings.nsfw_manual_review_threshold:
        reasons.append("uncertain_content")

    reasons = list(dict.fromkeys(reasons))
    decision = "approved"
    if reasons:
        decision = "manual_review" if reasons == ["uncertain_content"] else "rejected"

    return ModerationResult(
        decision=decision,
        reasons=reasons,
        face_count=values.face_count,
        face_confidence=values.face_confidence,
        face_ratio=values.face_ratio,
        blur_score=values.blur_score,
        brightness=values.brightness,
        landmark_count=values.landmark_count,
        eyes_detected=values.eyes_detected,
        human_photo_score=values.human_photo_score,
        prohibited_content_score=values.prohibited_content_score,
        synthetic_score=values.synthetic_score,
        nsfw_score=values.nsfw_score,
        model_versions=versions,
    )

