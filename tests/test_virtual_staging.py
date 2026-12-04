import pytest
from real_estate_studio.virtual_staging import build_staging_prompt, NEGATIVE_PROMPT

@pytest.mark.parametrize("scene", ["living_room", "bedroom", "dining", "kitchen"])
@pytest.mark.parametrize("style", ["modern", "minimal", "classic", "neoclassical", "luxury"])
def test_staging_prompt_supports_all_presets(scene, style):
    prompt = build_staging_prompt(scene, style)
    assert "Preserve all architecture" in prompt
    assert "Only edit the user-painted mask" in prompt
    assert "perspective" in prompt.lower()

def test_staging_prompt_includes_user_details():
    prompt = build_staging_prompt("living_room", "modern", "cream sofa and walnut table")
    assert "cream sofa and walnut table" in prompt

@pytest.mark.parametrize("scene,style,details", [
    ("unknown", "modern", ""), ("living_room", "unknown", ""), ("living_room", "modern", "x" * 251)
])
def test_staging_prompt_rejects_invalid_values(scene, style, details):
    with pytest.raises(ValueError):
        build_staging_prompt(scene, style, details)

def test_staging_negative_prompt_discourages_architecture_changes():
    assert "changed architecture" in NEGATIVE_PROMPT
    assert "altered windows" in NEGATIVE_PROMPT

@pytest.mark.parametrize("treatment,expected", [
    ("furnish", "sofa"), ("wall_color", "Recolor"),
    ("flooring", "floor finish"), ("lighting", "lighting elements"),
    ("materials", "surface material"),
])
def test_staging_surface_treatments(treatment, expected):
    prompt = build_staging_prompt("living_room", "modern", "warm beige", treatment)
    assert expected.lower() in prompt.lower()
    assert "Only edit the user-painted mask" in prompt

def test_staging_rejects_unknown_treatment():
    with pytest.raises(ValueError):
        build_staging_prompt("living_room", "modern", "", "unknown")
