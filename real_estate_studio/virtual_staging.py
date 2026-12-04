from __future__ import annotations
SCENES = {"living_room":"پذیرایی و نشیمن","bedroom":"اتاق خواب","dining":"فضای غذاخوری","kitchen":"آشپزخانه"}
STYLES = {"modern":"مدرن","minimal":"مینیمال","classic":"کلاسیک","neoclassical":"نئوکلاسیک","luxury":"لوکس"}
def build_staging_prompt(scene: str, style: str, extra: str = "") -> str:
    if scene not in SCENES: raise ValueError("نوع فضا معتبر نیست.")
    if style not in STYLES: raise ValueError("سبک دکوراسیون معتبر نیست.")
    detail = extra.strip()
    if len(detail) > 250: raise ValueError("توضیحات تکمیلی حداکثر ۲۵۰ نویسه باشد.")
    additions = {
        "living_room":"sofa, armchairs, coffee table, area rug, curtains, floor lamp, tasteful wall art",
        "bedroom":"bed with elegant headboard, bedside tables, bedding, rug, curtains, warm lamps",
        "dining":"dining table, coordinated chairs, centerpiece, pendant lighting, sideboard",
        "kitchen":"subtle countertop accessories, stools if suitable, tasteful lighting and minimal decor",
    }[scene]
    suffix = f", {detail}" if detail else ""
    return (f"Photorealistic virtual staging of an empty {SCENES[scene]}, {STYLES[style]} interior design. "
        f"Add realistic correctly-scaled {additions}{suffix}. Match existing camera perspective, geometry, "
        "vanishing lines and natural lighting. Preserve all architecture and every unmasked pixel: walls, "
        "ceiling, floor, doors, windows, columns, openings, built-in fixtures, room dimensions and viewpoint. "
        "Only create furnishings and decor inside the user-painted mask. Premium real estate interior photography, "
        "physically plausible shadows, realistic materials.")
NEGATIVE_PROMPT = "changed architecture, moved walls, altered windows, altered doors, new openings, changed ceiling, changed floor plan, distorted perspective, warped furniture, floating objects, duplicate furniture, people, text, watermark, cartoon, illustration, blurry"
