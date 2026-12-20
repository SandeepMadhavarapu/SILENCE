# Windows PowerShell 5.1
Extract this ZIP to a fresh directory and open PowerShell there.
Start Docker Desktop from the Start menu and wait for the engine to run.

    docker info --format '{{.ServerVersion}}'
    docker compose config --quiet
    docker compose up --build -d --wait replay
    Start-Process 'http://localhost:8000'

Stop at any error. For diagnosis use docker compose logs --tail 40 replay
Stop with docker compose down
No Ubuntu installation is needed. The standard build runs synthetic benchmark tests and serves the bundled replay. Open-Replay.html works offline without Docker.

Optional, larger CPU build after the demo works:

    docker compose --profile research build research
    docker compose --profile research run --rm research
    docker compose --profile research run --rm research python -m lab.run --log --stress

The research profile persists SQLite MLflow tracking and generated reports in Docker volumes. No real datasets are included. The standard replay is independent of these volumes. The Docker configuration passed Compose validation. Image builds and container runtime remain unverified.
