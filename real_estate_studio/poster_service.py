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


SCENES = {
    "exterior": "building exterior facade and landscaped entrance",
    "living_room": "elegant living room interior with realistic furniture",
    "kitchen": "modern fully equipped kitchen interior",
    "bedroom": "calm master bedroom interior",
    "bathroom": "premium bathroom interior with stone and ceramic finishes",
}
STYLES = {
    "modern": "contemporary modern architecture, clean lines",
    "luxury": "luxury high-end interior design, premium natural materials",
    "classic": "timeless classic architecture, refined details",
    "minimal": "minimalist architecture, uncluttered composition",
}


def _rtl(value: str) -> str:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(value))
    except ImportError:
        return value


class RealEstatePosterService:
    """تولید طرح‌های مفهومی و ساخت پوستر منتخب با ComfyUI و Pillow."""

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
        normalized["scene"] = str(data.get("scene", "living_room")).strip().lower()
        normalized["style"] = str(data.get("style", "modern")).strip().lower()
        normalized["image_mode"] = "conceptual"
        if normalized["scene"] not in SCENES:
            raise PosterValidationError("نوع فضای انتخاب‌شده معتبر نیست.")
        if normalized["style"] not in STYLES:
            raise PosterValidationError("سبک معماری انتخاب‌شده معتبر نیست.")
        for key, value in normalized.items():
            if len(value) > 180:
                raise PosterValidationError(f"طول فیلد {key} بیش از حد مجاز است.")
        return normalized

    def build_prompts(self, details: dict[str, str], variation: int = 0) -> tuple[str, str]:
        visual_variations = (
            "wide balanced camera angle, warm daylight, neutral beige palette",
            "three-quarter camera angle, soft afternoon light, natural wood accents",
            "architectural editorial composition, cool daylight, stone and muted green accents",
            "eye-level camera, bright morning light, elegant neutral textures",
        )
        positive = (
            "Photorealistic professional architectural photography for a real estate concept poster. "
            "Create a plausible aspirational example, NOT a depiction of a verified existing property. "
            f"{details['property_type']}, {SCENES[details['scene']]}, {STYLES[details['style']]}. "
            f"{visual_variations[variation % len(visual_variations)]}. "
            "Iranian residential architecture, realistic construction proportions, physically plausible "
            "windows and doors, premium natural daylight, detailed materials, vertical portrait composition, "
            "no typography, no watermark."
        )
        negative = (
            "text, letters, watermark, logo, people, distorted architecture, warped windows, "
            "extra doors, impossible geometry, low quality, cartoon, blurry, oversaturated"
        )
        return positive, negative

    def generate_candidates(self, data: dict[str, Any], count: int = 3) -> dict[str, Any]:
        details = self.validate(data)
        if not 2 <= count <= 4:
            raise PosterValidationError("تعداد طرح‌ها باید بین ۲ تا ۴ باشد.")
        candidates = []
        # تولید ترتیبی برای جلوگیری از پر شدن VRAM در GPUهای کم‌حافظه
        for index in range(count):
            positive, negative = self.build_prompts(details, index)
            prompt_id = self.client.queue_prompt(build_poster_workflow(positive, negative))
            image_bytes, _ = self.client.wait_for_image(prompt_id)
            filename = f"concept-{uuid.uuid4().hex[:12]}.jpg"
            self._save_candidate(image_bytes, self.output_dir / filename)
            candidates.append({
                "candidate_id": filename[:-4],
                "filename": filename,
                "url": f"/api/real-estate-studio/files/{filename}",
                "index": index + 1,
            })
        return {
            "candidates": candidates,
            "property": details,
            "image_mode": "conceptual",
            "disclosure": "این طرح‌ها تصاویر مفهومی هوش مصنوعی هستند و عکس واقعی ملک نیستند.",
        }

    def finalize_candidate(self, candidate_id: str, data: dict[str, Any]) -> dict[str, Any]:
        details = self.validate(data)
        if not candidate_id.startswith("concept-") or len(candidate_id) != len("concept-") + 12:
            raise PosterValidationError("شناسه طرح انتخاب‌شده معتبر نیست.")
        source = self.output_dir / f"{candidate_id}.jpg"
        if not source.is_file():
            raise PosterValidationError("فایل طرح انتخاب‌شده پیدا نشد.")
        filename = f"poster-{uuid.uuid4().hex[:12]}.jpg"
        self._compose(source.read_bytes(), details, self.output_dir / filename)
        return {
            "filename": filename,
            "url": f"/api/real-estate-studio/files/{filename}",
            "selected_candidate": candidate_id,
            "property": details,
            "image_mode": "conceptual",
            "disclosure": "تصویر مفهومی تولیدشده با هوش مصنوعی؛ عکس واقعی این ملک نیست.",
        }

    def generate(self, data: dict[str, Any]) -> dict[str, Any]:
        concepts = self.generate_candidates(data, count=2)
        return self.finalize_candidate(concepts["candidates"][0]["candidate_id"], data)

    def _save_candidate(self, raw: bytes, target: Path) -> None:
        try:
            image = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception as error:
            raise RuntimeError("تصویر خروجی ComfyUI قابل خواندن نیست.") from error
        width, height = 768, 1024
        scale = max(width / image.width, height / image.height)
        image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
        left, top = (image.width - width) // 2, (image.height - height) // 2
        image.crop((left, top, left + width, top + height)).save(target, format="JPEG", quality=91, optimize=True)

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
            raise RuntimeError("تصویر خروجی قابل خواندن نیست.") from error
        width, height = 1080, 1350
        scale = max(width / image.width, height / image.height)
        image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
        left, top = (image.width - width) // 2, (image.height - height) // 2
        image = image.crop((left, top, left + width, top + height)).convert("RGBA")
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        draw.rounded_rectangle((38, 815, 1042, 1312), radius=34, fill=(7, 17, 31, 222))
        draw.rounded_rectangle((72, 850, 1008, 858), radius=4, fill=(71, 185, 212, 255))
        draw.rounded_rectangle((650, 48, 1010, 108), radius=18, fill=(7, 17, 31, 205))
        draw.text((980, 63), _rtl("تصویر مفهومی هوش مصنوعی"), font=self._font(25),
                  fill=(255, 255, 255, 255), anchor="ra")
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
