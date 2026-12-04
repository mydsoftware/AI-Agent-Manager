from __future__ import annotations
import threading, uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from .poster_service import RealEstatePosterService
from .inpaint_service import RealEstateInpaintService

class RealEstateStudioRuntime:
    """مدیریت Jobهای غیرهمزمان تولید طرح، پوستر و ویرایش مولد عکس."""
    def __init__(self, service: RealEstatePosterService | None = None) -> None:
        self.service = service or RealEstatePosterService()
        self.client = self.service.client
        self.inpaint_service = RealEstateInpaintService(self.client, self.service.output_dir)
        self._jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="real-estate-studio")

    def _submit(self, kind: str, payload: dict[str, Any], worker, **kwargs) -> dict[str, Any]:
        job_id = uuid.uuid4().hex
        with self._lock:
            self._jobs[job_id] = {"job_id": job_id, "kind": kind, "status": "queued", "result": None, "error": None}
        self._executor.submit(self._run_job, job_id, worker, payload, kwargs)
        return {"job_id": job_id, "status": "queued", "kind": kind}

    def create_concepts(self, payload: dict[str, Any], count: int = 3) -> dict[str, Any]:
        self.service.validate(payload)
        if not 2 <= count <= 4: raise ValueError("تعداد طرح‌ها باید بین ۲ تا ۴ باشد.")
        return self._submit("concepts", dict(payload), self.service.generate_candidates, count=count)

    def create_poster(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.service.validate(payload)
        return self._submit("poster", dict(payload), self.service.generate)

    def create_inpaint(self, image_bytes: bytes, mask_bytes: bytes, prompt: str, strength: float = 0.82) -> dict[str, Any]:
        payload = {"image_bytes": image_bytes, "mask_bytes": mask_bytes, "prompt": prompt, "strength": strength}
        return self._submit("inpaint", payload, self.inpaint_service.inpaint)

    def create_virtual_staging(self, image_bytes: bytes, mask_bytes: bytes, prompt: str, strength: float = 0.78) -> dict[str, Any]:
        payload = {"image_bytes": image_bytes, "mask_bytes": mask_bytes, "prompt": prompt,
                   "strength": strength, "mode": "virtual_staging"}
        return self._submit("virtual_staging", payload, self.inpaint_service.inpaint)

    def _run_job(self, job_id: str, worker, payload: dict[str, Any], kwargs: dict[str, Any]) -> None:
        with self._lock: self._jobs[job_id]["status"] = "processing"
        try:
            result = worker(payload, **kwargs)
            with self._lock: self._jobs[job_id].update(status="completed", result=result)
        except Exception as error:
            with self._lock: self._jobs[job_id].update(status="failed", error=str(error))

    def finalize_candidate(self, candidate_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self.service.finalize_candidate(candidate_id, payload)

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def health(self) -> dict[str, Any]: return self.client.health()
    def shutdown(self) -> None: self._executor.shutdown(wait=False, cancel_futures=True)
