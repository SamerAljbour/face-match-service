from dataclasses import dataclass

from .config import Settings
from .schemas import ModerationResult


@dataclass(frozen=True)
class Measurements:
    face_count: int
    face_confidence: float | None
    face_ratio: float | None
    face_visible_ratio: float | None
    blur_score: float | None
    brightness: float
    nsfw_score: float


def decide(values: Measurements, settings: Settings, versions: dict[str, str]) -> ModerationResult:
    reasons: list[str] = []

    if values.face_count == 0:
        reasons.append("no_face")
    elif values.face_count > 1:
        reasons.append("multiple_faces")
    else:
        if values.face_ratio is None or values.face_ratio < settings.min_face_ratio:
            reasons.append("face_too_small")
        if values.face_visible_ratio is None or values.face_visible_ratio < settings.min_face_visible_ratio:
            reasons.append("face_not_clear")
        if values.blur_score is None or values.blur_score < settings.min_blur_score:
            reasons.append("face_not_clear")

    if values.brightness < settings.min_brightness:
        reasons.append("image_too_dark")
    elif values.brightness > settings.max_brightness:
        reasons.append("image_too_bright")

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
        nsfw_score=values.nsfw_score,
        model_versions=versions,
    )

