"""موتور اعمال کاغذدیواری روی دیوار با حفظ رنگ و نقش طرح و نور و سایه دیوار."""

import cv2
import numpy as np

from PIL import Image, ImageOps
from core.mask_utils import normalize_mask


def _to_rgb(image: Image.Image) -> Image.Image:
    """اصلاح چرخش EXIF و تبدیل به RGB؛ بخش‌های شفاف روی سفید قرار می‌گیرند (نه سیاه)."""
    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA") or "transparency" in image.info:
        rgba = image.convert("RGBA")
        white = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(white, rgba).convert("RGB")
    return image.convert("RGB")


def _srgb_to_linear(x: np.ndarray) -> np.ndarray:
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _linear_to_srgb(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def create_wallpaper_pattern(
    wallpaper: Image.Image,
    target_size: tuple[int, int],
    tile_scale: float = 0.35,
    origin: tuple[int, int] = (0, 0),
    mirror: bool = False,
) -> Image.Image:
    """
    تکرار طرح برای پوشاندن تصویر.

    tile_scale: عرض هر تکرار نسبت به عرض تصویر.
    origin: نقطه‌ای که گوشه بالا-چپ یک تکرار کامل از آن شروع می‌شود.
    mirror: برای طرح‌هایی که لبه‌هایشان به هم نمی‌خورد، یکی‌درمیان آینه می‌شوند.
    """
    if not isinstance(wallpaper, Image.Image):
        raise TypeError("طرح کاغذدیواری باید از نوع PIL Image باشد.")
    if not 0 < tile_scale <= 1:
        raise ValueError("مقیاس طرح باید بزرگ‌تر از صفر و حداکثر یک باشد.")

    width, height = target_size
    wallpaper = _to_rgb(wallpaper)

    tile_w = max(1, round(width * tile_scale))
    tile_h = max(1, round(tile_w * wallpaper.height / wallpaper.width))
    tile = np.array(wallpaper.resize((tile_w, tile_h), Image.Resampling.LANCZOS))

    if mirror:
        tile = np.concatenate([tile, tile[:, ::-1]], axis=1)
        tile = np.concatenate([tile, tile[::-1]], axis=0)

    xs = (np.arange(width) - origin[0]) % tile.shape[1]
    ys = (np.arange(height) - origin[1]) % tile.shape[0]
    return Image.fromarray(tile[ys[:, None], xs[None, :]])


def _wall_shading(image_linear: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """نقشه نور و سایه دیوار؛ مقدار ۱ یعنی نور معمول همان دیوار."""
    lum = image_linear @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

    inside = mask > 127
    if not inside.any():
        inside = mask > 0
    reference = max(float(np.median(lum[inside])), 0.02)

    shading = (lum / reference).astype(np.float32)
    # پیکسل‌های بیرون دیوار (مبلمان، قاب و ...) نباید روی سایه اثر بگذارند
    shading[~inside] = 1.0
    # حذف بافت و نویز دیوار قدیمی با حفظ مرز سایه‌ها و کنج‌ها
    shading = cv2.medianBlur(shading, 5)
    shading = cv2.bilateralFilter(shading, d=9, sigmaColor=0.12, sigmaSpace=7)
    return np.clip(shading, 0.2, 1.6)[:, :, None]


def apply_wallpaper(
    image: Image.Image,
    mask: np.ndarray,
    wallpaper: Image.Image,
    strength: float = 1.0,
    tile_scale: float = 0.35,
    mirror: bool = False,
    shading_strength: float = 0.9,
) -> Image.Image:
    """اعمال طرح کاغذدیواری روی ناحیه ماسک‌شده."""
    if not isinstance(image, Image.Image):
        raise TypeError("تصویر اصلی باید از نوع PIL باشد.")
    if not isinstance(wallpaper, Image.Image):
        raise TypeError("تصویر کاغذدیواری معتبر نیست.")
    if not 0 <= strength <= 1:
        raise ValueError("شدت اعمال طرح باید بین صفر و یک باشد.")
    if not 0 <= shading_strength <= 1:
        raise ValueError("شدت سایه باید بین صفر و یک باشد.")

    image_array = np.array(image.convert("RGB"))
    height, width = image_array.shape[:2]
    mask = normalize_mask(mask)

    if mask.shape != (height, width):
        raise ValueError("ابعاد ماسک با تصویر اصلی مطابقت ندارد.")
    if not np.any(mask):
        raise ValueError("ماسک دیوار خالی است.")

    # چیدن طرح از بالای دیوار و متقارن نسبت به وسط آن
    ys, xs = np.nonzero(mask)
    tile_w = max(1, round(width * tile_scale))
    origin = ((int(xs.min()) + int(xs.max()) + 1 - tile_w) // 2, int(ys.min()))

    pattern = np.array(
        create_wallpaper_pattern(wallpaper, (width, height), tile_scale, origin, mirror)
    )

    image_linear = _srgb_to_linear(image_array.astype(np.float32) / 255.0)
    pattern_linear = _srgb_to_linear(pattern.astype(np.float32) / 255.0)

    # رنگ زمینه و نقش‌ها از طرح می‌آید و فقط نور و سایه از دیوار
    shading = 1 + (_wall_shading(image_linear, mask) - 1) * shading_strength
    result = _linear_to_srgb(pattern_linear * shading) * 255.0

    alpha = mask.astype(np.float32) / 255.0
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.8)
    alpha = (alpha * strength)[:, :, None]

    output = image_array * (1 - alpha) + result * alpha
    return Image.fromarray(np.clip(output + 0.5, 0, 255).astype(np.uint8))