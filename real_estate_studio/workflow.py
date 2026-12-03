from __future__ import annotations

import os
import random
from typing import Any


def build_poster_workflow(
    positive_prompt: str,
    negative_prompt: str = "",
    *,
    width: int = 512,
    height: int = 768,
    steps: int = 20,
    seed: int | None = None,
) -> dict[str, Any]:
    """Workflow استاندارد SD 1.5 با مصرف حافظه مناسب کارت‌های ۶ گیگابایتی."""
    checkpoint = os.getenv("COMFYUI_CHECKPOINT", "v1-5-pruned-emaonly.safetensors")
    return {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": positive_prompt, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": negative_prompt, "clip": ["4", 1]}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "seed": seed if seed is not None else random.randint(1, 2**31 - 1),
                "steps": steps,
                "cfg": 6.5,
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
                "denoise": 1.0,
                "model": ["4", 0],
                "positive": ["6", 0],
                "negative": ["7", 0],
                "latent_image": ["5", 0],
            },
        },
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "real-estate-studio", "images": ["8", 0]}},
    }
