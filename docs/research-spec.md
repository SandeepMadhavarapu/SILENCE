# SILENCE | Preregistration draft v0.1
Proposed before acquisition. No results. Record dated amendments and reasons before inspecting outcomes. Freeze instrument rules, category mapping, episode separation, time windows, candidate deduplication and geographic blocks before label inspection.

## Question and endpoints
Can modeling reporting reliability improve detection of measured flooding among zero-report locations under a fixed verification budget? NYC retrospective sensor location by storm. Use tract context with H3 8 and 9 sensitivity analyses. A point labels only its monitored location. Preferential sensor placement limits generalization.

Both classes require complete independently verified uptime and quality-controlled readings throughout the storm. Proposed positive means maximum valid depth >=100 mm, pending instrument review. Negative means below threshold throughout. Exclude missing, partial and unknown windows. This is a study cutoff, not a safety threshold.

## Hypotheses
- H1 Joint modeling improves macro Recall@10 over environmental logistic regression.
- H2 Time-varying reporting improves over static propensity.
- H3 Spatial effects improve held-out location performance.
- H4 Abstention reduces selective error at matched coverage.
- H5 Information-based ranking improves fixed-budget verification over hazard ranking.
- H6 Gains persist across prespecified historical reporting and demographic strata. Small groups remain descriptive.

## Evaluation
Rank eligible zero-flood-request locations per storm, with at most one request as sensitivity. Raw local counts are constant in the primary set. Evaluate naive counts on the broader population too. Use identical candidate sets, break ties by stable location ID. For storms with more than 10 candidates and any positives, divide positives among the top 10 by all eligible positives. Average paired differences equally across storms. Report excluded storms and false alerts separately. Use paired storm bootstrap, 10000 draws, 95% intervals, seed 20261219. Report per-storm differences and dependence concerns. Secondary metrics include average precision, Brier score, reliability plots and calibration error, false alerts per storm, risk-coverage and subgroup metrics.

Reserve latest storms before development. Never fit preprocessing on test data. Use leave-one-storm-out development, held-out sensors, geographic blocks and chronological confirmation. Never use target sensor readings or derived predictors. Audit availability times. Confirmation requires absolute improvement >=0.05 and positive lower interval bound. Otherwise report insufficient evidence or evidence against a meaningful gain, as appropriate.

## Model order
Log every run locally. Climatology, rainfall rule, environmental logistic regression, environmental XGBoost, raw 311 augmentation, nonspatial Bayesian joint model, spatial effects, abstention, information-based ranking. Compare each addition against the environmental comparator and its parent. Cut unsupported additions. Advanced methods require measured baselines and explicit approval. See feasibility.md for stop rules.
