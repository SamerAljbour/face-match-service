import os

import pytest

from moderation.config import Settings
from moderation.models import InferenceEngine


@pytest.mark.skipif(
    os.environ.get("RUN_MODEL_SMOKE_TEST") != "1",
    reason="set RUN_MODEL_SMOKE_TEST=1 after downloading the pinned models",
)
def test_real_models_load():
    engine = InferenceEngine(Settings())
    engine.load()

    assert engine.ready

