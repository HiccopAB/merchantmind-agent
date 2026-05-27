from __future__ import annotations

from pathlib import Path
from typing import Any

import imagehash
from PIL import Image


DEFAULT_DUPLICATE_THRESHOLD = 6


def phash_image(path: str | Path) -> str:
    with Image.open(path) as image:
        return str(imagehash.phash(image))


def detect_duplicates(
    image_paths: list[str | Path],
    threshold: int = DEFAULT_DUPLICATE_THRESHOLD,
) -> dict[str, dict[str, Any]]:
    hashes: dict[str, imagehash.ImageHash] = {}
    for path in image_paths:
        image_path = Path(path)
        with Image.open(image_path) as image:
            hashes[image_path.name] = imagehash.phash(image)

    result: dict[str, dict[str, Any]] = {
        filename: {"is_duplicate": False, "duplicate_of": None, "distance": None, "phash": str(hash_value)}
        for filename, hash_value in hashes.items()
    }

    filenames = list(hashes.keys())
    for index, filename in enumerate(filenames):
        if result[filename]["is_duplicate"]:
            continue
        for other in filenames[index + 1 :]:
            distance = hashes[filename] - hashes[other]
            if distance <= threshold:
                result[other] = {
                    "is_duplicate": True,
                    "duplicate_of": filename,
                    "distance": int(distance),
                    "phash": str(hashes[other]),
                }
    return result

