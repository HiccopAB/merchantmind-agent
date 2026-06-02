from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image


TEXT_AREA_THRESHOLD = 0.18
MIN_TEXT_COMPONENT_AREA = 20
MAX_TEXT_COMPONENT_AREA_RATIO = 0.08


def _load_gray(path: Path) -> np.ndarray:
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError(f"Cannot read image: {path}")
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def _preprocess_for_ocr(gray: np.ndarray) -> np.ndarray:
    denoised = cv2.medianBlur(gray, 3)
    return cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        9,
    )


def _estimate_text_area_ratio(binary: np.ndarray) -> float:
    inverted = 255 - binary
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 3))
    connected = cv2.morphologyEx(inverted, cv2.MORPH_CLOSE, kernel, iterations=1)
    contours, _ = cv2.findContours(connected, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    image_area = float(binary.shape[0] * binary.shape[1])
    max_component_area = image_area * MAX_TEXT_COMPONENT_AREA_RATIO
    text_area = 0.0

    for contour in contours:
        x, y, width, height = cv2.boundingRect(contour)
        area = float(width * height)
        if area < MIN_TEXT_COMPONENT_AREA or area > max_component_area:
            continue
        if width < 5 or height < 5:
            continue
        aspect_ratio = width / max(height, 1)
        if 0.15 <= aspect_ratio <= 18:
            text_area += area

    return round(min(1.0, text_area / image_area), 4)


def _compact_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def analyze_image_ocr(path: str | Path) -> dict[str, Any]:
    image_path = Path(path)
    gray = _load_gray(image_path)
    binary = _preprocess_for_ocr(gray)
    text_area_ratio = _estimate_text_area_ratio(binary)

    result: dict[str, Any] = {
        "ocr_available": False,
        "ocr_engine": "text-region-estimator",
        "ocr_text": "",
        "ocr_text_sample": "",
        "ocr_confidence": None,
        "ocr_word_count": 0,
        "ocr_text_area_ratio": text_area_ratio,
        "text_status": "high" if text_area_ratio >= TEXT_AREA_THRESHOLD else "low",
        "too_much_text": text_area_ratio >= TEXT_AREA_THRESHOLD,
    }

    try:
        import pytesseract

        data = pytesseract.image_to_data(
            Image.open(image_path),
            lang="eng+chi_sim",
            output_type=pytesseract.Output.DICT,
            config="--psm 6",
        )
    except Exception as exc:
        result["ocr_error"] = str(exc)
        return result

    texts: list[str] = []
    confidences: list[float] = []
    text_box_area = 0.0
    image_area = float(gray.shape[0] * gray.shape[1])

    for index, raw_text in enumerate(data.get("text", [])):
        text = _compact_text(str(raw_text))
        if not text:
            continue
        try:
            confidence = float(data["conf"][index])
        except (KeyError, TypeError, ValueError):
            confidence = -1.0
        if confidence >= 0:
            confidences.append(confidence)
        texts.append(text)
        try:
            text_box_area += float(data["width"][index]) * float(data["height"][index])
        except (KeyError, TypeError, ValueError):
            pass

    ocr_text = _compact_text(" ".join(texts))
    if text_box_area > 0:
        text_area_ratio = round(min(1.0, text_box_area / image_area), 4)

    result.update(
        {
            "ocr_available": True,
            "ocr_engine": "tesseract",
            "ocr_text": ocr_text,
            "ocr_text_sample": ocr_text[:120],
            "ocr_confidence": round(sum(confidences) / len(confidences), 2) if confidences else None,
            "ocr_word_count": len(texts),
            "ocr_text_area_ratio": text_area_ratio,
            "text_status": "high" if text_area_ratio >= TEXT_AREA_THRESHOLD else "low",
            "too_much_text": text_area_ratio >= TEXT_AREA_THRESHOLD,
        }
    )
    return result
