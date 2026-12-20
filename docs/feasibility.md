# Two-week feasibility gate
All numbers below are proposed screening choices, not power estimates or observations. Limit work to 20-30 hours. Proposed allocation in hours: environment 2, documentation and requests 3, acquisition 5, labels 5, coverage and leakage 3, baseline comparison 5, report 3.

|Gate|Pass rule|Reason|
|---|---|---|
|G1|At least 20 separated storms with overlapping data|Multiple weather contexts. Group dependent episodes.|
|G2|At least 100 zero-report positives across at least 12 development storms, no storm above 30% of positives|Limit single-event dependence without inspecting confirmation outcomes.|
|G3|At least 80% of candidate windows have determinable status|Quantify ambiguity. Separately report complete eligible coverage and missingness by site.|
|G4|Reserve at least 5 latest storms. At least 10 informative development storms with at least 2 zero-report positives and 20 candidates each|Allow ranking and quarantine.|
|G5|Development-only reporting augmentation improves macro Recall@10 by at least 0.02 and improves at least half the informative folds|Screen for incremental information before expensive modeling.|

G2 is explicitly development-only to preserve quarantine. G5 must use reporting features varying within zero-report candidates. Freeze proxy construction before testing. Never use confirmation performance to select features. No random row splits.

GO requires all gates, leakage checks and appropriate permissions. A pending request is BLOCKED. If labels or coverage cannot be verified, stop the physical-validation study and consider a simulation benchmark. If reporting adds little, report the null result and consider an environmental benchmark or descriptive audit. Reassess precision before confirmation. Few clusters can yield unstable intervals.

## Identification
Proposed Y ~ negative binomial with mean mu = lambda p d and variance mu + mu^2 / phi. Lambda is expected reportable incident intensity, p is baseline propensity and d is a storm multiplier. Constrain p*d to [0,1] if interpreted as a probability. Scaling lambda by c and dividing p*d by c preserves the likelihood whenever parameters remain admissible. Priors do not establish identification. Binary depth exceedance is not a count of potential complaints.

Use independent environmental evidence, training-only propensity estimates and explicit links between hazard and reports. Test time stability with placebo windows. Non-flood activity can change because of storm-related demand. Treat it as a candidate proxy, test category exclusions and ablations, and avoid causal outage claims. Use sensitivity ranges or bounds where quantities remain unidentified.

Current tests check declared lineage only. Require future end-to-end perturbation tests proving that changing any withheld target reading cannot affect its predictors. Audit quality flags and source time semantics before use.
