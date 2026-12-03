# Running the Momentum project locally

This is the method that keeps all services running. Follow it every time you start the project.

## What runs

| Service | Port | Started by | Log files (in `logs/`) |
|---|---|---|---|
| Ollama (AI model server) | 11434 | `ollama.exe serve` | `ollama.out.log`, `ollama.err.log` |
| ClamAV daemon (malware scan) | 3310 | `clamd.exe --config-file=...` | `clamd.out.log`, `clamd.err.log` |
| API and frontend | 8000 | `python -m uvicorn app.main:create_app` | `api.out.log`, `api.err.log` |
| Background worker | none | `python -m app.workers.worker` | `worker.out.log`, `worker.err.log` |
| MongoDB Atlas (database) | cloud | not started locally; the worker connects at startup | none |

The frontend is static files in `web/`, served by the API. It has no separate process.

## Prerequisites

- Python environment in `.venv`, created with `uv sync`.
- Ollama installed at `C:\Users\AmeyaGadhave\AppData\Local\Programs\Ollama\ollama.exe`, with the models `arecon-pretender`, `qwen2.5:3b` and `nomic-embed-text` pulled.
- ClamAV installed at `C:\Program Files\ClamAV\clamd.exe`, with its config at `C:\Users\AmeyaGadhave\AppData\Local\ClamAV\clamd.conf`.
- `.env` in the project root with `MONGODB_URI`, `CLAMAV_HOST` and the other settings.

## Start everything

Open PowerShell in the project root and run:

```bash
powershell -ExecutionPolicy Bypass -File scripts\start-local.ps1
```

The script:

1. Stops any running API, worker, Ollama and ClamAV processes, so the start is clean.
2. Starts each service with `Start-Process -WindowStyle Hidden`, with output redirected to `logs/`.
3. Waits up to 60 seconds for `http://127.0.0.1:8000/health/ready` to return 200.

Expected output:

```
started ollama (process ...)
started clamd (process ...)
started api (process ...)
started worker (process ...)
API ready: http://127.0.0.1:8000/#/pretender
```

## Check that it is running

```bash
curl http://127.0.0.1:8000/health/ready
curl http://127.0.0.1:11434/api/tags
```

- The first should return `{"status":"ready"}`.
- The second should return the list of Ollama models.
- Port 3310 should be listening. ClamAV takes about 20 seconds to load its signatures before it accepts connections.

Open the workspace at http://127.0.0.1:8000/#/pretender and hard-refresh (Ctrl+F5) if the page looks out of date.

## Stop everything

```bash
powershell -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match 'uvicorn app.main|app.workers.worker' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Get-Process ollama,clamd -ErrorAction SilentlyContinue | Stop-Process -Force"
```

## Troubleshooting

- **A service stopped:** check its `.err.log` and `.out.log` in `logs/`, and note the time it stopped.
- **Site cannot be reached:** the API is not running. Run the start script again.
- **Uploads rejected with "malware scan unavailable":** ClamAV is not listening on port 3310. Check `clamd.err.log`, then run the start script again.
- **API did not become ready:** read `logs/api.err.log`. A missing `.env` value or an unreachable MongoDB are the usual causes.

## Important: do not launch services through WMI

Do not start these services with `Win32_Process.Create` (WMI, `Invoke-CimMethod`). Services started that way stopped within minutes in testing. The `Start-Process` method above ran for hours.

## Notes

- The paths for Ollama, ClamAV and the ClamAV config are set at the top of `scripts/start-local.ps1`. Update them there if the installation changes.
- To run the services as Windows services that survive logoff and reboot, an administrator is needed. That is a separate step and is not covered here.
