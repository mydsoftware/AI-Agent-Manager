from __future__ import annotations
from pathlib import Path
from flask import Blueprint, jsonify, request, send_from_directory
from real_estate_studio.photo_editor import PhotoEditValidationError, RealEstatePhotoEditor
from real_estate_studio.poster_service import PosterValidationError
from real_estate_studio.runtime import RealEstateStudioRuntime
from real_estate_studio.virtual_staging import build_staging_prompt

def create_real_estate_studio_blueprint(runtime: RealEstateStudioRuntime | None = None) -> Blueprint:
    studio = runtime or RealEstateStudioRuntime()
    photo_editor = RealEstatePhotoEditor(studio.service.output_dir)
    api = Blueprint("real_estate_studio", __name__, url_prefix="/api/real-estate-studio")
    @api.get("/status")
    def status():
        return jsonify({"service": "real-estate-studio", **studio.health()})
    @api.post("/concepts")
    def create_concepts():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict): return jsonify({"error": "بدنه درخواست باید JSON باشد."}), 400
        try:
            count = int(payload.pop("count", 3))
            return jsonify(studio.create_concepts(payload, count=count)), 202
        except (PosterValidationError, ValueError) as error:
            return jsonify({"error": str(error)}), 400
    @api.post("/posters/from-concept")
    def finalize_concept():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict): return jsonify({"error": "بدنه درخواست باید JSON باشد."}), 400
        candidate_id = str(payload.pop("candidate_id", "")).strip()
        try: return jsonify(studio.finalize_candidate(candidate_id, payload)), 201
        except PosterValidationError as error: return jsonify({"error": str(error)}), 400
    @api.post("/posters")
    def create_poster():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict): return jsonify({"error": "بدنه درخواست باید JSON باشد."}), 400
        try: return jsonify(studio.create_poster(payload)), 202
        except PosterValidationError as error: return jsonify({"error": str(error)}), 400
    @api.post("/photos/edit")
    def edit_real_photo():
        uploaded = request.files.get("image")
        if uploaded is None: return jsonify({"error": "فایل عکس ملک با نام image ارسال شود."}), 400
        try:
            result = photo_editor.edit(uploaded.read(photo_editor.MAX_BYTES + 1), request.form.to_dict())
            return jsonify(result), 201
        except PhotoEditValidationError as error: return jsonify({"error": str(error)}), 400
    @api.post("/photos/inpaint")
    def inpaint_real_photo():
        uploaded = request.files.get("image")
        mask = request.files.get("mask")
        if uploaded is None or mask is None:
            return jsonify({"error": "عکس و ماسک ناحیه انتخابی هر دو الزامی هستند."}), 400
        prompt = request.form.get("prompt", "").strip()
        if not prompt or len(prompt) > 500:
            return jsonify({"error": "توضیح جایگزین باید بین ۱ تا ۵۰۰ نویسه باشد."}), 400
        try:
            result = studio.create_inpaint(
                uploaded.read(12 * 1024 * 1024 + 1), mask.read(12 * 1024 * 1024 + 1),
                prompt, request.form.get("strength", "0.82"))
            return jsonify(result), 202
        except (PhotoEditValidationError, ValueError) as error:
            return jsonify({"error": str(error)}), 400

    @api.post("/photos/virtual-staging")
    def virtual_staging():
        uploaded, mask = request.files.get("image"), request.files.get("mask")
        if uploaded is None or mask is None:
            return jsonify({"error": "عکس و ماسک ناحیه چیدمان هر دو الزامی هستند."}), 400
        try:
            prompt = build_staging_prompt(request.form.get("scene", "living_room"),
                request.form.get("style", "modern"), request.form.get("details", ""),
                request.form.get("treatment", "furnish"))
            result = studio.create_virtual_staging(uploaded.read(12 * 1024 * 1024 + 1),
                mask.read(12 * 1024 * 1024 + 1), prompt, request.form.get("strength", "0.78"))
            return jsonify(result), 202
        except (PhotoEditValidationError, ValueError) as error:
            return jsonify({"error": str(error)}), 400

    @api.get("/jobs/<job_id>")
    def get_job(job_id: str):
        result = studio.get_job(job_id)
        if result is None: return jsonify({"error": "درخواست تولید پیدا نشد."}), 404
        return jsonify(result)
    @api.get("/files/<filename>")
    def get_file(filename: str):
        valid_prefix = filename.startswith(("poster-", "concept-", "edited-", "inpaint-", "staging-"))
        if not valid_prefix or not filename.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) or "/" in filename or "\\\\" in filename:
            return jsonify({"error": "نام فایل معتبر نیست."}), 400
        return send_from_directory(Path(studio.service.output_dir), filename, as_attachment=False)
    return api
