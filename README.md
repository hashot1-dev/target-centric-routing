# Target-Centric Visual Routing and Selective Identity Verification for Efficient Robot Manipulation

**Ke Meng (孟轲)**<br>
Independent Researcher, China

[Preprint (PDF)](output/pdf/target-centric-routing-preprint.pdf) · [Paper with audit files](paper/paper.pdf) · [Manuscript](paper/paper.md) · [BibTeX](paper/references.bib) · [Interactive project page](https://hashot1-dev.github.io/target-centric-routing/) · [Rollout data and audit scripts](docs/assets/results.zip)

On ten LIBERO-Spatial tasks, a tracked target crop raised success by **48.58 percentage points** relative to a downsampled full view. Both main conditions use a 48 × 48 wrist image and explicit target, destination and state information (Gaze). Across ten seeds, each policy ran on the same 400 new initial states. All ten paired seed differences were positive (two-sided exact sign-flip p = 0.00195).

| Main input | New-state successes | Mean ± SD across seeds |
|---|---:|---:|
| Global48 with Gaze | 1,432 / 4,000 | 35.8% ± 10.3% |
| Crop48 without Gaze | 3,208 / 4,000 | 80.2% ± 9.0% |
| Crop48 with Gaze | 3,375 / 4,000 | **84.4% ± 4.6%** |

All three policies use 129.25 M visual convolution MACs. Separately, the 128 × 128 full-view policy uses 6.89 times the forward-pass compute of the 48 × 48 policies (1.848 vs. 0.268 GFLOPs). These counts exclude localization and tracking.

## What changes when localization fails, and how can the system recover autonomously?

Across all 500 scenes, including development states, the crop and full-view policies with Gaze recorded 147 and 144 distractor lifts per 5,000 runs. With the crop, 143 lifts occurred on 17 mislocalized scenes. With correct localization, 582 of 4,830 runs still failed. A lift measures a rise in distractor height above 3.8 cm relative to the initial position. It can occur even when the task succeeds.

Using simulator labels to choose the alternate box restored 94/102 successes across six frozen policies. For autonomous verification, replacing rectangles with corner markers at the same resolution reduced incorrect switches from 19 to 4 among 183 correct choices.

## When should the robot review its decision?

On the same 1,110 scenes (Dev 500, P2-C 240, P3-C 210 and P5 160), we applied three rules to the same corner verifier. Repairs count scenes. Net changes count successes and distractor lifts relative to the unreviewed choice over six policy seeds. Negative lift changes indicate fewer lifts.

| Rule | Queries | Support repairs | Incorrect switches | Net successes | Net lifts |
|---|---:|---:|---:|---:|---:|
| OnSymEdge | 389 | 59/72 | 0/330 | +307 | −273 |
| FixedTask (T3, T7, T9) | 435 | 72/72 | 1/363 | +369 | −312 |
| PureSupport | 620 | 72/72 | 10/548 | +334 | −259 |

The task list was derived from earlier layouts and fixed before P5. All 185 additional reviews under PureSupport concerned T5, where the original choice was always correct. Nine switches cost 35 successes and added 53 lifts. This retrospective result cannot establish how the list would handle new tasks or T5 errors. Two T0 errors fall outside all three rules.

- **P4-C** reviewed 60 of 200 new scenes with the frozen edge rule. It repaired 6/6 errors (exact 95% interval 54.1–100%) and made 0/54 incorrect switches. Only edge-selected queries were recorded, so this cohort is excluded from the comparison above.
- **P5** randomized layouts within tasks. The edge rule caught just 1/11 errors on the balanced 120 scenes. Across all 160 P5 scenes, the task list and PureSupport each repaired 31/31 errors with one incorrect switch and a net gain of 158 successes and 120 fewer lifts. The list used 120 queries, PureSupport 160. Every P5 instruction contains a support relation.

## Reproduce the analysis

See the [data dictionary](results/README.md). The [independent six-seed audit](docs/study.html) on the project page uses a different set of historical rollouts.

```sh
python -m pip install numpy scipy
python results/audit.py
```

Run `python results/verify.py` to audit only the marker experiment and P4–P5. The package needs no credentials, weights or simulator. The optional extractor requires the full source logs.

## Build the paper

```sh
python -m pip install markdown-it-py weasyprint
python results/package.py
python paper/build.py
python publication/build_preprint.py
```

The build renders Markdown to HTML and embeds results.zip and references.bib as PDF attachments. It synchronizes the project-page PDF and BibTeX. Run the package script before rebuilding the paper whenever the analysis changes. The reviewed build used markdown-it-py 4.4.0, WeasyPrint 70, Liberation fonts and Noto Sans CJK SC. The example views use the existing T3 image from the project page.
