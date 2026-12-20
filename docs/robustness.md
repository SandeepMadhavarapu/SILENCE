# Robustness across sample definitions

Recall@10 = share of silent floods found in the top 10 quiet sensors per storm (leave-one-storm-out). Brackets: paired storm-bootstrap 95% CI. Gates G1-G4: P pass, F fail.

| Variant | Storms | Silent floods | Silent share of floods | Storms scored | Random | Gauge + history | Radar + history | Radar + history + 311 | Radar vs gauge | 311 context vs radar | Gates |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 mm/h storms, >= 4 in (primary) | 59 | 76 | 36% of floods; storm-bootstrap 95% CI 29% to 51% | 19 | 0.249 | 0.487 | 0.582 | 0.598 | +0.095 [-0.076, +0.255] | +0.016 [-0.014, +0.057] | PFFF |
| 5 mm/h, >= 4 in | 216 | 93 | 39% of floods; storm-bootstrap 95% CI 32% to 53% | 31 | 0.228 | 0.424 | 0.548 | 0.621 | +0.125 [-0.004, +0.260] | +0.072 [-0.002, +0.171] | PFFP |
| 5 mm/h, >= 2 in | 216 | 201 | 52% of floods; storm-bootstrap 95% CI 44% to 68% | 52 | 0.213 | 0.441 | 0.540 | 0.479 | +0.099 [+0.015, +0.194] | -0.061 [-0.136, +0.000] | PPFP |
| 5 mm/h, >= 1 in | 216 | 296 | 59% of floods; storm-bootstrap 95% CI 49% to 75% | 63 | 0.205 | 0.557 | 0.597 | 0.617 | +0.040 [-0.024, +0.105] | +0.020 [-0.024, +0.076] | PPFP |

## Reading
- Radar rainfall beats gauge rainfall in all four variants (+4 to +12.5 points); its interval excludes zero only in the >= 2 in variant (52 storms: +9.9, CI +1.5 to +19.4).
- 311 reporting context has no consistent effect: +1.6, +7.2, -6.1, +2.0 points.
- The silent share rises as the depth threshold falls (36% at 4 in to 59% at 1 in): shallow floods go unreported more often.
- The expanded >= 2 in and >= 1 in variants pass G1, G2 and G4. G3 (known status for 80% of sensor-storms) still fails at 64-69%: uptime records are thin for older sensors.
