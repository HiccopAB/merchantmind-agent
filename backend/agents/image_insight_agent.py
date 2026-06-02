from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from fastapi import UploadFile
from PIL import Image, ImageDraw, ImageFilter

from algorithms.image_duplicate import detect_duplicates
from algorithms.image_quality import analyze_image_quality, quality_suggestion


BASE_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BASE_DIR / "data" / "uploads" / "images"
DEMO_IMAGE_DIR = BASE_DIR / "data" / "demo" / "images"
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def _safe_filename(filename: str) -> str:
    keep = [char if char.isalnum() or char in {"-", "_", "."} else "_" for char in filename]
    cleaned = "".join(keep).strip("._")
    return cleaned or "uploaded_image.png"


def _image_paths() -> list[Path]:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    paths = [
        path
        for path in UPLOAD_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]
    if paths:
        return sorted(paths)
    return _ensure_demo_images()


def _ensure_demo_images() -> list[Path]:
    DEMO_IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    normal = DEMO_IMAGE_DIR / "img_001_normal.jpg"
    dark = DEMO_IMAGE_DIR / "img_002_dark.jpg"
    blurry = DEMO_IMAGE_DIR / "img_003_blurry.jpg"
    duplicate = DEMO_IMAGE_DIR / "img_004_duplicate.jpg"

    if not normal.exists():
        image = Image.new("RGB", (720, 540), (238, 243, 246))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((130, 110, 590, 420), radius=28, fill=(32, 116, 104))
        draw.rectangle((220, 190, 500, 330), fill=(245, 248, 250))
        draw.text((250, 245), "Demo Product", fill=(16, 24, 39))
        image.save(normal, quality=92)
    if not dark.exists():
        image = Image.new("RGB", (720, 540), (32, 34, 38))
        draw = ImageDraw.Draw(image)
        draw.rectangle((180, 150, 540, 380), fill=(48, 55, 60))
        draw.text((245, 250), "Dark Product", fill=(92, 98, 105))
        image.save(dark, quality=90)
    if not blurry.exists():
        Image.open(normal).filter(ImageFilter.GaussianBlur(radius=6)).save(blurry, quality=90)
    if not duplicate.exists():
        shutil.copyfile(normal, duplicate)

    return [normal, dark, blurry, duplicate]


async def save_uploaded_images(files: list[UploadFile]) -> dict[str, Any]:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    skipped: list[str] = []
    for file in files:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS:
            skipped.append(file.filename or "unknown")
            continue
        filename = _safe_filename(file.filename or "uploaded_image.png")
        target = UPLOAD_DIR / filename
        counter = 1
        while target.exists():
            target = UPLOAD_DIR / f"{target.stem}_{counter}{target.suffix}"
            counter += 1
        content = await file.read()
        target.write_bytes(content)
        saved.append(target.name)
    return {"saved": saved, "skipped": skipped, "count": len(saved)}


def image_analysis() -> list[dict[str, Any]]:
    paths = _image_paths()
    duplicate_map = detect_duplicates(paths) if paths else {}
    rows: list[dict[str, Any]] = []

    for index, path in enumerate(paths, start=1):
        quality = analyze_image_quality(path)
        duplicate = duplicate_map.get(path.name, {})
        issues = list(quality["issues"])
        if duplicate.get("is_duplicate"):
            issues.append("duplicate")
        if quality["text_status"] == "unknown":
            text_issue = "文字占比：unknown"
        else:
            text_issue = f"文字占比：{quality['text_status']}"

        issue_label = "正常" if not issues else " / ".join(
            {
                "blurry": "模糊",
                "dark": "偏暗",
                "too_bright": "过曝",
                "low_contrast": "低对比度",
                "duplicate": "重复图片",
                "too_much_text": "文字过多",
            }.get(issue, issue)
            for issue in issues
        )
        if text_issue:
            issue_label = f"{issue_label}；{text_issue}"

        source = "uploaded" if path.is_relative_to(UPLOAD_DIR) else "demo"
        image_url = (
            f"/static/upload-images/{path.name}"
            if source == "uploaded"
            else f"/static/demo-images/{path.name}"
        )

        rows.append(
            {
                "id": f"image-{index:03d}",
                "image": path.name,
                "image_url": image_url,
                "product": path.stem.replace("_", " ").replace("-", " ").title(),
                "quality_score": float(quality["quality_score"]),
                "issue": issue_label,
                "issues": issues,
                "suggested_action": quality_suggestion(issues),
                "suggestion": quality_suggestion(issues),
                "metrics": {
                    "blur_score": quality["blur_score"],
                    "brightness": quality["brightness"],
                    "contrast": quality["contrast"],
                    "width": quality["width"],
                    "height": quality["height"],
                    "phash": duplicate.get("phash"),
                    "duplicate_of": duplicate.get("duplicate_of"),
                    "duplicate_distance": duplicate.get("distance"),
                    "text_status": quality["text_status"],
                    "ocr_available": quality["ocr"]["ocr_available"],
                    "ocr_engine": quality["ocr"]["ocr_engine"],
                    "ocr_text_area_ratio": quality["ocr"]["ocr_text_area_ratio"],
                    "ocr_word_count": quality["ocr"]["ocr_word_count"],
                    "ocr_confidence": quality["ocr"]["ocr_confidence"],
                    "ocr_text_sample": quality["ocr"]["ocr_text_sample"],
                    "ocr_error": quality["ocr"].get("ocr_error"),
                },
                "source": source,
            }
        )
    return rows
