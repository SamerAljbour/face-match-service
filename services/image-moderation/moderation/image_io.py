import io
import warnings

import numpy as np
from PIL import Image, UnidentifiedImageError


class InvalidImage(ValueError):
    pass


class UnsupportedImage(ValueError):
    pass


def decode_image(
    data: bytes, max_pixels: int, min_width: int = 1, min_height: int = 1
) -> tuple[Image.Image, np.ndarray]:
    """Decode without trusting the filename/MIME type and normalize to RGB."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as source:
                if source.format not in {"JPEG", "PNG"}:
                    raise UnsupportedImage("only JPEG and PNG are accepted")
                if source.width < min_width or source.height < min_height:
                    raise InvalidImage("image dimensions are below the configured minimum")
                if source.width * source.height > max_pixels:
                    raise InvalidImage("image exceeds the configured pixel limit")
                source.verify()
            with Image.open(io.BytesIO(data)) as source:
                rgb = source.convert("RGB")
                rgb.load()
    except UnsupportedImage:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning, OSError, ValueError) as exc:
        raise InvalidImage("image cannot be decoded safely") from exc
    return rgb, np.asarray(rgb)

