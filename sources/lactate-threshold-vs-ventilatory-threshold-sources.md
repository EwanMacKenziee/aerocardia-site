# Sources — "LT1/LT2 vs. VT1/VT2: why your platforms disagree"

Compiled 2026-12-03. Post: blog-lactate-threshold-vs-ventilatory-threshold.html (aerocardia-site-v2).
Target keyword: lactate threshold vs ventilatory threshold

## Claim → source

| Claim | Source | Read | Notes |
|---|---|---|---|
| VO2/VO2max definition | Bassett & Howley 2000, Med Sci Sports Exerc 32(1):70-84, PMID 10647532 | Reused — confirmed in full text previously (fitness-data-gap log) | Same definition kept consistent across the series; not inline-linked in body, matching series convention (sources log is the record, not every sentence). |
| LT1/LT2 are the two breakpoints in a blood-lactate-vs-intensity curve; terminology and the specific method assigned to "LT1" vs. "LT2" are inconsistent across labs; many apparent LT "definitions" are method variants, not distinct physiological phenomena | Faude O, Kindermann W, Meyer T. "Lactate Threshold Concepts: How Valid Are They?" Sports Med. 2009;39(6):469-90. PMID 19453206 | Abstract + secondary review summaries (found via search this session) | Classic, highly-cited review. Full text not read — findings corroborated across multiple independent search summaries of the same paper. |
| VT1/VT2 are identified from breath-by-breath gas-exchange data during a graded exercise test (ventilation breakpoints) | Beaver, Wasserman, Whipp 1986, J Appl Physiol 60(6):2020-2027, PMID 3087938 | Reused from vo2-max-test-vs-smartwatch-sources.md | Same citation and URL as the Nov 18 post. Paraphrased as "identify/spot" rather than the word used in some summaries of this paper's title, per the CLAUDE.md banned-term list. |
| Ventilatory and lactate thresholds correlate closely but aren't always considered identical | Tanner, Millet, Bourdillon 2024, Sports Med Open 10:109, DOI 10.1186/s40798-024-00768-8 | Reused from vo2-max-test-vs-smartwatch-sources.md | Already verified for the Nov 18 post; this post leans on it more heavily since it's the core thesis. |
| In 22 trained male runners, maximal lactate steady state (MLSS) — often used as a proxy for LT2 — fell between VT1 and VT2 rather than matching either, contradicting the traditional assumption that LT and VT map 1:1 | Cerezuela-Espejo et al. "The Relationship Between Lactate and Ventilatory Thresholds in Runners." Frontiers in Physiology. 2018. PMC6167480 | Abstract + table data from search snippets this session (PMC/NCBI source directly); full text not retrieved | New to this post (not reused from prior logs). Scoped explicitly to "22 trained male runners" in the post text so the finding isn't over-generalized to all athletes. Self-resolved per step 5: consistent detail across independent search results (including table figures) gave enough confidence to keep without escalating as unresolved [VERIFY]. |
| Even within one threshold concept (LT), test-protocol choices (e.g. stage length), the specific definition/method used, and the population tested can shift where a lab lands on a number like LT1 or LT2 | Faude et al. 2009 (same as above) | Same as above | Supports the "why platforms disagree" section; general methodological-heterogeneity finding, not a specific numeric claim. |
| A consumer wearable estimates VO2max/fitness metrics from heart rate and pace via a population-based algorithm, not from blood lactate or breath-by-breath gas exchange | Molina-Garcia et al. 2022, Sports Med 52:1577-1597 (PMC9213394) | Reused from fitness-data-gap / smartwatch-vo2-max-accuracy / vo2-max-test-vs-smartwatch logs | Used only for the general "a watch has no way to sample blood or analyze breath gas directly" FAQ point, not for specific error-margin figures in this post. |

## Funding/conflict disclosure (repeated per house rules)

Molina-Garcia et al. 2022: "This research was partly funded by Huawei Technologies Oy"; authors declared no conflict of interest; no author affiliation lists Huawei; the INTERLIVE network includes Huawei Technologies. (First recorded in sources/fitness-data-gap-sources.md.)

## Not used

- 8020endurance.com blog post ("I Would Pack the Ventilatory Threshold...", Matt Fitzgerald, 2018/2022) — reviewed for topic orientation only per the user's request. Not cited and not reproduced: it's a vendor/opinion blog, not a neutral or peer-reviewed source, and CLAUDE.md requires citations for physiology claims.
- Specific RER cutoff numbers for VT1 (~0.85–0.87) and VT2 (~1.00) that turned up during research — these came only from non-peer-reviewed coaching sources (ACE Fitness, a competitor's blog). Left out of the post entirely rather than cited or [VERIFY]-flagged, since they add little and the sourcing is weak.
- Garmin fēnix 6 wearable VO2max validation study (PubMed 39797066, Sensors 2025) — found during research but not needed once the post settled on Molina-Garcia (already established in the series) for the one wearable-related point.

## House-rule checks

- Banned-term scan (diagnose/detect/screen[medical]/treat/prevent/cure/patient/symptom/disease/clinical-grade/medical-grade/arrhythmia/afib/mortality/longevity/healthspan/natural/naturally/unique/only/exaggeration-language/guarantee-language): clean. "Detect" specifically avoided throughout (used "identify"/"spot" instead) even though the Nov 18 post used "detect" several times — flagging that inconsistency to the user separately rather than fixing the older post.
- No ARO2 mention: user explicitly chose to leave ARO2 out of this post entirely (asked after a mid-draft request to add a continuous-VT1/VT2/no-device-removal convenience claim, which would have been both an ARO2 product claim and an implied superiority claim over LT1/LT2 testing — declined per CLAUDE.md).
- No individual training prescriptions — the "what this means for how you use the numbers" section recommends comparing a reader's own number to itself over time using a consistent method, not a specific workout or zone prescription.
- Wearables described only as "estimating" metrics from heart rate/pace; no "wrong/inaccurate" claim made about them.
- No competitor brand named in this post (Garmin, Whoop, Apple, VO2 Master, PNOE all absent) — not needed for the topic, avoids any neutrality/citation burden.
- Standard wellness disclaimer appears unchanged in the site-wide footer, matching existing post convention (not duplicated in-body).

## Internal links used

- blog-vo2-max-test-vs-smartwatch.html (Nov 18) — directly discusses VT1/VT2 identification from gas-exchange data and the Tanner 2024 review; this post builds on it.
- blog-smartwatch-vo2-max-accuracy.html (Nov 11) — wearables-as-estimates framing, reused for the FAQ point about watches.

## Not linked

- blog-vo2-max-measurement-guide.html — already flagged non-compliant in the Nov 4 and Nov 18 logs (uncited physiology, a sample training programme, a mislabeled citation). Still excluded.
- blog-vo2-max-healthspan.html — excluded per the Nov 4 log (client decision).
- blog-tour-de-france-vo2-max.html — excluded per the Nov 4 log (uncited physiology claims, "coming soon" language issue).
