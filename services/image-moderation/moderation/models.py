from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .config import Settings
from .policy import Measurements


@dataclass
class ModelBundle:
    face_detector: object
    nsfw_classifier: object
    versions: dict[str, str]


class InferenceEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.bundle: ModelBundle | None = None

    @property
    def ready(self) -> bool:
        return self.bundle is not None

    def load(self) -> None:
        import cv2
        from transformers import pipeline

        path = Path(self.settings.face_model_path)
        if not path.is_file():
            raise FileNotFoundError(f"face model is missing: {path.name}")
        detector = cv2.FaceDetectorYN.create(
            str(path), "", (320, 320), self.settings.face_confidence, 0.3, 5000
        )
        classifier = pipeline(
            "image-classification",
            model=self.settings.nsfw_model_id,
            revision=self.settings.nsfw_model_revision,
            device=-1,
        )
        self.bundle = ModelBundle(
            face_detector=detector,
            nsfw_classifier=classifier,
            versions={
                "face": f"YuNet:{path.name}",
                "nsfw": f"{self.settings.nsfw_model_id}@{self.settings.nsfw_model_revision}",
            },
        )

    def moderate(self, pil_image: Image.Image, rgb: np.ndarray) -> Measurements:
        import cv2

        if self.bundle is None:
            raise RuntimeError("models are not ready")

        height, width = rgb.shape[:2]
        self.bundle.face_detector.setInputSize((width, height))
        _, detections = self.bundle.face_detector.detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        faces = [] if detections is None else detections

        confidence = ratio = visible_ratio = blur = None
        if len(faces) == 1:
            x, y, box_width, box_height = (float(v) for v in faces[0][:4])
            confidence = float(faces[0][-1])
            x1, y1 = max(0, int(x)), max(0, int(y))
            x2, y2 = min(width, int(x + box_width)), min(height, int(y + box_height))
            clipped_area = max(0, x2 - x1) * max(0, y2 - y1)
            box_area = max(1.0, box_width * box_height)
            ratio = clipped_area / float(width * height)
            visible_ratio = clipped_area / box_area
            if clipped_area:
                gray_face = cv2.cvtColor(rgb[y1:y2, x1:x2], cv2.COLOR_RGB2GRAY)
                blur = float(cv2.Laplacian(gray_face, cv2.CV_64F).var())

        outputs = self.bundle.nsfw_classifier(pil_image)
        nsfw_score = max(
            (float(item["score"]) for item in outputs if _is_nsfw_label(str(item["label"]))),
            default=0.0,
        )
        brightness = float(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).mean())
        return Measurements(
            face_count=len(faces),
            face_confidence=confidence,
            face_ratio=ratio,
            face_visible_ratio=visible_ratio,
            blur_score=blur,
            brightness=brightness,
            nsfw_score=nsfw_score,
        )


def _is_nsfw_label(label: str) -> bool:
    normalized = label.casefold().replace("-", "_").replace(" ", "_")
    return normalized in {"nsfw", "porn", "pornography", "unsafe", "explicit"}

