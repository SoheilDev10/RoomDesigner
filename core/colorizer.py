
"""موتور رنگ‌آمیزی دیوار با حفظ روشنایی و سایه‌ها."""

import re

import cv2
import numpy as np

from PIL import Image

from core.mask_utils import normalize_mask


def hex_to_rgb(color: str) -> tuple:
    """تبدیل رنگ HEX به RGB."""

    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError("فرمت رنگ معتبر نیست. مثال: #3498DB")

    color = color.lstrip("#")

    return tuple(
        int(color[index:index + 2], 16)
        for index in (0, 2, 4)
    )


def colorize_wall(
    image: Image.Image,
    mask: np.ndarray,
    color: str,
    strength: float = 0.75,
) -> Image.Image:
    """
    رنگ‌آمیزی ناحیه انتخاب‌شده با حفظ روشنایی تصویر اصلی.

    strength:
        میزان تأثیر رنگ جدید، بین صفر و یک.
    """

    if not isinstance(image, Image.Image):
        raise TypeError("تصویر ورودی باید از نوع PIL باشد.")

    if not 0 <= strength <= 1:
        raise ValueError("قدرت رنگ باید بین صفر و یک باشد.")

    image = image.convert("RGB")
    image_array = np.array(image)

    mask = normalize_mask(mask)

    if mask.shape != image_array.shape[:2]:
        raise ValueError("ابعاد ماسک با تصویر مطابقت ندارد.")

    # تبدیل تصویر اصلی به فضای رنگی LAB
    lab_image = cv2.cvtColor(
        image_array,
        cv2.COLOR_RGB2LAB,
    ).astype(np.float32)

    # تبدیل رنگ انتخاب‌شده به LAB
    rgb_color = np.uint8([[hex_to_rgb(color)]])

    lab_color = cv2.cvtColor(
        rgb_color,
        cv2.COLOR_RGB2LAB,
    )[0, 0].astype(np.float32)

    # کپی کانال‌های تصویر اصلی
    result_lab = lab_image.copy()

    # حفظ روشنایی و جایگزینی تدریجی مؤلفه‌های رنگی
    result_lab[:, :, 1] = (
        lab_image[:, :, 1] * (1 - strength)
        + lab_color[1] * strength
    )

    result_lab[:, :, 2] = (
        lab_image[:, :, 2] * (1 - strength)
        + lab_color[2] * strength
    )

    # تبدیل مجدد به RGB
    colored_image = cv2.cvtColor(
        np.clip(result_lab, 0, 255).astype(np.uint8),
        cv2.COLOR_LAB2RGB,
    )

    # اعمال رنگ فقط روی محدوده ماسک
    selected = mask > 0

    result = image_array.copy()
    result[selected] = colored_image[selected]

    return Image.fromarray(result)
