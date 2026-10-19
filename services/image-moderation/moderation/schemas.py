from typing import Literal

from pydantic import BaseModel, Field


Decision = Literal["approved", "rejected", "manual_review"]


class ModerationResult(BaseModel):
    decision: Decision
    reasons: list[str] = Field(default_factory=list)
    face_count: int | None = None
    face_confidence: float | None = None
    face_ratio: float | None = None
    landmark_count: int | None = None
    eyes_detected: bool | None = None
    blur_score: float | None = None
    brightness: float | None = None
    human_photo_score: float | None = None
    prohibited_content_score: float | None = None
    synthetic_score: float | None = None
    nsfw_score: float | None = None
    model_versions: dict[str, str] = Field(default_factory=dict)


def error_result(reason: str, versions: dict[str, str] | None = None) -> ModerationResult:
    return ModerationResult(
        decision="rejected",
        reasons=[reason],
        model_versions=versions or {},
    )

