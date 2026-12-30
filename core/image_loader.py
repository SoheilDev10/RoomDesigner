"""توابع مستقل از رابط کاربری برای بارگذاری تصویر."""

from pathlib import Path
from PIL import Image, ImageOps

SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png"}


def load_image(file_path: str | Path) -> Image.Image:
    """تصویر را باز می‌کند، جهت EXIF را اصلاح و در قالب RGB برمی‌گرداند."""
    path = Path(file_path)

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError(
            "فرمت تصویر پشتیبانی نمی‌شود. از JPG، JPEG یا PNG استفاده کنید."
        )

    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source)
        return image.convert("RGB")
