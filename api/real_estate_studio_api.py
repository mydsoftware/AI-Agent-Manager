from __future__ import annotations

from pathlib import Path

from flask import Blueprint, jsonify, request, send_from_directory

from real_estate_studio.poster_service import PosterValidationError
from real_estate_studio.runtime import RealEstateStudioRuntime


def create_real_estate_studio_blueprint(runtime: RealEstateStudioRuntime | None = None) -> Blueprint:
    studio = runtime or RealEstateStudioRuntime()
    api = Blueprint("real_estate_studio", __name__, url_prefix="/api/real-estate-studio")

    @api.get("/status")
    def status():
        return jsonify({"service": "real-estate-studio", **studio.health()})

    @api.post("/posters")
    def create_poster():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "بدنه درخواست باید JSON باشد."}), 400
        try:
            return jsonify(studio.create_poster(payload)), 202
        except PosterValidationError as error:
            return jsonify({"error": str(error)}), 400

    @api.get("/jobs/<job_id>")
    def get_job(job_id: str):
        result = studio.get_job(job_id)
        if result is None:
            return jsonify({"error": "درخواست تولید پیدا نشد."}), 404
        return jsonify(result)

    @api.get("/files/<filename>")
    def get_file(filename: str):
        if not filename.startswith("poster-") or not filename.endswith(".jpg") or "/" in filename or "\\" in filename:
            return jsonify({"error": "نام فایل معتبر نیست."}), 400
        return send_from_directory(Path(studio.service.output_dir), filename, as_attachment=True)

    return api
