$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($env:OS -ne 'Windows_NT') { throw 'Windows required for this check' }
$env:DO_NOT_TRACK = 'true'
$env:MLFLOW_DISABLE_TELEMETRY = 'true'
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:SILENCE_REVIEW = '0'
$env:PYTENSOR_FLAGS = 'cxx='
function Check-SilenceStatus {
    if ($LASTEXITCODE -ne 0) { throw "Verification stopped with exit $LASTEXITCODE" }
}
Start-Transcript -Path .\Windows-check.log -Force
try {
    [System.Environment]::OSVersion.VersionString
    python -c "import sys;print(sys.version);assert sys.version_info >= (3,11)"
    Check-SilenceStatus
    git --version
    Check-SilenceStatus
    python -m venv .check
    Check-SilenceStatus
    $py = '.\.check\Scripts\python.exe'
    & $py -m pip install --upgrade pip
    Check-SilenceStatus
    & $py -m pip install -r requirements-research.txt ripser torch "pymc==5.25.1" "arviz==0.22.0" "pytensor==2.31.7"
    Check-SilenceStatus
    & $py -m pip check
    Check-SilenceStatus
    & $py -m pytest -q tests benchmark
    Check-SilenceStatus
    & $py -m lab.verify
    Check-SilenceStatus
    & $py -m lab.run --log --stress
    Check-SilenceStatus
    & $py -m pip freeze --exclude-editable | Set-Content -Encoding ASCII .\windows-packages.txt
    Check-SilenceStatus
    Write-Host 'Windows environment and synthetic verification complete. NYC validation remains separate.'
} finally {
    Stop-Transcript
}
