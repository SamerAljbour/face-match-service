from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MODERATION_", env_file=".env", extra="ignore")

    max_file_bytes: int = Field(default=5 * 1024 * 1024, ge=1)
    max_image_pixels: int = Field(default=25_000_000, ge=1)
    concurrency: int = Field(default=1, ge=1, le=32)

    face_model_path: Path = Path("models/face_detection_yunet_2023mar.onnx")
    face_confidence: float = Field(default=0.90, ge=0, le=1)
    min_face_ratio: float = Field(default=0.08, ge=0, le=1)
    min_face_visible_ratio: float = Field(default=0.90, ge=0, le=1)
    min_blur_score: float = Field(default=80.0, ge=0)
    min_brightness: float = Field(default=35.0, ge=0, le=255)
    max_brightness: float = Field(default=225.0, ge=0, le=255)

    nsfw_model_id: str = "Falconsai/nsfw_image_detection"
    nsfw_model_revision: str = "93173218e15260d257912a3357b1ea34cdda5b68"
    nsfw_manual_review_threshold: float = Field(default=0.50, ge=0, le=1)
    nsfw_reject_threshold: float = Field(default=0.85, ge=0, le=1)

    @model_validator(mode="after")
    def validate_threshold_order(self):
        if self.min_brightness >= self.max_brightness:
            raise ValueError("minimum brightness must be below maximum brightness")
        if self.nsfw_manual_review_threshold >= self.nsfw_reject_threshold:
            raise ValueError("NSFW manual-review threshold must be below reject threshold")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

