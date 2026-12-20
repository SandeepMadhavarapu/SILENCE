$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$env:DO_NOT_TRACK = "true"
$env:MLFLOW_DISABLE_TELEMETRY = "true"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$env:SILENCE_REVIEW = "0"
$py = Join-Path $PWD ".demo\Scripts\python.exe"
if (-not (Test-Path $py)) {
    python -m venv .demo
    if ($LASTEXITCODE -ne 0) { throw "Python 3.11+ required" }
}
& $py -m pip install -r requirements-demo.txt
if ($LASTEXITCODE -ne 0) { throw "Demo dependencies failed" }
& $py -m lab.run --stress
if ($LASTEXITCODE -ne 0) { throw "Synthetic run failed" }
& $py -m unittest discover -s benchmark
if ($LASTEXITCODE -ne 0) { throw "Test failure" }
Write-Host "Open http://127.0.0.1:8000 in your browser. Ctrl+C stops the local server."
& $py -m uvicorn lab.app:app --host 127.0.0.1 --port 8000
