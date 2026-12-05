$ErrorActionPreference = "Continue"

Write-Host "\`n=== Real Estate AI Studio - Local Diagnostics ===" -ForegroundColor Cyan
$RepoRoot = Split-Path -Parent $PSScriptRoot
$ComfyUrl = if ($env:COMFYUI_BASE_URL) { $env:COMFYUI_BASE_URL.TrimEnd("/") } else { "http://127.0.0.1:8188" }
$ManagerUrl = if ($env:MANAGER_BASE_URL) { $env:MANAGER_BASE_URL.TrimEnd("/") } else { "http://127.0.0.1:8000" }
$ComfyDir = $env:COMFYUI_DIR
$Python = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { $Python = (Get-Command python -ErrorAction SilentlyContinue).Source }

function Write-Check([string]$Name, [bool]$Ok, [string]$Detail) {
    $color = if ($Ok) { "Green" } else { "Yellow" }
    $state = if ($Ok) { "OK" } else { "CHECK" }
    Write-Host ("[{0}] {1}: {2}" -f $state, $Name, $Detail) -ForegroundColor $color
}

Write-Host "\`n[1/6] Python"
$pythonOk = $false
if ($Python -and (Test-Path $Python)) {
    $version = & $Python --version 2>&1
    $pythonOk = ($LASTEXITCODE -eq 0)
    Write-Check "Python executable" $pythonOk "$Python ($version)"
} else {
    Write-Check "Python executable" $false "Python پیدا نشد؛ Python 3.10 تا 3.12 یا محیط .venv را نصب/فعال کنید."
}

Write-Host "\`n[2/6] وابستگی‌های پایتون"
if ($pythonOk) {
    $probe = @'
import importlib.util, json
mods = ["torch", "PIL", "fastapi", "uvicorn", "requests"]
print(json.dumps({m: importlib.util.find_spec(m) is not None for m in mods}, ensure_ascii=False))
'@
    $raw = & $Python -c $probe 2>&1
    try {
        $modules = $raw | ConvertFrom-Json
        foreach ($m in @("torch", "PIL", "fastapi", "uvicorn", "requests")) {
            Write-Check "ماژول $m" ([bool]$modules.$m) $(if ($modules.$m) { "نصب است" } else { "نصب نیست" })
        }
    } catch {
        Write-Check "بررسی وابستگی‌ها" $false "$raw"
    }
}

Write-Host "\`n[3/6] کارت گرافیک NVIDIA"
$nvidia = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($nvidia) {
    $gpu = & nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>&1
    Write-Check "nvidia-smi" ($LASTEXITCODE -eq 0) "$gpu"
} else {
    Write-Check "nvidia-smi" $false "دستور nvidia-smi در PATH نیست؛ درایور NVIDIA را بررسی کنید."
}
if ($pythonOk) {
    $cudaProbe = @'
try:
 import torch
 print("torch=" + torch.__version__)
 print("cuda_available=" + str(torch.cuda.is_available()))
 if torch.cuda.is_available():
  print("gpu=" + torch.cuda.get_device_name(0))
  print("vram_gb=" + str(round(torch.cuda.get_device_properties(0).total_memory/1024**3, 2)))
except Exception as e:
 print("torch_error=" + repr(e))
'@
    & $Python -c $cudaProbe
}

Write-Host "\`n[4/6] نصب ComfyUI و checkpointها"
if ($ComfyDir) {
    $main = Join-Path $ComfyDir "main.py"
    Write-Check "مسیر ComfyUI" (Test-Path $main) "$ComfyDir"
    $models = Join-Path $ComfyDir "models\checkpoints"
    if (Test-Path $models) {
        $files = @(Get-ChildItem $models -File -Filter "*.safetensors" -ErrorAction SilentlyContinue)
        Write-Check "Checkpointها" ($files.Count -gt 0) ("تعداد فایل safetensors: " + $files.Count)
        $files | Select-Object -First 12 -ExpandProperty Name | ForEach-Object { Write-Host "  - $_" }
    } else {
        Write-Check "پوشه checkpoint" $false "$models پیدا نشد."
    }
} else {
    Write-Check "COMFYUI_DIR" $false "متغیر محیطی تنظیم نشده است؛ مثال: D:\AI\cumfyui"
}

Write-Host "\`n[5/6] سرویس ComfyUI"
try {
    $stats = Invoke-RestMethod -Uri "$ComfyUrl/system_stats" -TimeoutSec 5
    Write-Check "ComfyUI API" $true "$ComfyUrl/system_stats پاسخ می‌دهد."
    if ($stats.devices) {
        $stats.devices | ForEach-Object {
            Write-Host ("  دستگاه: {0} | VRAM کل: {1} | VRAM آزاد: {2}" -f $_.name,$_.vram_total,$_.vram_free)
        }
    }
} catch {
    Write-Check "ComfyUI API" $false "$ComfyUrl در دسترس نیست؛ ComfyUI را اجرا کنید."
}

Write-Host "\`n[6/6] سرویس AI Agent Manager"
try {
    $response = Invoke-WebRequest -Uri "$ManagerUrl/" -TimeoutSec 5 -UseBasicParsing
    Write-Check "Manager HTTP" ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) "$ManagerUrl (HTTP $($response.StatusCode))"
} catch {
    Write-Check "Manager HTTP" $false "$ManagerUrl در دسترس نیست؛ اگر اجرا نشده، طبیعی است."
}

Write-Host "\`nتشخیص تمام شد. موارد CHECK را پیش از تولید تصویر برطرف کنید." -ForegroundColor Cyan
