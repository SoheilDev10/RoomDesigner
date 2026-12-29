
"""ابزارهای مدیریت ماسک در پردازش تصویر."""

import numpy as np
from PIL import Image


def create_empty_mask(image: Image.Image) -> np.ndarray:
    """ساخت ماسک خالی متناسب با ابعاد تصویر."""

    width, height = image.size

    return np.zeros(
        (height, width),
        dtype=np.uint8
    )


def normalize_mask(mask: np.ndarray) -> np.ndarray:
    """تبدیل ماسک به ساختار استاندارد صفر و ۲۵۵."""

    if mask.ndim == 3:
        mask = np.array(
            Image.fromarray(mask).convert("L")
        )

    if mask.ndim != 2:
        raise ValueError("ساختار ماسک معتبر نیست.")

    return np.where(mask > 0, 255, 0).astype(np.uint8)


def create_mask_overlay(
    image: Image.Image,
    mask: np.ndarray,
    color=(255, 80, 50),
    alpha=0.4
) -> Image.Image:
    """نمایش ماسک رنگی روی تصویر اصلی."""

    mask = normalize_mask(mask)

    image_array = np.array(image.convert("RGB"))

    if mask.shape != image_array.shape[:2]:
        raise ValueError("ابعاد ماسک با تصویر اصلی مطابقت ندارد.")

    overlay = image_array.copy()

    selected_pixels = mask > 0

    color_array = np.array(color, dtype=np.float32)

    overlay[selected_pixels] = (
        image_array[selected_pixels] * (1 - alpha)
        + color_array * alpha
    )

    return Image.fromarray(
        np.clip(overlay, 0, 255).astype(np.uint8)
    )
