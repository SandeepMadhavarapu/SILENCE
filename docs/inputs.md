# Real data handoff | not yet validated
The demonstration requires no external data. Research mode expects reviewed normalized files. These are internal field names. The raw acquisition function caches candidate provider metadata, all NYC 311 categories within each source-local batch, and FloodNet events and deployment exports. It never supplies dry labels. Verify publication coverage, licensing, UTC offsets and schema changes first. The raw API call and pagination have not been live-tested here.

From a research venv in the repository root, a candidate historical window for schema review is:

    python -c "from lab.data import acquire; print(acquire('2023-09-29','2023-09-30'))"

This is a source-local date batch, not a finalized storm. Inspect data/interim/2023-09-29_2023-09-30/review_pairs.csv. Review every pair, add binary flood and use lab.sources.map_requests. Preserve unrelated categories for proxy analysis and separately log missing coordinates, revisions and duplicated IDs. Do not assume that a sewer or catch-basin complaint confirms street flooding. No dictionary is certified. Offset paging can drift if sources change. Archive source dates and reconcile full counts before inference.

## Rain and static context
Proposed screening definition in lab.data.catalogue uses hourly starting timestamps, >=15 mm in any hour and at least 12 dry hours on both boundaries. It rejects missing hours and excludes censored boundaries. This is a proposed rule. Check multiple sites for coherent episode grouping before freezing it. No catalogue is verified. Use a prespecified reference series for grouping, separate site estimates for predictors.

|Candidate|Tradeoff|Sources to inspect|
|---|---|---|
|Station hourly totals|Smallest working files, weak spatial coverage. Pilot timestamps and coverage only.|https://www.ncei.noaa.gov/cdo-web/|
|Stage IV|Regional grid, compare archive format, spatial support and coverage before choosing.|https://api.water.noaa.gov/about/precipitation-data-access|
|MRMS|Preferred for local rainfall differences if coverage and quality permit. Crop to NYC and aggregate by hour before retaining. Radar-only documentation describes a 1 km grid.|https://vlab.noaa.gov/web/wdtd/-/qpe-radar-only|

Measure actual storage from sample files before bulk acquisition. Uncompressed numeric grid cost equals width times height times hours times bytes per cell. Archive size, Stage IV resolution and station cadence require product-specific verification.

Use lab.sources.fetch_manifest with a user-reviewed JSON mapping local filenames to small HTTPS exports. It caches raw bytes and hashes. Do not load large archives wholesale. Candidate sources include USGS 3DEP https://www.usgs.gov/3d-elevation-program , ACS https://data.census.gov/ and NYC Open Data https://opendata.cityofnewyork.us/ for catch basins or drainage layers. Verify vintage and use rights. lab.sources.context assigns a tract polygon with canonical area or an H3 resolution, lab.sources.sample_static extracts one raster band, and history computes a relative proxy from earlier matched windows. ACS join, precipitation extraction and drainage normalization require source-specific review. No universal converter is implied.

## Canonical directory
One CSV per line below. UTC offsets mandatory. Use unique stable location IDs. Each row of sites is a single fixed monitoring position. Restrict inputs to a cohort with known deployment history. Explicitly flag unavailable windows. Supply complete 311 windows and de-duplicate requests before declaring coverage.

    sites.csv       site,area,block,lat,lon,elevation,impervious,group
    minute.csv      site,time,depth_mm,online,qc
    storms.csv      storm,start,end,requests_complete
    rain.csv        site,storm,rain_mm
    requests.csv    id,time,area,flood
    history.csv     area,storm,expected,base,asof

Use 1 for verified online, quality pass, complete requests or reviewed flood match and 0 for known failures or non-flood requests. Missing minutes exclude a window. Only normalize quality-corrected depth to nonnegative mm per provider guidance. Windows include start and exclude end. Use metres for elevation and a fraction for imperviousness. Group is a prespecified aggregate stratum. History uses matched-window expected non-flood counts and a baseline index strictly between zero and one. Its asof must precede the storm. Never use target depth to set history or features. Use independent static sources with audited availability. The script assumes this provenance and cannot prove it.

Offline panel validation and logged screening after review:

    .\.venv\Scripts\python.exe -m lab.run --input data/processed/reviewed --log

Five latest storms are reserved from fitting and performance evaluation. Coverage summaries use all statuses. For strict blinded custody have a separate custodian keep confirmation depths inaccessible. This workflow does not implement a locked external holdout service.
