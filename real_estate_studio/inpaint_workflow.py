from __future__ import annotations
import os, random
from typing import Any

def build_inpaint_workflow(image_name: str, mask_name: str, prompt: str, *,
                           negative_prompt: str = "blurry, distorted geometry, extra windows, changed architecture",
                           denoise: float = 0.82, seed: int | None = None) -> dict[str, Any]:
    """Workflow ناحیه‌محور SD1.5؛ ماسک تنها ناحیه مجاز تغییر را تعیین می‌کند."""
    checkpoint = os.getenv("COMFYUI_INPAINT_CHECKPOINT", os.getenv("COMFYUI_CHECKPOINT", "v1-5-pruned-emaonly.safetensors"))
    return {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "10": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "11": {"class_type": "LoadImage", "inputs": {"image": mask_name}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": negative_prompt, "clip": ["4", 1]}},
        "12": {"class_type": "VAEEncodeForInpaint", "inputs": {
            "pixels": ["10", 0], "vae": ["4", 2], "mask": ["11", 1], "grow_mask_by": 6}},
        "3": {"class_type": "KSampler", "inputs": {
            "seed": seed if seed is not None else random.randint(1, 2**31 - 1),
            "steps": 20, "cfg": 6.0, "sampler_name": "dpmpp_2m", "scheduler": "karras",
            "denoise": denoise, "model": ["4", 0], "positive": ["6", 0],
            "negative": ["7", 0], "latent_image": ["12", 0]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "real-estate-inpaint", "images": ["8", 0]}},
    }
