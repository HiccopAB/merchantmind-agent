from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

from algorithms.image_ocr import analyze_image_ocr


BLUR_THRESHOLD = 120.0
DARK_THRESHOLD = 70.0
BRIGHT_THRESHOLD = 215.0
LOW_CONTRAST_THRESHOLD = 35.0
TEXT_AREA_PENALTY_THRESHOLD = 0.18


def _read_gray(path: Path) -> np.ndarray:
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError(f"Cannot read image: {path}")
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def analyze_image_quality(path: str | Path) -> dict[str, Any]:
    image_path = Path(path)
    gray = _read_gray(image_path)

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    contrast = float(gray.std())

    issues: list[str] = []
    if blur_score < BLUR_THRESHOLD:
        issues.append("blurry")
    if brightness < DARK_THRESHOLD:
        issues.append("dark")
    elif brightness > BRIGHT_THRESHOLD:
        issues.append("too_bright")
    if contrast < LOW_CONTRAST_THRESHOLD:
        issues.append("low_contrast")

    ocr = analyze_image_ocr(image_path)
    text_status = ocr["text_status"]
    if ocr["too_much_text"]:
        issues.append("too_much_text")

    quality_score = 100.0
    if blur_score < BLUR_THRESHOLD:
        quality_score -= min(35.0, (BLUR_THRESHOLD - blur_score) / BLUR_THRESHOLD * 35.0)
    if brightness < DARK_THRESHOLD:
        quality_score -= min(25.0, (DARK_THRESHOLD - brightness) / DARK_THRESHOLD * 25.0)
    if brightness > BRIGHT_THRESHOLD:
        quality_score -= min(15.0, (brightness - BRIGHT_THRESHOLD) / max(1.0, 255 - BRIGHT_THRESHOLD) * 15.0)
    if contrast < LOW_CONTRAST_THRESHOLD:
        quality_score -= min(25.0, (LOW_CONTRAST_THRESHOLD - contrast) / LOW_CONTRAST_THRESHOLD * 25.0)
    if ocr["ocr_text_area_ratio"] >= TEXT_AREA_PENALTY_THRESHOLD:
        quality_score -= min(
            20.0,
            (ocr["ocr_text_area_ratio"] - TEXT_AREA_PENALTY_THRESHOLD)
            / max(0.01, 1 - TEXT_AREA_PENALTY_THRESHOLD)
            * 20.0,
        )

    width, height = Image.open(image_path).size
    return {
        "filename": image_path.name,
        "width": int(width),
        "height": int(height),
        "blur_score": round(blur_score, 2),
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
        "text_status": text_status,
        "ocr": ocr,
        "issues": issues,
        "quality_score": max(0, min(100, round(quality_score, 2))),
    }


def quality_suggestion(issues: list[str]) -> str:
    if not issues:
        return "保留当前图片，可继续作为主图或详情图使用。"

    suggestions = {
        "blurry": "重新拍摄或替换为更高清的图片",
        "dark": "提高补光，避免图片偏暗",
        "too_bright": "降低曝光，保留商品细节",
        "low_contrast": "增强商品与背景对比",
        "duplicate": "移除重复图，保留信息量最高的一张",
        "text_unknown": "文字占比暂未识别，后续可接 OCR",
        "too_much_text": "减少大面积促销文案，突出商品主体",
    }
    return "；".join(suggestions[issue] for issue in issues if issue in suggestions) or "人工复核图片质量。"
