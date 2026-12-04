from __future__ import annotations

SCENES = {"living_room":"پذیرایی و نشیمن","bedroom":"اتاق خواب","dining":"فضای غذاخوری","kitchen":"آشپزخانه"}
STYLES = {"modern":"مدرن","minimal":"مینیمال","classic":"کلاسیک","neoclassical":"نئوکلاسیک","luxury":"لوکس"}
TREATMENTS = {"furnish":"چیدمان و مبلمان","wall_color":"رنگ و پوشش دیوار","flooring":"کف‌پوش","lighting":"نورپردازی","materials":"متریال و بافت سطوح"}
NEGATIVE_PROMPT = "changed architecture, moved walls, altered windows, altered doors, new openings, changed ceiling, changed floor plan, distorted perspective, warped furniture, floating objects, duplicate furniture, people, text, watermark, cartoon, illustration, blurry"

def build_staging_prompt(scene: str, style: str, extra: str = "", treatment: str = "furnish") -> str:
    if scene not in SCENES: raise ValueError("نوع فضا معتبر نیست.")
    if style not in STYLES: raise ValueError("سبک دکوراسیون معتبر نیست.")
    if treatment not in TREATMENTS: raise ValueError("نوع تغییر معتبر نیست.")
    detail = extra.strip()
    if len(detail) > 250: raise ValueError("توضیحات تکمیلی حداکثر ۲۵۰ نویسه باشد.")
    additions = {
        "living_room":"sofa, armchairs, coffee table, area rug, curtains, floor lamp, tasteful wall art",
        "bedroom":"bed with elegant headboard, bedside tables, bedding, rug, curtains, warm lamps",
        "dining":"dining table, coordinated chairs, centerpiece, pendant lighting, sideboard",
        "kitchen":"subtle countertop accessories, stools if suitable, tasteful lighting and minimal decor",
    }[scene]
    if treatment == "furnish":
        action = f"Add realistic correctly-scaled {additions} in the selected masked area."
    elif treatment == "wall_color":
        action = "Recolor and refinish only the wall surfaces inside the mask. Apply the requested paint color and realistic wall finish. Do not add furniture."
    elif treatment == "flooring":
        action = "Replace only the floor finish inside the mask with the requested flooring material, realistic plank or tile scale and perspective. Do not change floor height or geometry."
    elif treatment == "lighting":
        action = "Adjust only the lighting elements and illumination inside the mask. Add realistic architectural lighting fixtures and physically plausible light falloff without changing openings or structure."
    else:
        action = "Change only the masked surface material and texture as requested, with realistic scale, reflectance and perspective. Do not alter the underlying geometry."
    suffix = f" Additional requirements: {detail}." if detail else ""
    return (f"Photorealistic real-estate interior edit of {SCENES[scene]}, {STYLES[style]} design. "
        f"{action}{suffix} Match existing camera perspective, lens, geometry, vanishing lines and natural lighting. "
        "Preserve all architecture and every unmasked pixel: walls, ceiling, floor, doors, windows, columns, "
        "openings, built-in fixtures, room dimensions and viewpoint. Only edit the user-painted mask. "
        "Premium real estate interior photography, physically plausible shadows, realistic materials.")
