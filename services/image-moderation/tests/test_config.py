import pytest
from pydantic import ValidationError

from moderation.config import Settings


def test_brightness_thresholds_must_be_ordered():
    with pytest.raises(ValidationError):
        Settings(min_brightness=200, max_brightness=100)


def test_thresholds_are_bounded():
    with pytest.raises(ValidationError):
        Settings(synthetic_reject_threshold=1.1)


def test_nsfw_thresholds_must_be_ordered():
    with pytest.raises(ValidationError):
        Settings(nsfw_manual_review_threshold=0.9, nsfw_reject_threshold=0.8)
