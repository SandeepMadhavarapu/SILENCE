# Can reporting context improve retrieval of street floods missed by citizen requests?
Research protocol and preliminary software validation • no NYC results

## Abstract
We propose a paired evaluation of observation-aware and environmental rankings among monitored locations without flood complaints. Our main outcome is the fraction of independently measured threshold crossings recovered within a ten-site budget per eligible storm. We release a synthetic workflow to test the evaluation before real data access.

## Motivation
Agostini, Pierson and Garg (2024, AAAI, R2) model spatial under-reporting across storms. Franchi et al. (2026, Nature Communications, R1) assess geographic reporting differences using estimates from imagery. Boxer et al. (2025, Annals of Applied Statistics, R3) distinguish underlying issues from complaints in housing. Full linked references appear in audit.md. We target physical validation and limited-budget screening. We make no priority claim.

## Methods
See research-spec.md and feasibility.md. The development proxy is logistic regression adding log flood counts, baseline activity and the smoothed log ratio of observed to expected other activity. The optional Bayesian model predicts a binary physical state and uses a class-conditional negative binomial count likelihood with a historical offset and varying reporting odds. Absolute rates remain assumption-dependent. Different locations in a tract share exposure and counts, so replicated tract-level likelihood contributions require sensitivity checks before substantive inference. Test static reporting, demand shifts and spatial support. Compare both strong environmental models before promotion.

## Synthetic software check
The included generator simulates rainfall, depth, count thinning and missingness. Its outcomes are artificial. On the bundled synthetic leave-one-storm-out run, environment-only logistic regression recovered 55.40% versus 55.16% for the proxy at budget ten. The difference was -0.24 percentage points, with paired storm bootstrap interval approximately -4.40 to +4.29 points. The proxy missed the proposed screening gate. These values are traceable to reports/generated/SYNTHETIC/storm/metrics.csv and comparisons.json. They do not evaluate the Bayesian model or NYC flooding.

## Limitations and next decision
Sensor availability, placement, physical threshold suitability, complaint mappings and historical data latency remain unresolved. No human emergency, outage or demographic disparity can be inferred from the simulation. Report negative real results with the same prominence as positive ones. Do not submit this protocol as a completed empirical paper.
