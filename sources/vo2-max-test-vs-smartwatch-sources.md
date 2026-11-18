# Sources — "What can a fitness test tell you that your smartwatch can't?"

Compiled 2026-11-18. Post: blog-vo2-max-test-vs-smartwatch.html (aerocardia-site-v2).
Target keyword: vo2 max test vs smartwatch

## Claim → source

| Claim | Source | Read | Notes |
|---|---|---|---|
| VO2/VO2max definition; indirect calorimetry (direct gas analysis) is the reference method | Bassett & Howley 2000, Med Sci Sports Exerc 32(1):70-84 | Reused — confirmed in full text previously (fitness-data-gap log) | Same definition used in the Nov 4 and Nov 11 posts, kept consistent across the series. |
| A lab test detects ventilatory/anaerobic thresholds from breath-by-breath gas-exchange data during a graded test | Beaver, Wasserman, Whipp 1986, J Appl Physiol 60(6):2020-2027. "A new method for detecting anaerobic threshold by gas exchange." | PMID 3087938 — abstract + press/secondary summaries (classic, highly-cited methods paper; among the most-cited papers in J Appl Physiol per a 2022 historical review) | This is what a smartwatch cannot do: it has no gas-exchange sensor, so it cannot detect VT1/VT2 directly. |
| Ventilatory thresholds mark the moderate/heavy/severe intensity domain boundaries and are individual, not a fixed % of max | Tanner, Millet, Bourdillon 2024, Sports Med Open 10:109, DOI 10.1186/s40798-024-00768-8 | Abstract + discussion passage | Notes VT1/LT1 and VT2/LT2 correlate but aren't always equivalent — used to hedge, not overstate, the threshold framing. |
| Age-predicted max-HR formulas (e.g. 220−age) carry real error; Tanaka's 208−0.7×age fits pooled data better, and generic formulas particularly underestimate HRmax in older adults | Tanaka, Monahan, Seals 2001, J Am Coll Cardiol 37(1):153-156. "Age-predicted maximal heart rate revisited." | PMID 11153730 — abstract + secondary validation summaries (a 2021 Frontiers review found 220−age mean errors up to 9 bpm; separate validation work reported SEE of ~11-12 bpm for Fox/Tanaka formulas) | Supports the point that a watch's generic %HRmax zones are a formula, not a measurement of the reader's own physiology. |
| A given %HRmax corresponded to a higher %VO2max than the standard ACSM population scale predicted, in elite cyclists | Lounana, Campion, Noakes, Medelli 2007, Med Sci Sports Exerc 39(2):350-357, DOI 10.1249/01.mss.0000246996.63976.5f | Abstract/secondary summary only | Small, elite-only sample (26 male elite road cyclists). Corrected during self-review: the finding is the group's %HRmax-to-%VO2max mapping differing from the generic ACSM scale, not person-to-person variance within the sample — reworded in the post to match. |
| "True max effort" confirmation criteria (RER, HR-based secondary markers) are a convention that varies by age group, not one fixed universal number | Nigg et al. 2020, Med Sci Sports Exerc 52(9):1915-1923. "New Data-based Cutoffs for Maximal Exercise Criteria across the Lifespan." | PMID 32224715 — abstract/secondary summary (age 20-39: RERmax ≥1.13; age 40-59: RERmax ≥1.10) | Used to avoid overstating the lab test as flawlessly objective — even its own "did you really max out" criteria are debated and age-dependent. |
| Workout-based smartwatch VO2max estimates: exercise-based average bias −0.09 mL/kg/min, individual range −9.9 to +9.7 mL/kg/min | Molina-Garcia et al. 2022, Sports Med 52:1577-1597 (PMC9213394) | Reused from fitness-data-gap and smartwatch-vo2-max-accuracy logs | Funding/conflict disclosure repeated below. |

## Funding/conflict disclosure (repeated per house rules)

Molina-Garcia et al. 2022: "This research was partly funded by Huawei Technologies Oy"; authors declared no conflict of interest; no author affiliation lists Huawei; the INTERLIVE network includes Huawei Technologies. (First recorded in sources/fitness-data-gap-sources.md.)

## Compliance note: blog-vo2-max-measurement-guide.html not linked

Per the Nov 4 source log, the measurement guide post was already flagged as "not fully compliant" (uncited physiology, a sample multi-week training programme that reads like an individual prescription). On this read-through I also found its own Sources list mislabels a citation: the link captioned "NCBI — Indirect calorimetry as gold standard" actually points to PMC12080799, which is the Lambe et al. 2025 Apple Watch VO2max validation study, not an indirect-calorimetry reference. Given both issues, this post is excluded again as an internal-link target. Flagged to the user as a separate follow-up, not fixed as part of this post.

## Internal links used instead

- blog-we-track-everything-fitness-data.html (Nov 4) — wearables-as-estimates framing
- blog-smartwatch-vo2-max-accuracy.html (Nov 11) — the accuracy/error-band data this post builds on directly
