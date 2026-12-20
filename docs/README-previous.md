See docs/verification.md for updated results and Verify-Windows.ps1 for the new Windows check.

# SILENCE | Research workbench
**Open Open-Replay.html first.** No installation or API key is needed. All points and storms in that file are simulated. The page works locally. It embeds answers for demonstration, so it is unsuitable for blinded evaluation. Choose a storm, inspect the zero-report ranking, then reveal the withheld measurements.

## Windows PowerShell
Extract the entire ZIP to a fresh local directory and open PowerShell there. Python 3.11+ is required for reproduction. No GPU or paid API required for the demo.

    .\demo.ps1

The script installs demo packages into .demo, rebuilds synthetic leave-one-storm-out results, runs the benchmark tests and starts the local API. Open http://127.0.0.1:8000 and stop with Ctrl+C. If scripts are blocked, use these individual commands without changing security settings:

    python -m venv .demo
    .\.demo\Scripts\python.exe -m pip install -r requirements-demo.txt
    .\.demo\Scripts\python.exe -m lab.run --stress
    .\.demo\Scripts\python.exe -m unittest discover -s benchmark
    .\.demo\Scripts\python.exe -m uvicorn lab.app:app --host 127.0.0.1 --port 8000

Other evaluations and standalone export:

    .\.demo\Scripts\python.exe -m lab.run --mode sensor
    .\.demo\Scripts\python.exe -m lab.run --mode space
    .\.demo\Scripts\python.exe -m lab.run --mode time
    .\.demo\Scripts\python.exe -m lab.export

## Research install
Use Git and a clean directory. Review setup.ps1 first. It initializes a local repository and DVC, stages code, tests the original package and creates an initial dependency snapshot. It does not commit or publish. MANUAL.md is the original initialization alternative. Demo and full dependencies are separate.

    .\setup.ps1
    .\.venv\Scripts\python.exe -m pip install -r requirements-research.txt
    .\.venv\Scripts\python.exe -m pip check
    .\.venv\Scripts\python.exe -m pytest tests benchmark
    .\.venv\Scripts\python.exe -m lab.run --log

The last command uses synthetic data and logs locally in .local. For the optional research ladder add --full --log. Sampling repeated across folds may take substantial CPU time. Record a separate full environment snapshot. Real-data full runs require a reviewed configs/approved-full.txt. No approval is bundled. Study TOML records proposed defaults. The experimental lab mirrors these defaults in code and does not automatically apply TOML edits. Update and test both together before changing the protocol.

## Optional Next.js / MapLibre client
Start the API as above, then in another PowerShell from the project root, with a compatible Node.js installation:

    Set-Location web
    npm install
    npm run dev

Open http://127.0.0.1:3000. The point map intentionally uses no external tiles. The default API serves synthetic results. Only set SILENCE_REVIEW=1 locally for authorized development review. Do not expose this server publicly.

## Read before using
- docs/audit.md and research-spec.md contain prior work and study rules.
- docs/inputs.md and FloodNet-request.md cover data access and required normalization.
- docs/feasibility.md contains screening gates and identification assumptions.
- docs/paper.md contains a preliminary report, including a negative synthetic result.
- benchmark/README.md records validation scope, methods, and remaining work.

No real study data, fitted NYC model, operational warning system or scientific GO decision is included.
