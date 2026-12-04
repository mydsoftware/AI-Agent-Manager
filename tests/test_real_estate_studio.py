from __future__ import annotations

import io
import time

from PIL import Image

from api.http import create_app
from real_estate_studio.poster_service import PosterValidationError, RealEstatePosterService
from real_estate_studio.runtime import RealEstateStudioRuntime
from real_estate_studio.workflow import build_poster_workflow


class FakeClient:
    def __init__(self):
        self.workflow = None

    def health(self):
        return {"available": True, "base_url": "http://127.0.0.1:8188"}

    def upload_image(self, raw, filename, image_type="input"):
        return filename

    def queue_prompt(self, workflow):
        self.workflow = workflow
        return "fake-prompt"

    def wait_for_image(self, prompt_id):
        buffer = io.BytesIO()
        Image.new("RGB", (512, 768), (90, 110, 125)).save(buffer, format="PNG")
        return buffer.getvalue(), "fake.png"


def make_app(tmp_path):
    fake = FakeClient()
    service = RealEstatePosterService(client=fake, output_dir=tmp_path)
    studio = RealEstateStudioRuntime(service=service)
    fake_runtime = type("Manager", (), {
        "agent_team": type("Team", (), {})(),
        "registry_manager": type("Registry", (), {})(),
        "run": lambda self, request, agent=None: None,
    })()
    app = create_app(runtime=fake_runtime, real_estate_studio=studio)
    app.config["TESTING"] = True
    return app.test_client(), studio, fake


def wait_job(client, job_id):
    for _ in range(100):
        result = client.get(f"/api/real-estate-studio/jobs/{job_id}").get_json()
        if result["status"] in {"completed", "failed"}:
            return result
        time.sleep(0.01)
    raise AssertionError("job did not finish")


def test_workflow_uses_low_vram_sd15_defaults(monkeypatch):
    monkeypatch.setenv("COMFYUI_CHECKPOINT", "local-model.safetensors")
    workflow = build_poster_workflow("luxury apartment")
    assert workflow["4"]["inputs"]["ckpt_name"] == "local-model.safetensors"
    assert workflow["5"]["inputs"] == {"width": 512, "height": 768, "batch_size": 1}
    assert workflow["3"]["inputs"]["steps"] == 20
    assert workflow["3"]["inputs"]["denoise"] == 1.0


def test_poster_validation_requires_core_fields(tmp_path):
    service = RealEstatePosterService(client=FakeClient(), output_dir=tmp_path)
    try:
        service.validate({"property_type": "آپارتمان"})
    except PosterValidationError:
        pass
    else:
        raise AssertionError("missing required poster fields must be rejected")


def test_concept_image_scene_and_style_are_validated_and_used(tmp_path):
    service = RealEstatePosterService(client=FakeClient(), output_dir=tmp_path)
    details = service.validate({
        "property_type": "آپارتمان", "location": "نوفرهنگ", "headline": "آماده تحویل",
        "scene": "kitchen", "style": "luxury",
    })
    positive, negative = service.build_prompts(details)
    assert details["image_mode"] == "conceptual"
    assert "kitchen interior" in positive
    assert "luxury high-end" in positive
    assert "NOT a depiction" in positive
    assert "watermark" in negative


def test_invalid_scene_and_style_are_rejected(tmp_path):
    service = RealEstatePosterService(client=FakeClient(), output_dir=tmp_path)
    base = {"property_type": "آپارتمان", "location": "نوفرهنگ", "headline": "فروش"}
    for payload in ({"scene": "pool"}, {"style": "cyberpunk"}):
        try:
            service.validate({**base, **payload})
        except PosterValidationError:
            continue
        raise AssertionError("unsupported scene/style must be rejected")


def test_poster_job_completes_and_serves_file(tmp_path):
    client, studio, fake = make_app(tmp_path)
    response = client.post("/api/real-estate-studio/posters", json={
        "property_type": "آپارتمان سه‌خوابه", "location": "نوفرهنگ",
        "headline": "آماده تحویل", "details": "خوش‌نقشه و نورگیر",
        "scene": "living_room", "style": "modern",
    })
    assert response.status_code == 202
    job = wait_job(client, response.get_json()["job_id"])
    assert job["status"] == "completed"
    assert job["result"]["image_mode"] == "conceptual"
    assert "عکس واقعی این ملک نیست" in job["result"]["disclosure"]
    image_response = client.get(job["result"]["url"])
    assert image_response.status_code == 200
    assert image_response.data[:2] == b"\xff\xd8"
    assert fake.workflow["9"]["class_type"] == "SaveImage"
    assert "living room interior" in fake.workflow["6"]["inputs"]["text"]
    studio.shutdown()


