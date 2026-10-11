from typing import Literal

from pydantic import BaseModel, Field


Decision = Literal["approved", "rejected", "manual_review"]


class ModerationResult(BaseModel):
    decision: Decision
    reasons: list[str] = Field(default_factory=list)
    face_count: int | None = None
    face_confidence: float | None = None
    face_ratio: float | None = None
    blur_score: float | None = None
    brightness: float | None = None
    nsfw_score: float | None = None
    model_versions: dict[str, str] = Field(default_factory=dict)


def error_result(reason: str, versions: dict[str, str] | None = None) -> ModerationResult:
    return ModerationResult(
        decision="rejected" if reason != "service_error" else "manual_review",
        reasons=[reason],
        model_versions=versions or {},
    )

