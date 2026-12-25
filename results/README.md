# Recompute the paper's rollout statistics

Run from the directory containing `results/` after extracting the ZIP. Python 3.10 or later with NumPy and SciPy is sufficient. The audit works offline without a simulator, checkpoints or API credentials.

```sh
python -m pip install numpy scipy
python results/audit.py
```

Compare the output with [expected.txt](expected.txt). The recorded run used NumPy 2.2.6 and SciPy 1.15.3. Floating-point formatting can vary by version. The script checks paired keys, localization labels and regenerated random centers. Bootstrap intervals use 10,000 paired draws and seed 20261224. Each analysis starts a new generator.

## Data dictionary

Rows use zero-based task and initial-state IDs. The scene key is (task_id, init_idx) within a suite. Each evaluation also has a training seed and a model or condition. Binary outcomes use 1 for an event. The original field `wrong_bowl` and the replay field `wrong_lift` both flag an increase of more than 3.8 cm in distractor height. A flag alone does not establish a grasp.

| CSV | Rows | Scope |
|---|---:|---|
| spatial | 19,500 | 3 matched arms × 10 seeds × 500 scenes, plus Global128 × 3 and NoJEPA × 6 seeds |
| localization | 500 | Spatial scene labels, projected target center in normalized raw-image coordinates, alternate-box center error and recorded VLM time in ms |
| counterfactual | 3,000 | Seed 42, conditions A–F across 500 scenes. The analysis keeps 483 where both t0_correct and other_ok equal 1 |
| horizon | 400 | Separate replay, seed 42, states 10–19, four arms |
| center_ablation | 4,500 | Three NoGaze controls × 3 seeds × 500 scenes. The target arm uses seeds 42–44 of Crop48_NoGaze in spatial.csv |
| object | 6,000 | LIBERO-Object, four detector and jitter configurations × 3 seeds × 500 scenes |
| paired_intervention | 306 | Original box, alternative box and position-only replays on 17 scenes × 6 NoJEPA seeds |

Use states 10–49 for the new-state benchmark and all states for the localization audit. The latter includes development states. Every policy shares a scene's first-frame localization. Treat the 17 errors as 17 scenes. The original-box replay is a new run and can differ from historical outcomes. The independent six-seed project-page audit uses historical NoJEPA episodes.

For the separate threshold check in §4.2, `other_x` and `other_y` are the VLM distractor coordinates and `projected_other_x` and `projected_other_y` are simulator projections. We require a present box, then compare their float32 Euclidean distance with a strict cutoff. The script verifies the recorded 0.08 flag for all six conditions, and compares scene identities across cutoffs. This sensitivity check is retrospective.

For E and F, reconstruct the pixel bounds from the original float32 box and rounded slice edges. The saved crop centers are rounded to three decimals and serve only as a check. For each scene, the interaction is success(A) − success(B) − success(C) + success(D). The task bootstrap samples ten tasks with replacement and divides summed contrasts by summed scene counts.

## Provenance and scope

[sources.json](sources.json) lists SHA-256 digests of input files relative to `open_solved_jepa/runs/cx/`. Only the fields used for the audit are distributed. If all original logs are present locally, regenerate the CSVs and digests with `python results/extract.py /path/to/open_solved_jepa`. This optional command overwrites the extracted tables. Run `python results/package.py` in the paper repository to refresh the expected output and website ZIP.

The package supports statistical checks. It omits model weights, camera frames and cloud responses. Replaying control or timing inference requires separate software and hardware. Operation counts and timing figures come from the companion P25.5 and P23 reports respectively.

## First-frame review and control outcomes

Run `python results/verify.py` for the verification audit only. The full command above runs it after the policy audit. No network, weights or simulator are required. The files below cover 1,310 unique scene IDs across five cohorts. The same scene appears in several comparisons, never as a new independent observation.

| CSV | Rows | Key and units |
|---|---:|---|
| verification_scenes | 1,310 | One row per scene. The columns ax, ay and bx, by contain predicted centers for the nominated and alternate bowls. tx, ty and ox, oy are projected centers used for scoring. Coordinates are normalized. The state digest is absent for Dev. |
| verification_reviews | 3,840 | One row per scene and verifier arm. A is ORIG_TGT, B is ORIG_OTH. The table includes the image digest, finish reason, parsed choice, completion tokens and total milliseconds. It excludes prompts and private reasoning. |
| verification_rollouts | 6,744 | One row per scene, policy seed and executed mode, orig or flip. The two binary outcomes are success and lift. The historical Dev original rows have no replay hashes. |

### Analyses and denominators

- **P3-A.** Five overlays on 200 Dev support scenes. Zoom uses the corner-marked overview with unmarked close-ups unless the arm explicitly says box.
- **P4-A.** Dev 500 + P2-C 240 + P3-C 210. Rebuild all 12 gate, view and inference combinations in §5.4. The identical image hash check applies to matched fast/slow calls of the same representation. The cascade escalates fast B or uncertain and requires slow B to switch. A single-stage uncertain response stops. A parse failure retains A. Slow truncations count completed calls ending at the length limit. Derived latency sums recorded calls over all scenes, including skipped scenes.
- **P4-C.** Independent 200-scene frozen edge evaluation. Only the 60 triggered scenes received that query. The script recomputes the two-sided exact 95% binomial interval using six error scenes. It checks the 36 changed pairs and recomputes the 1,150-scene edge total. No full support result can be inferred for this cohort.
- **P5.** All 160 scenes have a support clause. The 120-scene balanced subset excludes T9. For each cohort we start a fresh NumPy default_rng(20261225), sample without replacement in the saved acquisition table order, and repeat 1,000 times. The printed interval is the central 95% of random-gate outcomes. Fisher's test compares initial errors in the reviewed and skipped groups. It does not test the difference in net control gains.
- **Common set.** The matched comparison uses Dev, P2-C, P3-C and P5 (1,110 scenes). FixedTask selects IDs 3, 7 and 9. The list was derived after observing layouts, then fixed for P5. The audit lists the nine additional false flips on T5, their per-cohort costs and totals. It separates support errors from all initial errors.

### Scoring and integrity

The support check searches for the word “on” before “and place”. OnSymEdge also tests minimum horizontal distance to a side below 0.14 or Euclidean distance between predicted centers below 0.16. An audited box must be valid, closer to the true target than to the distractor and within 0.095 of the target. Repairs require switching a wrong A to a correct B. False flips divide by reviewed correct scenes. When the repair denominator is zero the report prints NA.

Each scene shares a decision across six seeds (42–47). A switch contributes the alternate outcome minus the original. Keeping A contributes zero. A refusal contributes minus the original. Missing binary outcomes are bounded separately in [0, 1], so two missing sides imply a difference in [−1, 1]. Only the fast-only rows need bounds. Hash-matched subsets require nonempty and identical initial-state and observation digests for both runs. Outcomes from unchanged scenes need no replay. The net counts do not estimate a new absolute success rate. P5 includes 384 episodes on the 32 scenes that changed. Frozen observations, model parameters and new VLM responses cannot be regenerated from this archive.

The optional raw-data exporter uses the same precedence as the experiment (P0-D2 replaces 90 overlapping P0-B outcomes). It requires a complete local log tree, including earlier untracked data such as P1-C additional flips. Only the CSV-based audit is self-contained. The historical simulator checks, contact attribution, initial state sampling, pilot service calls, hardware timing and P2-D Object pilot are outside this package.

Run `python results/test_verification.py` for unit tests of bounds, trigger thresholds, candidate scoring and strict hash matching.
