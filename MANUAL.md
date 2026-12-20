From the extracted project root, run each block or command in PowerShell. Stop on the first error. Use this only as an alternative to setup.ps1.

```powershell
$ErrorActionPreference = "Stop"
Get-Location
function Confirm-SilenceExit {
    if ($LASTEXITCODE -ne 0) { throw "Command failed with exit code $LASTEXITCODE. Stop and share the error." }
}
$env:MLFLOW_DISABLE_TELEMETRY = "true"
$env:DO_NOT_TRACK = "true"
$env:DVC_NO_ANALYTICS = "true"
python -c "import sys; print(sys.version); assert sys.version_info >= (3,11)"
Confirm-SilenceExit
git --version
Confirm-SilenceExit
if (-not (Test-Path .git)) {
    git init -b main
    Confirm-SilenceExit
}
if (-not (Test-Path .venv)) {
    python -m venv .venv
    Confirm-SilenceExit
}
$Python = Join-Path $PWD ".venv\Scripts\python.exe"
& $Python -c "import sys; assert sys.prefix != sys.base_prefix"
Confirm-SilenceExit
& $Python -m pip install --upgrade pip
Confirm-SilenceExit
if (Test-Path requirements-lock.txt) {
    & $Python -m pip install -r requirements-lock.txt
    Confirm-SilenceExit
}
& $Python -m pip install -e ".[dev]"
Confirm-SilenceExit
& $Python -m pip check
Confirm-SilenceExit
if (-not (Test-Path .dvc)) {
    & ".\.venv\Scripts\dvc.exe" init
    Confirm-SilenceExit
}
& ".\.venv\Scripts\dvc.exe" status
Confirm-SilenceExit
& $Python -m pre_commit install
Confirm-SilenceExit
$Packages = & $Python -m pip freeze --exclude-editable
Confirm-SilenceExit
$Encoding = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllLines((Join-Path $PWD "requirements-lock.txt"), [string[]]$Packages, $Encoding)
& $Python scripts/check_environment.py
Confirm-SilenceExit
& $Python -m ruff check src tests scripts
Confirm-SilenceExit
& $Python -m pytest -q
Confirm-SilenceExit
git add -- demo.ps1 lab benchmark web requirements-demo.txt requirements-research.txt .gitignore .pre-commit-config.yaml README.md MANUAL.md setup.ps1 pyproject.toml requirements-lock.txt configs docs notebooks scripts src tests .dvc data/raw/.gitkeep data/interim/.gitkeep data/processed/.gitkeep reports/.gitkeep
Confirm-SilenceExit
& $Python -m pre_commit run --all-files
Confirm-SilenceExit
git status --short
Confirm-SilenceExit
$Unexpected = git ls-files -- .venv .local mlruns mlartifacts
Confirm-SilenceExit
if ($Unexpected) { throw "Private runtime files staged. Stop before committing." }
git ls-files -- data
Confirm-SilenceExit
Write-Host "Setup checks complete. Stop here and share the summary."

```
