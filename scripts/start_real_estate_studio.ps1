$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$ComfyUrl = if ($env:COMFYUI_BASE_URL) { $env:COMFYUI_BASE_URL.TrimEnd("/") } else { "http://127.0.0.1:8188" }

function Test-ComfyUI {
    try {
        $null = Invoke-RestMethod -Uri "$ComfyUrl/system_stats" -TimeoutSec 3
        return $true
    } catch {
        return $false
    }
}

if (-not (Test-ComfyUI)) {
    if (-not $env:COMFYUI_DIR) {
        throw "ComfyUI در دسترس نیست. ابتدا آن را اجرا کن یا متغیر COMFYUI_DIR را به مسیر نصب ComfyUI تنظیم کن."
    }
    $ComfyMain = Join-Path $env:COMFYUI_DIR "main.py"
    if (-not (Test-Path $ComfyMain)) {
        throw "فایل main.py در مسیر COMFYUI_DIR پیدا نشد: $env:COMFYUI_DIR"
    }
    Write-Host "در حال اجرای ComfyUI با تنظیم کم‌مصرف VRAM..." -ForegroundColor Cyan
    Start-Process -FilePath "python" -ArgumentList @(
        "main.py", "--listen", "127.0.0.1", "--port", "8188", "--lowvram"
    ) -WorkingDirectory $env:COMFYUI_DIR -WindowStyle Normal

    $Ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 2
        if (Test-ComfyUI) { $Ready = $true; break }
    }
    if (-not $Ready) {
        throw "ComfyUI در ۱۲۰ ثانیه آماده نشد. پنجره ComfyUI و مدل checkpoint را بررسی کن."
    }
}

if (-not $env:COMFYUI_CHECKPOINT) {
    Write-Warning "COMFYUI_CHECKPOINT تنظیم نشده؛ مقدار پیش‌فرض سرویس استفاده خواهد شد."
}
if (-not $env:COMFYUI_INPAINT_CHECKPOINT) {
    Write-Host "برای بهترین نتیجه ویرایش ناحیه‌ای، COMFYUI_INPAINT_CHECKPOINT را به مدل inpainting سازگار تنظیم کن." -ForegroundColor Yellow
}

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$Python = if (Test-Path $VenvPython) { $VenvPython } else { "python" }

Push-Location $RepoRoot
try {
    Write-Host "استودیوی املاک در http://127.0.0.1:8000 آماده می‌شود..." -ForegroundColor Green
    & $Python -m api.app
} finally {
    Pop-Location
}
