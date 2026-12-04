from __future__ import annotations
import json, os, time, urllib.error, urllib.parse, urllib.request, uuid
from typing import Any

class ComfyUIError(RuntimeError):
    """خطای ارتباط یا اجرای گردش‌کار در ComfyUI."""

class ComfyUIClient:
    """کلاینت HTTP سبک برای ComfyUI محلی."""
    def __init__(self, base_url: str | None = None, timeout: float = 30, poll_interval: float = 2) -> None:
        self.base_url = (base_url or os.getenv("COMFYUI_BASE_URL", "http://127.0.0.1:8188")).rstrip("/")
        self.timeout, self.poll_interval = timeout, poll_interval

    def _request(self, path: str, payload: dict[str, Any] | None = None) -> Any:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response: raw = response.read()
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise ComfyUIError(f"ارتباط با ComfyUI برقرار نشد: {error}") from error
        try: return json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ComfyUIError("پاسخ ComfyUI معتبر نیست.") from error

    def health(self) -> dict[str, Any]:
        try:
            self._request("/system_stats")
            return {"available": True, "base_url": self.base_url}
        except ComfyUIError as error:
            return {"available": False, "base_url": self.base_url, "error": str(error)}

    def upload_image(self, raw: bytes, filename: str, image_type: str = "input") -> str:
        if image_type not in {"input", "temp"}: raise ComfyUIError("نوع بارگذاری تصویر مجاز نیست.")
        boundary = "----RealEstateStudio" + uuid.uuid4().hex
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{filename}\"\r\n"
                "Content-Type: image/png\r\n\r\n").encode() + raw
        body += (f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\n{image_type}"
                 f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue"
                 f"\r\n--{boundary}--\r\n").encode()
        req = urllib.request.Request(f"{self.base_url}/upload/image", data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response: result = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ComfyUIError(f"بارگذاری تصویر در ComfyUI ناموفق بود: {error}") from error
        name = result.get("name")
        if not name: raise ComfyUIError("ComfyUI نام فایل بارگذاری‌شده را برنگرداند.")
        subfolder = result.get("subfolder", "")
        return f"{subfolder}/{name}" if subfolder else str(name)

    def queue_prompt(self, workflow: dict[str, Any]) -> str:
        result = self._request("/prompt", {"prompt": workflow})
        prompt_id = result.get("prompt_id")
        if not prompt_id: raise ComfyUIError("ComfyUI شناسه اجرای Workflow را برنگرداند.")
        return str(prompt_id)

    def wait_for_image(self, prompt_id: str, timeout: float = 900) -> tuple[bytes, str]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            history = self._request(f"/history/{urllib.parse.quote(prompt_id)}")
            entry = history.get(prompt_id, {})
            if entry.get("status", {}).get("status_str") == "error":
                raise ComfyUIError("اجرای Workflow در ComfyUI با خطا متوقف شد.")
            for output in entry.get("outputs", {}).values():
                for item in output.get("images", []):
                    filename = item.get("filename")
                    if filename:
                        query = urllib.parse.urlencode({"filename": filename, "subfolder": item.get("subfolder", ""), "type": item.get("type", "output")})
                        return self._get_bytes(f"/view?{query}"), filename
            time.sleep(self.poll_interval)
        raise ComfyUIError("زمان انتظار تولید تصویر در ComfyUI به پایان رسید.")

    def _get_bytes(self, path: str) -> bytes:
        try:
            with urllib.request.urlopen(f"{self.base_url}{path}", timeout=self.timeout) as response: return response.read()
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise ComfyUIError(f"دریافت تصویر از ComfyUI ناموفق بود: {error}") from error
