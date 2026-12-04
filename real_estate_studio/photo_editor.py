from __future__ import annotations
import io, uuid
from pathlib import Path
from typing import Any
from PIL import Image, ImageEnhance, ImageOps, UnidentifiedImageError

class PhotoEditValidationError(ValueError):
    """ورودی ویرایش عکس ملک نامعتبر است."""

class RealEstatePhotoEditor:
    """ویرایش محافظه‌کارانه عکس واقعی؛ بدون بازسازی یا تغییر هندسه ملک."""
    MAX_BYTES = 12 * 1024 * 1024
    MAX_PIXELS = 30_000_000

    def __init__(self, output_dir: str | Path) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _number(settings: dict[str, Any], key: str, default: float, low: float, high: float) -> float:
        try:
            value = float(settings.get(key, default))
        except (TypeError, ValueError) as error:
            raise PhotoEditValidationError(f"مقدار {key} معتبر نیست.") from error
        if not low <= value <= high:
            raise PhotoEditValidationError(f"مقدار {key} باید بین {low} و {high} باشد.")
        return value

    def edit(self, raw: bytes, settings: dict[str, Any] | None = None) -> dict[str, Any]:
        settings = settings or {}
        if not raw:
            raise PhotoEditValidationError("فایل تصویر ارسال نشده است.")
        if len(raw) > self.MAX_BYTES:
            raise PhotoEditValidationError("حجم عکس نباید بیشتر از ۱۲ مگابایت باشد.")
        try:
            with Image.open(io.BytesIO(raw)) as opened:
                if opened.format not in {"JPEG", "PNG", "WEBP"}:
                    raise PhotoEditValidationError("فرمت مجاز عکس JPG، PNG یا WebP است.")
                if opened.width * opened.height > self.MAX_PIXELS:
                    raise PhotoEditValidationError("ابعاد تصویر بیش از حد مجاز است.")
                image = ImageOps.exif_transpose(opened).convert("RGB")
        except PhotoEditValidationError:
            raise
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
            raise PhotoEditValidationError("فایل ارسالی یک تصویر معتبر نیست.") from error

        brightness = self._number(settings, "brightness", 1.0, 0.7, 1.35)
        contrast = self._number(settings, "contrast", 1.0, 0.7, 1.35)
        color = self._number(settings, "color", 1.0, 0.0, 1.3)
        sharpness = self._number(settings, "sharpness", 1.0, 0.7, 1.8)
        upscale = str(settings.get("upscale", "1")).strip()
        if upscale not in {"1", "2"}:
            raise PhotoEditValidationError("ضریب افزایش ابعاد فقط ۱ یا ۲ است.")
        image = ImageEnhance.Brightness(image).enhance(brightness)
        image = ImageEnhance.Contrast(image).enhance(contrast)
        image = ImageEnhance.Color(image).enhance(color)
        image = ImageEnhance.Sharpness(image).enhance(sharpness)
        if upscale == "2":
            image = image.resize((image.width * 2, image.height * 2), Image.Resampling.LANCZOS)
        filename = f"edited-{uuid.uuid4().hex[:12]}.jpg"
        image.save(self.output_dir / filename, "JPEG", quality=94, optimize=True, progressive=True)
        return {
            "filename": filename, "url": f"/api/real-estate-studio/files/{filename}",
            "width": image.width, "height": image.height, "format": "JPEG",
            "image_mode": "real_photo_enhancement",
            "disclosure": "عکس واقعی ورودی حفظ شده؛ فقط نور، رنگ، وضوح و اندازه طبق تنظیمات اصلاح شده است.",
            "applied": {"brightness": brightness, "contrast": contrast, "color": color,
                        "sharpness": sharpness, "upscale": int(upscale)},
        }
