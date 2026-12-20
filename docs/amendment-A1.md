# Amendment A1 (2026-12-20): expanded sample

**Why.** The primary analysis (storms peaking >= 15 mm/h, floods >= 4 in) found 209 floods and 76 silent
floods, short of gate G2 (100). The FloodNet record itself caps this: only about 250 floods of 4 in or more
occurred at non-tidal sensors before the quarantine date, under any storm definition.

**What changed, decided before running it.** Three added variants, all reported:
storms peaking >= 5 mm/h (216 storms) with floods >= 4, 2 and 1 in. Nothing else changed: same
silent-flood rule (0 street-flooding requests within 500 m, storm + 24 h), same uptime rule, same models,
same leave-one-storm-out evaluation. The quarantine is fixed by date (storms from 2026-08-07 on), so the
same five storms stay unseen in every variant.

**What this is not.** The amendment came after the primary results were seen, so the variants are
robustness checks, not new confirmatory tests. The primary analysis is unchanged and still reported first.

Run: `python -m lab.pilot --storm-mm 5 --flood-in 2` then `python -m lab.screen expanded-5mm-2in`.