def test_studio_status_endpoint(tmp_path):
    client, studio, _ = make_app(tmp_path)
    response = client.get("/api/real-estate-studio/status")
    assert response.status_code == 200
    assert response.get_json()["available"] is True
    studio.shutdown()


def test_unknown_job_returns_404(tmp_path):
    client, studio, _ = make_app(tmp_path)
    assert client.get("/api/real-estate-studio/jobs/missing").status_code == 404
    studio.shutdown()


def test_invalid_poster_request_is_rejected_before_job_creation(tmp_path):
    client, studio, _ = make_app(tmp_path)
    response = client.post("/api/real-estate-studio/posters", json={"headline": "test"})
    assert response.status_code == 400
    studio.shutdown()


def test_generate_multiple_concepts_and_finalize_selected_one(tmp_path):
    fake = FakeClient()
    service = RealEstatePosterService(client=fake, output_dir=tmp_path)
    payload = {
        "property_type": "آپارتمان", "location": "نوفرهنگ", "headline": "آماده تحویل",
        "scene": "living_room", "style": "modern",
    }
    result = service.generate_candidates(payload, count=3)
    assert len(result["candidates"]) == 3
    assert len({item["candidate_id"] for item in result["candidates"]}) == 3
    for item in result["candidates"]:
        assert (tmp_path / item["filename"]).is_file()
    selected = result["candidates"][1]["candidate_id"]
    poster = service.finalize_candidate(selected, payload)
    assert poster["selected_candidate"] == selected
    assert (tmp_path / poster["filename"]).is_file()


def test_candidate_count_is_limited(tmp_path):
    service = RealEstatePosterService(client=FakeClient(), output_dir=tmp_path)
    payload = {"property_type": "آپارتمان", "location": "نوفرهنگ", "headline": "فروش"}
    try:
        service.generate_candidates(payload, count=9)
    except PosterValidationError:
        pass
    else:
        raise AssertionError("candidate count must be limited")


def test_finalize_rejects_malformed_candidate_id(tmp_path):
    service = RealEstatePosterService(client=FakeClient(), output_dir=tmp_path)
    payload = {"property_type": "آپارتمان", "location": "نوفرهنگ", "headline": "فروش"}
    try:
        service.finalize_candidate("concept-../../../../", payload)
    except PosterValidationError:
        pass
    else:
        raise AssertionError("malformed candidate id must be rejected")


def test_concept_api_returns_gallery_and_finalizes_selected_image(tmp_path):
    client, studio, _ = make_app(tmp_path)
    payload = {
        "property_type": "آپارتمان", "location": "نوفرهنگ", "headline": "آماده تحویل",
        "scene": "living_room", "style": "modern",
    }
    created = client.post("/api/real-estate-studio/concepts", json={**payload, "count": 3})
    assert created.status_code == 202
    job = wait_job(client, created.get_json()["job_id"])
    assert job["status"] == "completed"
    assert len(job["result"]["candidates"]) == 3
    chosen = job["result"]["candidates"][2]["candidate_id"]
    finalized = client.post("/api/real-estate-studio/posters/from-concept", json={**payload, "candidate_id": chosen})
    assert finalized.status_code == 201
    assert finalized.get_json()["selected_candidate"] == chosen
    studio.shutdown()


def test_virtual_staging_api_returns_labeled_png(tmp_path):
    client, studio, fake = make_app(tmp_path)
    source = io.BytesIO()
    Image.new("RGB", (64, 64), (90, 100, 110)).save(source, "PNG")
    mask = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    from PIL import ImageDraw
    ImageDraw.Draw(mask).rectangle((12, 12, 50, 50), fill=(255, 0, 0, 255))
    mask_bytes = io.BytesIO()
    mask.save(mask_bytes, "PNG")
    response = client.post("/api/real-estate-studio/photos/virtual-staging", data={
        "image": (io.BytesIO(source.getvalue()), "room.png"),
        "mask": (io.BytesIO(mask_bytes.getvalue()), "mask.png"),
        "scene": "living_room", "style": "modern", "treatment": "wall_color",
        "details": "warm beige", "strength": "0.78",
    }, content_type="multipart/form-data")
    assert response.status_code == 202
    job = wait_job(client, response.get_json()["job_id"])
    assert job["status"] == "completed"
    assert job["result"]["image_mode"] == "virtual_staging"
    assert job["result"]["label"] == "دکوراسیون پیشنهادی هوش مصنوعی"
    assert job["result"]["filename"].endswith(".png")
    image_response = client.get(job["result"]["url"])
    assert image_response.status_code == 200
    assert image_response.data[:8] == b"\\x89PNG\\r\\n\\x1a\\n"
    assert "Recolor" in fake.workflow["6"]["inputs"]["text"]
    studio.shutdown()
