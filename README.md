[![Hold out whole storms · animated illustration](https://raw.githubusercontent.com/SandeepMadhavarapu/SandeepMadhavarapu/main/covers/1.gif)](engineering/decisions/01.md)

[Explore 27 storm maps](engineering/maps/) · [Unmatched floods](engineering/maps/silent.geojson)

[**Engineering challenge**](engineering/decisions/01.md) · [View data](engineering/results.csv) · [Inspect code](https://github.com/SandeepMadhavarapu/SILENCE/blob/b64eea23cf0c2256364b7d36cbad3ac697157903/lab/run.py#L11-L25) · [Run checks](engineering/decisions/01.md#reproduce)

[**Live demo**](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/replay/) · [Inspect architecture](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/os/#engineer/0) · [Reproduce results](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/os/#engineer/0/run) · [Try an edge case](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/os/#play/0)

<details>
<summary>Engineering X-ray · Architecture, trade-offs and tests</summary>

Flood reports depend on people making a call. I matched sensor events with reports and built a replay so readers can change the matching window.

**Design decision** — A quiet sensor can mean no flooding, no report or a gap in coverage. I held out entire storms and kept the target sensor out of predictors.

**Evidence** — Across 59 storms, 76 of 209 qualifying floods had no nearby report. Only 19 storms contributed to the primary ranking score. [Robustness table](docs/robustness.md)

**Try it** — Change the radius in the [replay](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/replay/) and inspect which events change category. [Setup and test commands](ENGINEERING.md#reproduce-a-check) · [Static system diagram](docs/project-banner.svg)

</details>

[Research lab](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/research.html) · [Storm replay](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/replay/) · [Engineering guide](ENGINEERING.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md)

# SILENCE: finding the floods nobody reports

**Question.** NYC directs flood response partly by 311 complaints. When a street floods and nobody reports it, does the city ever know? And can reporting context help find those floods with a fixed inspection budget?

**What makes this testable.** NYC's FloodNet network has hundreds of ultrasonic street sensors that measure flood depth on their own. We compare what the sensors measured against what people reported, storm by storm, 2021 to 2026.

## System overview

[Read the analysis ↗](https://github.com/SandeepMadhavarapu/SILENCE/blob/main/docs/robustness.md) · [More projects](https://github.com/SandeepMadhavarapu)

```mermaid
flowchart LR
  A["FloodNet + 311"] --> B["Match by storm and location"] --> C["Rank inspection sites"]
```

In an exploratory ranking of streets with no reports, radar and sensor history put 58% of silent floods in the top ten per storm. Adding 311 context gained 1.6 percentage points, with a 95% interval from −1.4 to +5.7. The evidence was inconclusive.

## What we found so far (real data, latest 5 storms held out)
- **59 storms, 6,394 sensor-storms, 209 measured floods of 4 in or more.**
- **76 of those floods were silent (36%, storm-bootstrap 95% CI 29% to 51%):** zero street-flooding 311 requests within 500 m during the storm or the next 24 hours. Example: 19 in of water at Woodhull Ave and 193rd St, Queens (Oct 30, 2025), with no report within 500 m. Silent floods are shallower than reported ones (median 144 mm vs 255 mm).
- **Sensor uptime is measured**, not assumed: 10-minute readings from the public FieldKit API behind the FloodNet dashboard confirm 4,205 dry sensor-storms. FieldKit peaks match the published event depths (r = 0.96).
- **Radar rainfall at every sensor:** NOAA MRMS (1 km, hourly; r = 0.84 to 0.90 against the three airport/park gauges) replaces gauge rainfall.
- **NYC 311 double-publishes flood requests** under legacy and new categories (9% of the requests we fetched). All counts here are de-duplicated.
- **Screen (exploratory):** among sensors with zero nearby reports, a radar + sensor-history model puts 58% of silent floods in each storm's top 10, vs 25% for a random order and 49% with gauge rainfall. Adding 311 reporting context adds 1.6 points (95% CI -1.4 to 5.7), which fails the preregistered gate.
- **Robustness (Amendment A1, `docs/amendment-A1.md`):** with storms peaking at 5 mm/h or more (216 storms) and floods of 2 in or more, the sample grows to 201 silent floods across 52 scored storms and gates G1, G2 and G4 pass. Radar beats gauge rainfall in all four sample definitions (+4 to +12.5 points; CI excludes zero at 2 in: +9.9, CI +1.5 to +19.4); 311 context has no consistent effect. Full table: `docs/robustness.md`.

![Silent floods, Oct 30 2025](docs/figures/map_S20251030.png)

**Interactive replay:** open `site/index.html` through any local web server (`python -m http.server -d site`), pick a storm, and reveal what the sensors measured. Rebuild its data with `python scripts/build_replay_data.py` then `python scripts/build_replay_motion.py` and `python scripts/build_replay_extras.py`.

## Run it

For the automated checks, use Python 3.12 and the [workflow dependency list](.github/workflows/engineering-checks.yml). Generate the synthetic replay first. It supplies the test API and is separate from the observed flood analysis.

```sh
python -m lab.run --mode storm
python -m pytest tests benchmark -q
```

### Reproduce the observed analysis

    python -m lab.ingest --end 2026-12-19   # FloodNet, rainfall, storm catalogue
    python -m lab.radar                     # MRMS radar rainfall for every storm hour
    python -m lab.pilot                     # silent floods, uptime, feasibility gates
    python -m lab.screen                    # exploratory model screen
    python -m lab.pilot --storm-mm 5 --flood-in 2   # expanded variant (Amendment A1)
    python -m lab.screen expanded-5mm-2in

Results land in `reports/generated/threshold-4in/DEVELOPMENT/pilot/report.md`.

## Design rules
Preregistered gates (`docs/feasibility.md`), latest five storms quarantined, leave-one-storm-out evaluation, no target-sensor readings in any predictor, sensor history from earlier storms only, negative results reported as prominently as positive ones.

## Limits
FloodNet sensors are placed where flooding was expected; 31 to 36% of sensor-storms still lack enough readings to call (gate G3 fails in every variant); "silent" depends on the radius (most 500 m silent floods have a request within 1 km); three airport/park rain gauges stand in for local rainfall.

Prior work this builds on: Agostini, Pierson and Garg (AAAI 2024); Franchi et al. (2026, BayFlood); Boxer et al. (2025). See `docs/audit.md`. The earlier synthetic workbench README is in `docs/README-previous.md`.

## Data and licenses
Code: MIT (`LICENSE`). Data come from public sources and are not redistributed here except the small replay extract in `site/`: FloodNet NYC (NYC Open Data; cite Mydlarz et al. 2024, *Water Resources Research*), NYC 311 (NYC Open Data), NOAA MRMS (NOAA Open Data on AWS), ASOS gauges (Iowa Environmental Mesonet), NYC borough boundaries (NYC Open Data). Sensor readings come from the public FieldKit API behind the FloodNet dashboard.
