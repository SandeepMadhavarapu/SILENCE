# Step 1 amendment | supersedes the previous label specification
Study event threshold >=4 inches (101.6 mm), sensitivity >=12 inches (304.8 mm).
The original synthetic generator retains its 100 mm response midpoint for comparability.
Previously generated reports, UI and offline replay are historical 100 mm artifacts.
New development outputs are isolated in reports/generated/threshold-4in.
Do not use the legacy UI or reports as updated results. Physical validation remains blocked.
normalize_event returns event evidence only, never coverage or storm-level negatives.
Profile samples must pass through inches_to_mm when parsed in the later adapter.
Minute inputs to build remain canonical mm. No automatic unit detection is possible.
The latest five storms remain reserved. No source downloads are part of the tests.

FloodNet event start and end are GMT, interpreted as UTC for these timestamps.
https://data.cityofnewyork.us/Environment/FloodNet-Street-Flooding-Events-Measured-by-FloodN/aq7i-eu5q
Do not extrapolate this rule to deployment dates, profile offsets or other products.
311 created_date is America/New_York wall-clock time. VERIFIED empirically on 2026-12-20 against the live API:
- 2023-03-12 02:00-03:00 local (nonexistent spring-forward hour): 0 records, vs 261 in 01:00-02:00 and 187 in 03:00-04:00.
- 2023-11-05 01:00-02:00 local (repeated fall-back hour): 716 records, vs 566 in the same hour on 2023-10-29.
A UTC-stored field would show requests in the "missing" hour; it has none.
lab.source_units.request_utc now defaults to America/New_York.
Fall-back-hour records are KEPT with an ambiguity flag (request_interval). They are excluded from a storm
only when a storm window boundary falls between their two possible instants (straddles()).
Spring-forward-gap stamps are impossible and still raise.
