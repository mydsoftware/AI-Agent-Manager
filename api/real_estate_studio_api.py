from __future__ import annotations

from pathlib import Path

from flask import Blueprint, jsonify, send_from_directory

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
        from flask import request

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "بدنه درخواست باید JSON باشد."}), 400
        try:
            result = studio.create_poster(payload)
        except PosterValidationError as error:
            return jsonify({"error": str(error)}), 400
        return jsonify(result), 202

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
        output_dir = Path(studio.service.output_dir)
        return send_from_directory(output_dir, filename, as_attachment=True)

    return api
