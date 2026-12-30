"""موتور تشخیص دیوار با استفاده از مدل SegFormer."""

import numpy as np
import torch
import torch.nn.functional as F

from PIL import Image
from transformers import (
    AutoImageProcessor,
    SegformerForSemanticSegmentation,
)


class WallSegmenter:
    """تشخیص پیکسل‌های متعلق به دیوار در تصاویر داخلی."""

    MODEL_NAME = "nvidia/segformer-b0-finetuned-ade-512-512"

    def __init__(self, model_name: str = MODEL_NAME):
        self.model_name = model_name

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        self.processor = None
        self.model = None
        self.wall_class_id = None

    def _load_model(self):
        """بارگذاری مدل در اولین درخواست تشخیص."""

        if self.model is not None:
            return

        print(f"Loading SegFormer on {self.device}...")

        self.processor = AutoImageProcessor.from_pretrained(self.model_name)

        self.model = SegformerForSemanticSegmentation.from_pretrained(self.model_name)

        self.model.to(self.device)
        self.model.eval()

        # پیدا کردن شناسه کلاس wall بدون حدس زدن شماره آن
        labels = self.model.config.id2label

        for class_id, label in labels.items():
            normalized_label = str(label).strip().lower()

            if normalized_label == "wall":
                self.wall_class_id = int(class_id)
                break

        if self.wall_class_id is None:
            raise RuntimeError("Wall class was not found in the model labels.")

        print(f"Model loaded successfully on {self.device}")
        print(f"Wall class ID: {self.wall_class_id}")

    def segment(self, image: Image.Image) -> np.ndarray:
        """تشخیص دیوار و برگرداندن ماسک صفر و ۲۵۵."""

        if not isinstance(image, Image.Image):
            raise TypeError("Input must be a PIL Image.")

        image = image.convert("RGB")
        width, height = image.size

        self._load_model()

        # تبدیل تصویر به ورودی مناسب مدل
        inputs = self.processor(images=image, return_tensors="pt")

        inputs = {key: value.to(self.device) for key, value in inputs.items()}

        # اجرای مدل بدون محاسبه گرادیان
        with torch.inference_mode():
            outputs = self.model(**inputs)

            logits = outputs.logits

            # تبدیل خروجی مدل به ابعاد تصویر اصلی
            logits = F.interpolate(
                logits, size=(height, width), mode="bilinear", align_corners=False
            )

            # انتخاب کلاس هر پیکسل
            predictions = logits.argmax(dim=1)[0]

        # استخراج پیکسل‌های دیوار
        mask = (predictions == self.wall_class_id).to(torch.uint8) * 255

        return mask.cpu().numpy()
