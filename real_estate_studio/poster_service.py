from __future__ import annotations

import io
import os
import uuid
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .comfyui_client import ComfyUIClient
from .workflow import build_poster_workflow


class PosterValidationError(ValueError):
    """ورودی پوستر ناقص یا نامعتبر است."""


def _rtl(value: str) -> str:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(value))
    except ImportError:
        return value


class RealEstatePosterService:
    """تولید پس‌زمینه با ComfyUI و ترکیب پوستر با Pillow."""

    def __init__(self, client: ComfyUIClient | None = None, output_dir: str | Path | None = None) -> None:
        self.client = client or ComfyUIClient()
        self.output_dir = Path(output_dir or os.getenv("REAL_ESTATE_OUTPUT_DIR", "data/real_estate_studio"))
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def validate(self, data: dict[str, Any]) -> dict[str, str]:
        required = ("property_type", "location", "headline")
        normalized = {key: str(data.get(key, "")).strip() for key in required}
        if any(not normalized[key] for key in required):
            raise PosterValidationError("نوع ملک، محدوده و عنوان آگهی الزامی هستند.")
        for key in ("details", "price", "brand"):
            normalized[key] = str(data.get(key, "")).strip()
        normalized["brand"] = normalized["brand"] or "۲۴ ملک"
        for key, value in normalized.items():
            if len(value) > 180:
                raise PosterValidationError(f"طول فیلد {key} بیش از حد مجاز است.")
        return normalized

    def generate(self, data: dict[str, Any]) -> dict[str, Any]:
        details = self.validate(data)
        positive = (
            "Professional high-end real estate advertising photograph, "
            f"{details['property_type']} interior architecture, elegant contemporary Iranian home, "
            "realistic architectural photography, premium natural daylight, balanced composition, "
            "subtle turquoise accents, uncluttered lower area reserved for typography, "
            "photorealistic, detailed materials, vertical portrait composition"
        )
        negative = "text, letters, watermark, logo, people, distorted architecture, warped windows, extra doors, low quality, cartoon, blurry"
        prompt_id = self.client.queue_prompt(build_poster_workflow(positive, negative))
        image_bytes, _ = self.client.wait_for_image(prompt_id)
        filename = f"poster-{uuid.uuid4().hex[:12]}.jpg"
        self._compose(image_bytes, details, self.output_dir / filename)
        return {"filename": filename, "url": f"/api/real-estate-studio/files/{filename}", "prompt_id": prompt_id, "property": details}

    def _font(self, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        for candidate in (
            os.getenv("REAL_ESTATE_FONT", ""),
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/tahoma.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ):
            if candidate and Path(candidate).is_file():
                try:
                    return ImageFont.truetype(candidate, size=size)
                except OSError:
                    pass
        return ImageFont.load_default()

    def _compose(self, raw: bytes, details: dict[str, str], target: Path) -> None:
        try:
            image = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception as error:
            raise RuntimeError("تصویر خروجی ComfyUI قابل خواندن نیست.") from error
        width, height = 1080, 1350
        scale = max(width / image.width, height / image.height)
        image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
        left, top = (image.width - width) // 2, (image.height - height) // 2
        image = image.crop((left, top, left + width, top + height)).convert("RGBA")
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        draw.rounded_rectangle((38, 815, 1042, 1312), radius=34, fill=(7, 17, 31, 222))
        draw.rounded_rectangle((72, 850, 1008, 858), radius=4, fill=(71, 185, 212, 255))
        right = 980

        def write(text: str, y: int, size: int, color: tuple[int, int, int, int]) -> None:
            draw.text((right, y), _rtl(text), font=self._font(size), fill=color, anchor="ra")

        write(details["headline"], 900, 62, (255, 255, 255, 255))
        write(f"{details['property_type']} | {details['location']}", 1010, 34, (71, 185, 212, 255))
        if details["details"]:
            write(details["details"], 1082, 28, (226, 232, 240, 255))
        if details["price"]:
            write(details["price"], 1150, 34, (255, 255, 255, 255))
        draw.line((72, 1220, 1008, 1220), fill=(255, 255, 255, 65), width=2)
        write(details["brand"], 1240, 34, (255, 255, 255, 255))
        draw.text((78, 1252), "REAL ESTATE", font=self._font(22), fill=(170, 190, 205, 255))
        Image.alpha_composite(image, overlay).convert("RGB").save(target, format="JPEG", quality=94, optimize=True)
