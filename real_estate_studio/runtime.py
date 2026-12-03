from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from .poster_service import RealEstatePosterService


class RealEstateStudioRuntime:
    """مدیریت Jobهای تولید پوستر به‌صورت غیرهمزمان."""

    def __init__(self, service: RealEstatePosterService | None = None) -> None:
        self.service = service or RealEstatePosterService()
        self.client = self.service.client
        self._jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="real-estate-studio")

    def create_poster(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.service.validate(payload)
        job_id = uuid.uuid4().hex
        with self._lock:
            self._jobs[job_id] = {"job_id": job_id, "status": "queued", "result": None, "error": None}
        self._executor.submit(self._run_job, job_id, dict(payload))
        return {"job_id": job_id, "status": "queued"}

    def _run_job(self, job_id: str, payload: dict[str, Any]) -> None:
        with self._lock:
            self._jobs[job_id]["status"] = "processing"
        try:
            result = self.service.generate(payload)
            with self._lock:
                self._jobs[job_id].update(status="completed", result=result)
        except Exception as error:
            with self._lock:
                self._jobs[job_id].update(status="failed", error=str(error))

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def health(self) -> dict[str, Any]:
        return self.client.health()

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
