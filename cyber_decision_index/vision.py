"""Auditable screenshot transport. The original suite and request IDs never change."""

from hashlib import sha256
from io import BytesIO

from PIL import Image

from .suite import image_bytes

POLICIES = ("native", "fit-1568", "fit-4mp-1568")


def policy(config):
    value = config["options"].get("image_policy", "native")
    if value not in POLICIES:
        raise ValueError("Unknown image policy")
    return value


def prepare(directory, key, mode):
    fmt, data = image_bytes(directory / key, key)
    with Image.open(BytesIO(data)) as image:
        original = list(image.size)
        exceeds_limit = max(original) > 4096 or image.width * image.height > 4_000_000
        if (mode == "fit-1568" and max(original) > 1568) or (
            mode == "fit-4mp-1568" and exceeds_limit
        ):
            image.thumbnail((1568, 1568), Image.Resampling.LANCZOS)
            with BytesIO() as buf:
                image.save(buf, format="PNG")
                fmt, data = "png", buf.getvalue()
        return (
            fmt,
            data,
            {
                "policy": mode,
                **({"pillow": Image.__version__} if list(image.size) != original else {}),
                "original_sha256": key,
                "original_size": original,
                "sent_sha256": sha256(data).hexdigest(),
                "sent_size": list(image.size),
            },
        )
