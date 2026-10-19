from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .config import Settings
from .policy import Measurements


@dataclass
class ModelBundle:
    face_detector: object
    content_classifier: object
    authenticity_classifier: object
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
        content_classifier = pipeline(
            "zero-shot-image-classification",
            model=self.settings.content_model_id,
            revision=self.settings.content_model_revision,
            device=-1,
        )
        authenticity_classifier = pipeline(
            "image-classification",
            model=self.settings.authenticity_model_id,
            revision=self.settings.authenticity_model_revision,
            device=-1,
        )
        nsfw_classifier = pipeline(
            "image-classification",
            model=self.settings.nsfw_model_id,
            revision=self.settings.nsfw_model_revision,
            device=-1,
        )
        self.bundle = ModelBundle(
            face_detector=detector,
            content_classifier=content_classifier,
            authenticity_classifier=authenticity_classifier,
            nsfw_classifier=nsfw_classifier,
            versions={
                "face": f"YuNet:{path.name}",
                "content": f"{self.settings.content_model_id}@{self.settings.content_model_revision}",
                "authenticity": (
                    f"{self.settings.authenticity_model_id}"
                    f"@{self.settings.authenticity_model_revision}"
                ),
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
        landmark_count = None
        eyes_detected = None
        face_crop = pil_image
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
                face_crop = Image.fromarray(rgb[y1:y2, x1:x2])

            landmarks = np.asarray(faces[0][4:14], dtype=float).reshape(5, 2)
            in_frame = (
                (landmarks[:, 0] >= 0)
                & (landmarks[:, 0] < width)
                & (landmarks[:, 1] >= 0)
                & (landmarks[:, 1] < height)
                & (landmarks[:, 0] >= x)
                & (landmarks[:, 0] <= x + box_width)
                & (landmarks[:, 1] >= y)
                & (landmarks[:, 1] <= y + box_height)
            )
            landmark_count = int(in_frame.sum())
            eye_distance = float(np.linalg.norm(landmarks[0] - landmarks[1]))
            eyes_detected = bool(
                in_frame[0]
                and in_frame[1]
                and box_width > 0
                and eye_distance / box_width >= self.settings.min_eye_distance_ratio
            )

        labels = {
            "human": "a photograph of a real living human person",
            "animal": "a photograph of an animal",
            "illustration": "a cartoon anime drawing or digital avatar",
            "artificial": "a doll mannequin mask or statue",
            "other": "an object vehicle flower or landscape without a person",
        }
        content_outputs = self.bundle.content_classifier(
            pil_image, candidate_labels=list(labels.values())
        )
        content_scores = {
            _content_key(str(item["label"]), labels): float(item["score"])
            for item in content_outputs
        }
        prohibited_label, prohibited_score = max(
            ((key, content_scores.get(key, 0.0)) for key in labels if key != "human"),
            key=lambda item: item[1],
        )

        authenticity_outputs = self.bundle.authenticity_classifier(face_crop)
        synthetic_score = max(
            (
                float(item["score"])
                for item in authenticity_outputs
                if _is_synthetic_label(str(item["label"]))
            ),
            default=0.0,
        )
        nsfw_score = max(
            (
                float(item["score"])
                for item in self.bundle.nsfw_classifier(pil_image)
                if _is_nsfw_label(str(item["label"]))
            ),
            default=0.0,
        )
        brightness = float(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).mean())
        return Measurements(
            face_count=len(faces),
            face_confidence=confidence,
            face_ratio=ratio,
            face_visible_ratio=visible_ratio,
            landmark_count=landmark_count,
            eyes_detected=eyes_detected,
            blur_score=blur,
            brightness=brightness,
            human_photo_score=content_scores.get("human", 0.0),
            prohibited_content_score=prohibited_score,
            prohibited_content_label=prohibited_label,
            synthetic_score=synthetic_score,
            nsfw_score=nsfw_score,
        )


def _content_key(label: str, labels: dict[str, str]) -> str:
    normalized = label.casefold().strip()
    return next((key for key, value in labels.items() if value.casefold() == normalized), normalized)


def _is_synthetic_label(label: str) -> bool:
    normalized = label.casefold().replace("-", "_").replace(" ", "_")
    return normalized in {
        "fake",
        "synthetic",
        "ai",
        "ai_generated",
        "deepfake",
        "manipulated",
        "label_0",
    }


def _is_nsfw_label(label: str) -> bool:
    normalized = label.casefold().replace("-", "_").replace(" ", "_")
    return normalized in {"nsfw", "porn", "pornography", "unsafe", "explicit"}

