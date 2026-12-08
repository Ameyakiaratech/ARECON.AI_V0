# Starts the local Momentum stack: Ollama, ClamAV, the API (serves the frontend) and the background worker.
#
# Each service is started with Start-Process, hidden, with its output written to logs/. This is the method that
# ran for hours without stopping. Services launched through WMI (Win32_Process.Create) stopped within minutes.
#
# Usage (from the project root):
#   powershell -ExecutionPolicy Bypass -File backend\scripts\start-local.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$logs = Join-Path $root "logs"
$ollama = "C:\Users\AmeyaGadhave\AppData\Local\Programs\Ollama\ollama.exe"
$clamd = "C:\Program Files\ClamAV\clamd.exe"
$clamConf = "C:\Users\AmeyaGadhave\AppData\Local\ClamAV\clamd.conf"

New-Item -ItemType Directory -Force -Path $logs | Out-Null
if (-not (Test-Path $python)) { throw "Virtual environment not found. Run 'uv sync' first." }

# Stop the API and worker started from this project, and Ollama and ClamAV, so the start is clean.
Get-CimInstance Win32_Process -Filter "Name='python.exe' or Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -match "app\.workers\.worker|uvicorn app\.main:create_app" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Get-Process -Name "ollama", "ollama app", "clamd" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3

function Start-Service-Hidden([string]$name, [string]$file, [string[]]$arguments, [string]$workDir) {
    $process = Start-Process -FilePath $file -ArgumentList $arguments -WorkingDirectory $workDir -WindowStyle Hidden `
        -RedirectStandardOutput "$logs\$name.out.log" -RedirectStandardError "$logs\$name.err.log" -PassThru
    Write-Host "started $name (process $($process.Id))"
}

function Wait-For([string]$url, [int]$seconds) {
    for ($i = 0; $i -lt $seconds / 2; $i++) {
        Start-Sleep -Seconds 2
        try {
            if ((Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 5).StatusCode -eq 200) { return $true }
        } catch { }
    }
    return $false
}

Start-Service-Hidden "ollama" $ollama @("serve") (Split-Path $ollama)
Start-Service-Hidden "clamd" $clamd @("--config-file=$clamConf") (Split-Path $clamd)
Start-Service-Hidden "api" $python @("-m", "uvicorn", "app.main:create_app", "--factory", "--host", "127.0.0.1", "--port", "8000") $root
Start-Service-Hidden "worker" $python @("-m", "app.workers.worker") $root

if (Wait-For "http://127.0.0.1:8000/health/ready" 60) {
    Write-Host "API ready: http://127.0.0.1:8000/#/pretender"
} else {
    Write-Host "API did not become ready. See $logs\api.err.log"
}
