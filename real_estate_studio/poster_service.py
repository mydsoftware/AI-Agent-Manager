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
    """تولید پس‌زمینه با ComfyUI و طراحی پوستر نهایی با Pillow."""

    def __init__(
        self,
        client: ComfyUIClient | None = None,
        output_dir: str | Path | None = None,
    ) -> None:
        self.client = client or ComfyUIClient()
        self.output_dir = Path(output_dir or os.getenv("REAL_ESTATE_OUTPUT_DIR", "data/real_estate_studio"))
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def validate(self, data: dict[str, Any]) -> dict[str, str]:
        fields = ("property_type", "location", "headline")
        normalized = {key: str(data.get(key, "")).strip() for key in fields}
        missing = [key for key, value in normalized.items() if not value]
        if missing:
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
        prompt = (
            "Professional high-end real estate advertising photograph, "
            f"{details['property_type']} interior architecture, elegant contemporary Iranian home, "
            "realistic architectural photography, premium natural daylight, balanced composition, "
            "subtle turquoise accents, uncluttered lower area reserved for typography, "
            "photorealistic, detailed materials, vertical portrait composition"
        )
        negative = (
            "text, letters, watermark, logo, people, distorted architecture, warped windows, "
            "extra doors, low quality, oversaturated, cartoon, illustration, blurry"
        )
        prompt_id = self.client.queue_prompt(build_poster_workflow(prompt, negative))
        image_bytes, _ = self.client.wait_for_image(prompt_id)
        filename = f"poster-{uuid.uuid4().hex[:12]}.jpg"
        self._compose(image_bytes, details, self.output_dir / filename)
        return {
            "filename": filename,
            "url": f"/api/real-estate-studio/files/{filename}",
            "prompt_id": prompt_id,
            "property": details,
        }

    def _font(self, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        candidates = [
            os.getenv("REAL_ESTATE_FONT", ""),
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/tahoma.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).is_file():
                try:
                    return ImageFont.truetype(candidate, size=size)
                except OSError:
                    continue
        return ImageFont.load_default()

    def _compose(self, raw: bytes, details: dict[str, str], target: Path) -> None:
        try:
            image = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception as error:
            raise RuntimeError("تصویر خروجی ComfyUI قابل خواندن نیست.") from error

        width, height = 1080, 1350
        scale = max(width / image.width, height / image.height)
        image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
        left = (image.width - width) // 2
        top = (image.height - height) // 2
        image = image.crop((left, top, left + width, top + height)).convert("RGBA")

        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        draw.rounded_rectangle((38, 815, 1042, 1312), radius=34, fill=(7, 17, 31, 222))
        draw.rounded_rectangle((72, 850, 1008, 858), radius=4, fill=(71, 185, 212, 255))

        title_font = self._font(62)
        body_font = self._font(34)
        small_font = self._font(28)
        x_right = 980

        def write_rtl(text: str, y: int, font: Any, fill: tuple[int, int, int, int]) -> None:
            draw.text((x_right, y), _rtl(text), font=font, fill=fill, anchor="ra")

        write_rtl(details["headline"], 900, title_font, (255, 255, 255, 255))
        write_rtl(f"{details['property_type']} | {details['location']}", 1010, body_font, (71, 185, 212, 255))
        if details["details"]:
            write_rtl(details["details"], 1082, small_font, (226, 232, 240, 255))
        if details["price"]:
            write_rtl(details["price"], 1150, body_font, (255, 255, 255, 255))
        draw.line((72, 1220, 1008, 1220), fill=(255, 255, 255, 65), width=2)
        write_rtl(details["brand"], 1240, body_font, (255, 255, 255, 255))
        draw.text((78, 1252), "REAL ESTATE", font=self._font(22), fill=(170, 190, 205, 255))
        image = Image.alpha_composite(image, overlay).convert("RGB")
        image.save(target, format="JPEG", quality=94, optimize=True)
