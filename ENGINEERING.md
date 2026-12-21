# SILENCE engineering guide

Urban flooding · Python · [Project overview](README.md) · [Review the evidence](docs/robustness.md)

## How much street flooding goes unreported?

Hold out storms rather than random rows. Keep future observations and target sensor measurements out of the predictors.

```mermaid
flowchart LR
 A["FloodNet + 311"] --> B["Match by storm"] --> C["Rank inspections"]
```

To prevent data leakage, SILENCE holds out a storm at a time, excludes target sensor readings from predictors and builds history only from earlier storms. The five most recent storms are reserved.

## Evidence and scope

76 of 209 qualifying flood detections had no nearby report. The added value of reporting context was inconclusive. This is a project snapshot. Use the repository’s Actions history for recent automated checks.

## Reproduce a check

[Configure a Codespace](https://codespaces.new/SandeepMadhavarapu/SILENCE) · [Clean runner logs](https://github.com/SandeepMadhavarapu/SandeepMadhavarapu/actions/workflows/reproduce.yml)

From the repository root, use Python 3.12 in a fresh virtual environment and a Bash shell. Codespaces runs the installation line during setup. Check your account quota before starting a workspace.

```sh
python -m pip install -e . 'pytest>=8,<10' 'fastapi==0.115.14' 'httpx==0.28.1'
python -m lab.run --mode storm && python -m pytest tests benchmark -q
```

The storm command creates a synthetic replay. It does not rerun the published NYC analysis.

Change a matching radius and verify which events move between reported and silent. Keep the five reserved storms out of development.

## Reviewing a change

Include the original behavior, a minimal example, the expected result and the command output in the pull request. Flag environment-specific checks you could not run. Use only public or synthetic examples and remove credentials from logs.

[Contribution notes](CONTRIBUTING.md) · [Report a security issue](SECURITY.md)
