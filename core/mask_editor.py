"""ابزارهای اصلاح دستی ماسک دیوار."""

import cv2
import numpy as np

from core.mask_utils import normalize_mask


def apply_brush(
    mask: np.ndarray,
    x: int,
    y: int,
    radius: int = 10,
    mode: str = "add",
) -> np.ndarray:
    """اضافه یا حذف کردن بخشی از ماسک با قلم."""

    if radius < 1:
        raise ValueError("اندازه قلم باید حداقل ۱ باشد.")

    if mode not in {"add", "erase"}:
        raise ValueError("حالت قلم باید add یا erase باشد.")

    result = normalize_mask(mask).copy()

    height, width = result.shape

    if not (0 <= x < width and 0 <= y < height):
        return result

    color = 255 if mode == "add" else 0

    cv2.circle(
        result,
        center=(int(x), int(y)),
        radius=int(radius),
        color=color,
        thickness=-1,
    )

    return result
