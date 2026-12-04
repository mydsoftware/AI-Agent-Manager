import io
from PIL import Image
from real_estate_studio.photo_editor import PhotoEditValidationError, RealEstatePhotoEditor

def image_bytes(format="PNG", size=(80, 60)):
    buffer = io.BytesIO()
    Image.new("RGB", size, (100, 120, 140)).save(buffer, format=format)
    return buffer.getvalue()

def test_photo_editor_preserves_real_photo_and_returns_metadata(tmp_path):
    editor = RealEstatePhotoEditor(tmp_path)
    result = editor.edit(image_bytes(), {"brightness": "1.1", "contrast": "1.05", "upscale": "2"})
    output = Image.open(tmp_path / result["filename"])
    assert output.size == (160, 120)
    assert result["image_mode"] == "real_photo_enhancement"
    assert result["applied"]["brightness"] == 1.1
    assert "عکس واقعی" in result["disclosure"]

def test_photo_editor_rejects_non_image_and_oversized_input(tmp_path):
    editor = RealEstatePhotoEditor(tmp_path)
    for payload in (b"not an image", b"x" * (editor.MAX_BYTES + 1)):
        try: editor.edit(payload)
        except PhotoEditValidationError: continue
        raise AssertionError("invalid input must be rejected")

def test_photo_editor_rejects_extreme_adjustment(tmp_path):
    editor = RealEstatePhotoEditor(tmp_path)
    try: editor.edit(image_bytes(), {"brightness": "9"})
    except PhotoEditValidationError: pass
    else: raise AssertionError("out-of-range adjustment must be rejected")

def test_photo_edit_api_accepts_upload_and_serves_result(tmp_path):
    from api.http import create_app
    from real_estate_studio.poster_service import RealEstatePosterService
    from real_estate_studio.runtime import RealEstateStudioRuntime
    class FakeClient:
        def health(self): return {"available": True, "base_url": "http://127.0.0.1:8188"}
    service = RealEstatePosterService(client=FakeClient(), output_dir=tmp_path)
    studio = RealEstateStudioRuntime(service=service)
    fake_runtime = type("Manager", (), {
        "agent_team": type("Team", (), {})(), "registry_manager": type("Registry", (), {})(),
        "run": lambda self, request, agent=None: None,
    })()
    app = create_app(runtime=fake_runtime, real_estate_studio=studio)
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.post("/api/real-estate-studio/photos/edit", data={
        "image": (io.BytesIO(image_bytes()), "room.png"),
        "brightness": "1.08", "contrast": "1.04", "upscale": "1",
    }, content_type="multipart/form-data")
    assert response.status_code == 201
    assert client.get(response.get_json()["url"]).status_code == 200
    studio.shutdown()
