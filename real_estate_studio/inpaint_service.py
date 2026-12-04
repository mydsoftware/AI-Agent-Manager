from __future__ import annotations
import io, uuid
from pathlib import Path
from typing import Any
from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError
from .comfyui_client import ComfyUIClient
from .inpaint_workflow import build_inpaint_workflow
from .virtual_staging import NEGATIVE_PROMPT
from .photo_editor import PhotoEditValidationError

class RealEstateInpaintService:
    """حذف/جایگزینی محدود به ناحیه ماسک‌شده با ComfyUI محلی."""
    MAX_BYTES = 12 * 1024 * 1024
    MAX_SIDE = 512
    def __init__(self, client: ComfyUIClient, output_dir: str | Path) -> None:
        self.client, self.output_dir = client, Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def inpaint(self, payload: dict[str, Any]) -> dict[str, Any]:
        raw, mask_raw = payload.get("image_bytes"), payload.get("mask_bytes")
        if not isinstance(raw, bytes) or not raw or len(raw) > self.MAX_BYTES:
            raise PhotoEditValidationError("عکس ورودی خالی یا بزرگ‌تر از ۱۲ مگابایت است.")
        if not isinstance(mask_raw, bytes) or not mask_raw or len(mask_raw) > self.MAX_BYTES:
            raise PhotoEditValidationError("ماسک معتبر ارسال نشده یا حجم آن بیش از حد مجاز است.")
        prompt = str(payload.get("prompt", "")).strip()
        prompt_limit = 1800 if payload.get("mode") == "virtual_staging" else 500
        if not prompt or len(prompt) > prompt_limit:
            raise PhotoEditValidationError(f"توضیح بازسازی باید بین ۱ تا {prompt_limit} نویسه باشد.")
        try:
            with Image.open(io.BytesIO(raw)) as source:
                if source.format not in {"JPEG", "PNG", "WEBP"}: raise PhotoEditValidationError("فرمت عکس معتبر نیست.")
                image = ImageOps.exif_transpose(source).convert("RGB")
            with Image.open(io.BytesIO(mask_raw)) as source_mask:
                mask_rgba = ImageOps.exif_transpose(source_mask).convert("RGBA")
        except PhotoEditValidationError: raise
        except (UnidentifiedImageError, OSError) as error:
            raise PhotoEditValidationError("عکس یا ماسک قابل خواندن نیست.") from error
        if image.width * image.height > 30_000_000: raise PhotoEditValidationError("ابعاد عکس بیش از حد مجاز است.")
        if mask_rgba.size != image.size: raise PhotoEditValidationError("ابعاد ماسک باید دقیقاً با عکس برابر باشد.")
        painted = mask_rgba.getchannel("A").point(lambda value: 255 if value > 12 else 0)
        if painted.getbbox() is None: raise PhotoEditValidationError("ابتدا با قلم ناحیه موردنظر را مشخص کن.")
        alpha = painted.point(lambda value: 255 - value)
        comfy_mask = Image.new("RGBA", image.size, (255, 255, 255, 255))
        comfy_mask.putalpha(alpha)
        original_size = image.size
        original_image = image.copy()
        composite_mask = painted.filter(ImageFilter.GaussianBlur(radius=max(2, round(min(image.size) * 0.003))))
        scale = min(1.0, self.MAX_SIDE / max(image.size))
        if scale < 1:
            target = (max(64, int(image.width * scale) // 8 * 8), max(64, int(image.height * scale) // 8 * 8))
            image = image.resize(target, Image.Resampling.LANCZOS)
            comfy_mask = comfy_mask.resize(target, Image.Resampling.NEAREST)
        image_buffer, mask_buffer = io.BytesIO(), io.BytesIO()
        image.save(image_buffer, "PNG"); comfy_mask.save(mask_buffer, "PNG")
        image_name = self.client.upload_image(image_buffer.getvalue(), f"property-{uuid.uuid4().hex}.png")
        mask_name = self.client.upload_image(mask_buffer.getvalue(), f"mask-{uuid.uuid4().hex}.png")
        try: denoise = float(payload.get("strength", 0.82))
        except (TypeError, ValueError) as error: raise PhotoEditValidationError("شدت بازسازی معتبر نیست.") from error
        if not 0.45 <= denoise <= 0.95: raise PhotoEditValidationError("شدت بازسازی باید بین ۰٫۴۵ تا ۰٫۹۵ باشد.")
        negative = NEGATIVE_PROMPT if payload.get("mode") == "virtual_staging" else "blurry, distorted geometry, extra windows, changed architecture"
        prompt_id = self.client.queue_prompt(build_inpaint_workflow(image_name, mask_name, prompt, negative_prompt=negative, denoise=denoise))
        result_bytes, _ = self.client.wait_for_image(prompt_id)
        try:
            with Image.open(io.BytesIO(result_bytes)) as result: output = result.convert("RGB")
        except (UnidentifiedImageError, OSError) as error:
            raise RuntimeError("ComfyUI خروجی تصویر معتبری تولید نکرد.") from error
        if output.size != original_size: output = output.resize(original_size, Image.Resampling.LANCZOS)
        output = Image.composite(output, original_image, composite_mask)
        prefix = "staging" if payload.get("mode") == "virtual_staging" else "inpaint"
        filename = f"{prefix}-{uuid.uuid4().hex[:12]}.png"
        output.save(self.output_dir / filename, "PNG", optimize=True)
        return {"filename": filename, "url": f"/api/real-estate-studio/files/{filename}",
                "width": output.width, "height": output.height, "image_mode": "virtual_staging" if prefix == "staging" else "ai_inpaint",
                "label": "دکوراسیون پیشنهادی هوش مصنوعی" if prefix == "staging" else "بازسازی هوش مصنوعی",
                "disclosure": "این تصویر با هوش مصنوعی در ناحیه انتخاب‌شده بازسازی شده است؛ نتیجه را پیش از انتشار بررسی و به‌عنوان ویرایش هوش مصنوعی معرفی کنید.",
                "review_required": True, "processing_max_side": self.MAX_SIDE}
