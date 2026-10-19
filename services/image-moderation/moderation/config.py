from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MODERATION_", env_file=".env", extra="ignore")

    max_file_bytes: int = Field(default=5 * 1024 * 1024, ge=1)
    max_image_pixels: int = Field(default=25_000_000, ge=1)
    min_image_width: int = Field(default=320, ge=1)
    min_image_height: int = Field(default=320, ge=1)
    concurrency: int = Field(default=1, ge=1, le=32)
    api_key: str = ""

    face_model_path: Path = Path("models/face_detection_yunet_2023mar.onnx")
    face_confidence: float = Field(default=0.90, ge=0, le=1)
    min_face_ratio: float = Field(default=0.08, ge=0, le=1)
    min_face_visible_ratio: float = Field(default=0.90, ge=0, le=1)
    min_landmarks: int = Field(default=5, ge=5, le=5)
    min_eye_distance_ratio: float = Field(default=0.18, ge=0, le=1)
    min_blur_score: float = Field(default=80.0, ge=0)
    min_brightness: float = Field(default=35.0, ge=0, le=255)
    max_brightness: float = Field(default=225.0, ge=0, le=255)

    content_model_id: str = "openai/clip-vit-base-patch32"
    content_model_revision: str = "3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268"
    min_human_photo_score: float = Field(default=0.55, ge=0, le=1)
    prohibited_content_score: float = Field(default=0.45, ge=0, le=1)

    authenticity_model_id: str = "desireemcv/vit-face-real-vs-fake"
    authenticity_model_revision: str = "7666fd9"
    synthetic_reject_threshold: float = Field(default=0.90, ge=0, le=1)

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

