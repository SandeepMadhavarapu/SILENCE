# Real-data pilot (2026-12-20)

Run from the project root:

    python -m lab.ingest --end 2026-12-19
    python -m lab.radar
    python -m lab.pilot
    python -m lab.screen

`lab.ingest` downloads FloodNet events and deployments (NYC Open Data), hourly rainfall for the
NYC, LGA and JFK ASOS gauges (Iowa Environmental Mesonet) and builds `data/interim/storms.csv`
(a wet spell whose wettest hour at the wettest gauge reaches 15 mm; spells split by 12 dry hours).
`lab.pilot` fetches flood-related 311 requests per storm and writes everything to
`reports/generated/threshold-4in/DEVELOPMENT/pilot/` (start with `report.md`).

Definitions
- Flood: a FloodNet event overlapping storm start to storm end + 6 h with max depth >= 4 in.
- Silent flood: a flood with zero street-flooding 311 requests within 500 m from storm start to storm end + 24 h.
- 311 street set and broad set: `configs/complaint_dictionary.csv` (proposed; review column is for you).
- Latest five storms are quarantined: requests are not fetched and no labels are computed.

Key results and limits are in the generated report. The headline caveats:
1. Dry sensors cannot be confirmed online (no public uptime), so G3 fails by construction.
2. Silence is radius-sensitive: most 500 m "silent" floods have a request within 1 km.
3. NYC 311 publishes many flood requests twice (legacy and new category). Counts are de-duplicated.
