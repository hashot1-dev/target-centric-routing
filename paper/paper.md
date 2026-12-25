# Target-Centric Visual Routing and Selective Identity Verification for Efficient Robot Manipulation

## Abstract

A robot that sees only a small image can retain manipulation detail by tracking the requested object. What happens when it tracks the wrong one? We compare a tracked target crop with a downsampled full view on ten LIBERO-Spatial tasks. Both policies receive a 48 × 48 main image, a wrist image and explicit geometry. Across ten training seeds and 400 evaluation scenes per seed, cropping raises success from 35.8% to 84.4% at equal visual convolution cost. The crop also concentrates failures. Across 500 scenes including 100 development scenes, 17 initial localization errors account for 143 of 147 distractor lifts. We test whether a second visual query can correct that choice before motion. Replacing bounding boxes with corner markers reduces incorrect switches from 19 to 4 among 183 correctly initialized scenes. Randomizing distractor positions within tasks exposes a limitation of the review rule. An edge-based trigger catches only 1 of 11 errors in a balanced test. Across 1,110 scenes, reviewing all support relations and reviewing three selected tasks both correct all 72 support errors. The task list yields 35 more successes across six policies, entirely by avoiding harmful reviews on a fourth task. These experiments show how the choice of visual evidence affects control and why verification should be evaluated by its downstream costs.

## 1  Introduction

Two identical bowls are visible. The instruction asks for the one on a cookie box. A wide view reveals the supporting object, but the controller needs enough pixels around the bowl rim to grasp it. A crop can preserve that detail even when the controller has a small input budget. If the initial choice is wrong, the tracker can faithfully follow the distractor through the entire motion.

We study this trade-off in simulation on LIBERO [1]. A vision-language model (VLM) identifies the objects before motion. A tracker then supplies the controller with a local view. Separating these stages lets us change the image crop while holding the explicit coordinates fixed, or change the coordinates while holding the crop fixed. We measure both task completion and lifts of the other bowl, which can occur even on successful runs.

We ask three questions. How much does routing improve control at a fixed visual budget? Which failures can a change of target repair? When does the cost of reviewing a correct choice outweigh the benefit of catching a mistake? We address the last question by changing distractor locations within each task and comparing review rules on the same scenes. We distinguish selection data from a later frozen evaluation and report where the rules disagree.

<!-- page -->

## 2  Related work

**Choosing what the controller sees.** End-to-end visuomotor learning connects image features to motor commands [2]. Spatial Transformer Networks learn how to sample an input within a network [3]. In robot manipulation, Seeker learns a task- and state-dependent visual readout from action supervision [4]. FoveaVLA predicts the interaction region for the next policy query and uses foveation in place of the wrist camera [5]. We retain the wrist view in both arms and train with simulator-projected boxes. This design lets us measure what is gained by spending the same number of main-view pixels on a tracked region. Our frozen-policy interventions also test how a misplaced crop competes with correct coordinates.

**Language and spatial action.** Transporter Networks rearrange visual features to predict spatial displacements [6]. CLIPort combines semantic and spatial pathways for language-conditioned manipulation [7]. PerAct predicts actions in a voxelized space [8], VIMA represents a task through interleaved visual and textual prompts [9], and VoxPoser maps language-derived constraints and affordances into 3D value maps [10]. Here the instruction determines which of two visually similar objects enters a 2D tracker. The controller can complete a task without resolving that relation itself. Switching its inputs tests dependence on the selected object, leaving general language understanding as a separate question.

**Marking candidates and recovering from errors.** Set-of-Mark prompting identifies image regions with visible labels [11]. Inner Monologue uses environmental feedback to update a robot’s plan [12]. DoReMi detects violations of plan constraints during execution [13]. We examine a decision before the first action. The verifier can choose between two candidates in the same image. A full rectangle can cover the contact area that distinguishes one support relation from another. We vary the overlay at fixed resolution, then compare the effects of reviewing different subsets of scenes with the same verifier.

**Benchmark shortcuts.** LIBERO-Plus tests sensitivity to changes including object layout, viewpoint and robot initialization [14]. Higham et al. examine how perturbations affect execution even when a trajectory succeeds [15]. We use two complementary checks. We count distractor lifts separately from success and test whether a geometric trigger still identifies risky scenes when each task contains both edge and interior layouts. The latter control matters because a rule that reads no task IDs can still make exactly the same decisions as a fixed task list.

## 3  Method

![System architecture. A first-frame localization initializes the tracker.](architecture.svg)

**System overview.** Before motion, a VLM identifies the target and may receive a second query. The optional review occurs between role assignment and tracker initialization. Once control begins, the tracker and policy receive fresh observations every four actions.

<!-- page -->

### 3.1  From an instruction to a tracked window

Given the instruction and a 512 × 512 agent-view frame, the VLM (service identifier `qwen4-35b-a3b`) returns boxes for the requested bowl, the other bowl and the destination plate. We cache one assignment per scene across policies. The verifier can exchange the two bowl roles before execution. Neither step receives simulator object labels.

![T3 scene](../docs/assets/t3.png)

In T3, initial state 20, the instruction specifies the bowl on the cookie box. The windows illustrate alternative assignments on the localization frame. Control uses the 128-pixel camera stream.

Before grasp, a learned box predictor and local normalized cross-correlation against the initial template track the target. While holding an object, the tracker uses calibrated end-effector projection. For normalized box width *w* and height *h*, the square window spans `max(16, 128 × (max(w, h) + 0.08))` pixels. We round and clamp the window, then resize it and the full wrist image separately to 48 × 48. The high-resolution baseline retains both 128 × 128 views.

### 3.2  Policy and evaluation

A pretrained ResNet-18 [16] with spatial softmax encodes each view. The policy also receives proprioception, the previous action chunk and optionally eight Gaze features describing target geometry, destination center, holding and visibility. Removing Gaze leaves the tracker active. Each prediction comprises four seven-dimensional actions.

We train on 500 demonstrations with jittered simulator projections for 6,000 AdamW updates (batch 32, cosine schedule from 3 × 10⁻⁴ to 2 × 10⁻⁵). The main arms use the same data stream per seed (initialized with 7100 + seed). Losses cover imitation, feature change, zero-action state prediction, SADL/SIGReg regularization and next-box prediction. We ablate state prediction in §4.4. Rollouts end at success or 300 control steps. A distractor lift means the other bowl rose more than 3.8 cm above its initial height, including incidental contact.

**Evaluation sets.** The policy comparison in §4 holds out 400 of 500 built-in scenes. The subsequent failure analysis uses all 500, including those 400. In §5 we treat all 500 as development data for verifier selection. Additional samples serve different purposes.

| Analysis | Scenes | Role |
|---|---:|---|
| P4-A | 950 | 500 development, 240 P2-C and 210 P3-C for selection |
| P4-C | 200 | Frozen edge rule only |
| P5 | 160 | Within-task layout changes and a T9 stress set |
| Matched gates | 1,110 | P4-A plus P5, with all three gates observable |

<!-- page -->

### 3.3  Deciding when to verify

The VLM first nominates bowl A and supplies an alternative B. A gate decides whether to query the same model about their identities. For the support rule, we lowercase the English instruction, take the text before “and place” and check for the separate word “on”. Restricting the test to this clause excludes references to placing an object on the plate.

| Rule | What triggers a query |
|---|---|
| PureSupport | The pick clause contains “on”. This covers tasks T3, T5, T7 and T9. |
| OnSymEdge | The support test passes and either center is within 0.14 of a horizontal image boundary or the centers are less than 0.16 apart in Euclidean distance. Coordinates are normalized. |
| FixedTask | The task ID is T3, T7 or T9. We identified this list after inspecting natural layouts and fixed it before P5. |
| Random | Draw as many scenes as OnSymEdge selects, uniformly without replacement. Repeat 1,000 times per P5 cohort. |

An exploratory comparator, `EXP_Combined`, triggers if A’s center lies inside the placement box. It also triggers if the pick clause contains “on”, “atop” or “upon” and either A lies within one box width of an image side or the centers differ vertically by at most half the mean box height.

### 3.4  Verifying a candidate and scoring its consequences

We mark A in green and B in cyan. The model chooses A, B or uncertain from the instruction and annotated image. The corner treatment uses two L-shaped marks above each bowl. Zoom conditions append two 256 × 256 crops and adjust the layout description in the prompt. The task question stays fixed. The main comparison uses temperature zero and a 768-token completion limit. The fast mode disables reasoning. The slow mode enables it. The cascade requests a slow decision only after a proposed switch or uncertainty and switches only on slow confirmation.

**Scene scores.** A box is correct when its center lies closer to the projected target than to the other bowl and within 0.095 normalized units of the target. Simulator projections serve for evaluation. We count a repair only if a wrong A switches to a correct B. A false flip is a switch away from a correct A. Its denominator includes only reviewed, initially correct scenes. The repair denominator includes all initial errors in the stated scope, even if skipped. We report truncations separately and retain A on parse failure.

**Control scores.** We pair original and alternate runs by scene and policy seed (42-47, trained without the auxiliary state-prediction loss). For each switch, we subtract the original outcome from the alternate outcome. An unchanged decision contributes zero. A single-stage refusal counts as no success and no lift. We sum changes in successes and lifts over seeds. One VLM decision is shared across six policies, so a repair counts once. A net gain of six successes can come from one scene. We use observed replays for changed decisions and do not extrapolate absolute success rates for partially replayed cohorts.

<!-- page -->

## 4  Performance and sensitivity to target selection

### 4.1  Matched visual budget on LIBERO-Spatial (10 seeds)

Each training seed (`42-51`) is evaluated on the same **400 new initial states** (`init[10..49]` across ten familiar tasks), yielding 4,000 rollouts per arm. States `0-9` were used during earlier development.

| Main view | Explicit Gaze | Visual MACs | New-state successes | Mean ± SD across seeds |
|---|---|---:|---:|---:|
| Full, 48 × 48 | Yes | 129.25 M | 1,432 / 4,000 | 35.8% ± 10.3% |
| Target crop, 48 × 48 | No | 129.25 M | 3,208 / 4,000 | 80.2% ± 9.0% |
| Target crop, 48 × 48 | Yes | 129.25 M | 3,375 / 4,000 | **84.4% ± 4.6%** |

![Success rate for each policy by seed](fig1_10seed_sr.png)

**Figure 1.** At matched 48 × 48 resolution and Gaze, the tracked target crop outperforms the full view on all ten training seeds and all ten tasks averaged over seeds.

**Paired statistics.** We pair training seeds and apply Holm correction to the two paired *t* tests for crop versus full view and Gaze versus no Gaze. Across all ten seeds, `Crop48 + Gaze` beats `Global48 + Gaze` by **+48.58 percentage points (pp)** (95% paired *t* CI `[40.72, 56.43]` pp, *t*(9) = 13.99, Holm-adjusted *p* < 10⁻⁶, exact two-sided sign-flip *p* = 0.00195, 10/10 seeds positive). On the seven newly added seeds (`45-51`) alone, the gain is **+43.39 pp** (7/7 positive, sign-flip *p* = 0.0156). Per-task gains span +8.0 pp on T2 (table center, 369 vs. 337 / 400) to +78.0 pp on T8 (next to plate, 350 vs. 38 / 400). Extending the horizon from 300 to 600 steps in a seed-42 replay on 100 scenes (`init[10..19]`) changed full-view success only from 25% to 28% at 128 × 128 and left 48 × 48 full-view (26%) and crop + Gaze (89%) unchanged.

**Policy compute and latency.** Counting convolution and linear layers, the 128 × 128 full-view policy uses **1.848 GFLOPs** per forward pass (**919.08 M** vision MACs), which is **6.89×** the **0.268 GFLOPs** (**129.25 M** vision MACs) of either 48 × 48 policy. A four-thread CPU microbenchmark measured 6.39 ms versus 2.32 ms per forward (156 vs. 430 Hz), excluding VLM localization (mean 1.73 s once at `t = 0`), tracking, and simulation. On 278 jointly successful rollouts across seeds 42-44, the crop policy took a median of 8 additional steps relative to 128 × 128, so compute savings should not be equated with faster episode completion.

<!-- page -->

### 4.2  Redirecting a frozen policy

We freeze the seed-42 `Crop48 + Gaze` policy and independently vary the crop and Gaze box sources across six conditions on the 483 target-correct scenes (maximum distractor localization error 0.03698). The same scenes qualify at cutoffs from 0.04 to 0.10.

| Condition | Crop source | Gaze source | Success (/483) | Distractor lifts (/483) |
|---|---|---|---:|---:|
| A | Target | Target | **443 (91.7%)** | 0 (0.0%) |
| B | Distractor | Target | 32 (6.6%) | 210 (43.5%) |
| C | Target | Distractor | 368 (76.2%) | 3 (0.6%) |
| D | Distractor | Distractor | 10 (2.1%) | 341 (70.6%) |
| E | Random per scene | Target | 38 (7.9%) | 12 (2.5%) |
| F | Image center | Target | 44 (9.1%) | 0 (0.0%) |

With Gaze fixed on the target, redirecting the crop to the distractor reduces success by **85.09 pp** (`A − B`) and raises distractor lifts from 0.0% to 43.5%. Redirecting Gaze while keeping the target crop reduces success by **15.53 pp** (`A − C`) with 0.6% lifts. The interaction `(A − B) − (C − D) = +10.97 pp` has a scene bootstrap 95% CI of `[5.80, 16.15]` pp, but varies widely across tasks (`−44.0` to `+68.1` pp, task-clustered CI `[−6.31, 28.12]` pp) and remains exploratory. In random-crop condition E, 20/39 (51.3%) scenes with the initial target inside the window succeed versus 18/444 (4.1%) outside. In image-center F, all 44 successes occur among the 50 inside scenes (all T2).

### 4.3  Retraining with alternative crop centers

![Success rates under different center rules and frozen interventions](fig2_ablation.png)

**Figure 2.** **(a) Retraining without Gaze** under four center rules (3 seeds, 1,200 new-state runs per rule). **(b) Frozen-policy interventions** on one seed-42 Gaze checkpoint (483 scenes per condition, §4.2). Compare bars within each panel only.

Retraining on target-centered crops yielded 972 successes in 1,200 runs (81.0%). Distractor-centered crops still allowed 654 successes (54.5%), compared with 270 (22.5%) for random crops and 262 (21.8%) for fixed central crops. The distractor view may preserve useful context. Switching an already trained policy to that view is a different intervention.

<!-- page -->

### 4.4  Auxiliary inputs and learning objectives

**Explicit geometry.** Adding Gaze to the crop improved mean success by 4.18 pp across ten seeds (paired 95% CI −0.52 to 8.87, Holm-adjusted *p* = 0.075, sign-flip *p* = 0.049). Seven seeds improved. On the seven new seeds the gain was 3.14 pp (sign-flip *p* = 0.391). The independent benefit remains uncertain.

**State prediction.** On seeds 42-47, success averaged 85.67% with the auxiliary prediction loss and 86.75% without it (difference −1.08 pp, 95% CI −8.14 to 5.97, *p* = 0.709). We use the six policies without this loss for the verification study.

**LIBERO-Object.** In a separate 2 × 2 training comparison (three seeds, 1,200 runs per cell), changing the holding detector raised success from 79.5% and 82.1% to 87.6% and 89.8% across two jitter settings. The average gain was 7.88 pp, although seed 43 lost 11.13 pp.

### 4.5  Error concentration and simulator-assisted recovery

Including development states (`500` scenes × `10` seeds = `5,000` runs/arm), localization is correct on `483/500 (96.6%)` scenes and wrong on **17 unique scenes** (3 T3, 5 T7, 9 T9).

| Policy (10 seeds, all 500 scenes) | Localization | Runs | Successes | Failures | Distractor lifts |
|---|---|---:|---:|---:|---:|
| `Crop48 + Gaze` | Correct | 4,830 | 4,248 (87.95%) | 582 | 4 (0.08%) |
| | Incorrect | 170 | 0 (0.00%) | 170 | 143 (84.12%) |
| | **All** | **5,000** | **4,248 (84.96%)** | **752** | **147 (2.94%)** |
| `Global48 + Gaze` | Correct | 4,830 | 1,773 (36.71%) | 3,057 | 106 (2.19%) |
| | Incorrect | 170 | 20 (11.76%) | 150 | 38 (22.35%) |
| | **All** | **5,000** | **1,793 (35.86%)** | **3,207** | **144 (2.88%)** |

Both policies lifted distractors at similar overall rates. For the crop, **143 of 147 lifts (97.3%)** occurred on the 17 initial errors. A separate historical evaluation of the six policies without auxiliary state prediction recorded 2,622 successes and 91 lifts over 3,000 runs. Those same scenes accounted for 84 lifts. All seven remaining lifts coincided with success in two T4 drawer scenes.

**Assisted swaps.** We replayed the 17 errors on six seeds and selected the alternate VLM box using simulator labels. Success rose from 0/102 to 94/102 (92.16 pp, scene bootstrap 95% CI 88.24 to 96.08). Lifts fell from 86 to zero. Swapping centers alone gave 93 successes and zero lifts. Replay can differ from historical data. Reversing the order in a 29-scene check changed three success outcomes and one lift outcome.

**Drawer collisions.** We reproduced six of seven T4 lifts. In each, the gripper exterior brushed the bowl above the drawer. In a separate 624-episode test, a lateral guard using predicted boxes and calibrated gripper position reduced lifts on the collision cases from 6/12 to 0/12. Success fell from 12/12 to 11/12. On new T4 scenes, successes were 117/120 with the guard and 116/120 without, with no lifts in either arm.

<!-- page -->

## 5  Verifying identity before motion

### 5.1  Separating a failed request from a wrong decision

Our original verifier reviewed 173 of 500 scenes. It covered eight of 17 initial errors and kept the initial candidate every time. The original logs omitted response bodies. In a controlled rerun, all 1,000 calls at limits of 16 or 32 completion tokens ended at the length limit with no answer text. The reasoning tokens had consumed the entire budget. The old parser treated empty text as a vote to keep A. The rerun reproduces the failure mode, although it cannot recover the original responses.

With reasoning disabled, the verifier repaired 15 of 17 errors, yet reviewing every scene produced 60 false flips in the first run and 63 in each of two repeats. The first run affected T3 and T5 exclusively. The 32-token repeat also affected one T0 scene. In the first run, correcting 15 scenes added 84 successes, while switching away from 60 correct choices lost 295. Counting nine refusals cost another 43 successes. The net loss was 254. Thus an apparently high repair rate can coexist with worse control.

### 5.2  Does the marker obscure the evidence?

We compared five overlays on the same 200 development scenes involving support relations. The image, task question, model and reasoning budget were held fixed within each resolution. In the table, “boxed” in the zoom column means that the close-ups also contain the rectangles.

| Global mark | Zoom | Repairs /17 | False flips /183 | Truncated | ms/query | Tokens |
|---|---|---:|---:|---:|---:|---:|
| Box | None | 16 | 19 | 7 | 2,430 | 196.1 |
| Corner | None | 17 | 4 | 3 | 2,457 | 174.2 |
| Box | Boxed | 17 | 46 | 24 | 4,227 | 324.0 |
| Box | Clean | 17 | 10 | 10 | 3,525 | 262.3 |
| Corner | Clean | 17 | 4 | 5 | 3,203 | 248.7 |

**At 512 × 512**, replacing the rectangles with corner marks reduced false flips by 78.9% (19 to 4). **At 768 × 512**, holding global rectangles fixed, boxing the close-ups raised false flips from 10 to 46 (4.6×). The 11.5× ratio between 46 and 4 changes both panels. The results are consistent with rectangles obscuring the contact region. Other changes in marker salience could contribute.

### 5.3  Which failures survive layout changes?

An earlier depth-aligned rule repaired five of nine errors in 200 new scenes and none of six errors after cross-depth perturbations. We corrected a robot-base spawn artifact found in that pilot before collecting P2-C. In P2-C, all 18 errors involved T7 or T9. We added P3-C to examine T0, T3 and T5. It yielded six T3 and two T0 errors. The corner verifier repaired all six T3 errors when queried, compared with five for clean zoom. We used both cohorts to select a gate.

<!-- page -->

### 5.4  Selection on 950 scenes (P4-A)

The selection set combines 500 development scenes, 240 P2-C scenes (200 new and 40 stress cases) and 210 P3-C scenes (150 natural and 60 hard). Of 43 localization errors, 41 involved support relations. The two T0 errors fall outside both gates. Each row reuses recorded verifier decisions and controller outcomes. Latency is the mean additional verification time per scene, including zero for skipped scenes. We exclude initial localization and use the sum of both queries for escalated cases.

| Gate | View and mode | Repairs /41 | False flips | Trunc. | ms | Δ success | Δ lifts |
|---|---|---:|---:|---:|---:|---:|---:|
| Edge | Corner fast | 38 | 46/251 | 0 | 195 | [−102, +48] | [−82, +68] |
| Edge | Corner slow | 38 | 0/251 | 0 | 607 | +199 | −189 |
| Edge | Corner cascade | 38 | 0/251 | 0 | 421 | +199 | −189 |
| Edge | Zoom fast | 36 | 26/251 | 0 | 199 | [+41, +149] | [−135, −27] |
| Edge | Zoom slow | 37 | 1/251 | 8 | 890 | +190 | −179 |
| Edge | Zoom cascade | 35 | 1/251 | 4 | 416 | +181 | −168 |
| Support | Corner fast | 41 | 167/419 | 0 | 308 | [−644, −116] | [+258, +786] |
| Support | Corner slow | 41 | 9/419 | 10 | 1,175 | +176 | −139 |
| Support | Corner cascade | 41 | 9/419 | 10 | 1,007 | +176 | −139 |
| Support | Zoom fast | 39 | 121/419 | 0 | 316 | [−380, +16] | [+140, +536] |
| Support | Zoom slow | 40 | 6/419 | 15 | 1,510 | +182 | −152 |
| Support | Zoom cascade | 38 | 6/419 | 9 | 926 | +173 | −141 |

Edge denotes OnSymEdge (289 queries before escalation). Support denotes PureSupport (460). Zoom combines corner marks with clean crops. Brackets are worst-case bounds for missing paired outcomes. Each missing binary outcome may be zero or one. Truncations count slow calls.

With corners, the cascade and direct slow mode selected identical switches. The cascade reduced mean delay at the cost of 379 total calls versus 289. With zoom, the fast stage missed two repairs. We selected the direct corner verifier with OnSymEdge to avoid an extra decision stage. P2-C and P3-C contributed 126 changed pairs. Requiring matching settled-state and first-frame hashes retained 84 pairs and yielded 69 additional successes and 67 fewer lifts.

### 5.5  Independent check of the frozen edge rule (P4-C)

We evaluated the selected rule on 200 further scenes, 20 per task. Initial state hashes did not overlap the built-in, P1-D, P2-C or P3-C sets. A rerun rewrote the configuration file, so we describe this as a frozen evaluation. The gate reviewed 60 scenes, fixed **6/6** errors (two T7 and four T9, exact binomial 95% interval 54.1% to 100%) and changed none of 54 correct choices. No response truncated. Verification added 478 ms per scene on average.

The six changes yielded 36 paired runs with matching hashes. Successes rose from 0 to 35 and distractor lifts fell from 24 to 0. Across the 1,150 selection and validation scenes, the rule repaired 44 of 47 support errors and 44 of 49 total errors. It produced 0/305 false flips, 234 additional successes and 213 fewer lifts. P4-C queried only this gate, so it cannot evaluate alternatives that would have reviewed additional scenes.

<!-- page -->

### 5.6  Randomizing layouts within each task (P5)

**A hidden task list.** In 1,050 natural scenes (500 development, 200 P2-C, 150 P3-C and 200 P4-C), OnSymEdge always triggered on T3, T7 and T9 and never on any other task. We therefore constructed a task-list diagnostic after observing the natural layouts. On the 950 selection scenes this list repaired 41/41 support errors with no false flips in 274 reviewed correct scenes. The extra 26 queries over the edge rule added 12 successes and prevented three lifts.

**Design.** We fixed the three rules and the same corner verifier before P5. For each of T3, T5 and T7, we generated 20 scenes with an edge or nearby distractor and 20 with a separated interior distractor. We used simulator geometry to construct these strata and randomized the distractor location within each. The edge rule saw only predicted boxes and the instruction. T9 has a fixed cabinet near the image edge, so its 40 randomized distractor scenes enter the extended cohort only. Every P5 instruction describes a support relation. PureSupport therefore reviews every scene here.

| Cohort | Rule | Queries | Repairs | False flips | ms | Δ success | Δ lifts |
|---|---|---:|---:|---:|---:|---:|---:|
| Balanced 120 | OnSymEdge | 60 | 1/11 | 0/59 | 890 | +5 | −2 |
| | Random | 60 | 5.61/11 | 0.46 events | n/a | +28.2 | −19.4 |
| | FixedTask | 80 | 11/11 | 1/69 | 1,283 | +55 | −38 |
| | PureSupport | 120 | 11/11 | 1/109 | 1,899 | +55 | −38 |
| All 160 | OnSymEdge | 100 | 21/31 | 0/79 | 1,041 | +108 | −84 |
| | Random | 100 | 19.27/31 | 0.61 events | n/a | +98.2 | −74.5 |
| | FixedTask | 120 | 31/31 | 1/89 | 1,336 | +158 | −120 |
| | PureSupport | 160 | 31/31 | 1/129 | 1,798 | +158 | −120 |

**When geometry misses errors.** In the balanced cohort, 1/60 reviewed scenes and 10/60 skipped scenes were initially wrong (two-sided Fisher test, *p* = 0.0084). Eight skipped errors came from T7. The edge rule gained five successes, below the central 95% range of gains from 1,000 random draws with the same query count (10 to 47). Adding T9 placed 20 more errors in the reviewed group and changed the association (*p* = 0.543). The random rows report means. Matching query counts does not ensure identical latency.

**What changed in control.** Both broader rules corrected all 31 errors, including 20 on T9. They made one false flip on T3 and had one truncated response. Across the 31 repairs, successes rose from 0 to 162 in 186 paired runs and lifts fell from 120 to 0. The false flip reduced successes from six to two. This gives a net gain of **158 successes** and **120 fewer lifts**. All 192 pairs matched on both hashes. The 384 executed episodes cover the 32 changed scenes. These counts measure the change attributable to verification.

<!-- page -->

### 5.7  What did reviewing the fourth task cost?

We compared all three rules on the **same 1,110 scenes** from development, P2-C, P3-C and P5. P4-C is excluded because no reviewer outputs exist for its skipped scenes. All rules use the same single-stage corner verifier and six frozen policies. The comparison pools natural and deliberately difficult layouts. Its counts describe this mixture, with no assumed deployment frequencies.

| Rule | Queries | Repairs /72 | False flips | Trunc. | ms/scene | Δ success | Δ lifts |
|---|---:|---:|---:|---:|---:|---:|---:|
| OnSymEdge | 389 | 59 | 0/330 | 0 | 669 | +307 | −273 |
| FixedTask | 435 | 72 | 1/363 | 1 | 756 | **+369** | **−312** |
| PureSupport | 620 | 72 | 10/548 | 11 | 1,264 | +334 | −259 |

There were 74 initial errors in total, including two non-support errors on T0. Both broader rules repaired the same 72 support errors. The fixed list yielded **35 more successes and 53 fewer distractor lifts**, using 185 fewer queries. All of the difference came from T5, the bowl on a ramekin. Every T5 initial choice was correct. They cost an extra 509 ms per scene averaged over the common set.

| Extra T5 reviews | Correct at start | False flips | Δ success | Δ lifts |
|---|---:|---:|---:|---:|
| Development | 50/50 | 4 | −16 | +24 |
| P2-C | 25/25 | 2 | −7 | +12 |
| P3-C | 70/70 | 3 | −12 | +17 |
| P5 | 40/40 | 0 | 0 | 0 |
| **Total** | **185/185** | **9** | **−35** | **+53** |

This advantage is retrospective. The fixed list uses benchmark IDs and was chosen after observing the earlier layouts. In P5 alone it matched the support rule’s control outcomes with 40 fewer queries. P5 contains no T5 localization errors and cannot test the cost of skipping such an error. Conversely, the support rule can run without task IDs, yet P5 provides no evidence that it can distinguish risky from safe support scenes. The data support candidate comparison across the tested layouts. Selecting when to call it remains open.

## 6  Scope and failure modes

**Execution after localization.** In two crowded T0 scenes, even the simulator-selected correct candidate led to zero successes in 12 runs. The controller can fail after the identity decision is resolved. A correct first-frame choice alone did not ensure success in 582 of 4,830 crop-policy runs in §4.5.

**Cross-suite evidence.** In a separate LIBERO-Object test on 95 scenes, a single-candidate verifier with clean close-ups detected eight of 13 label confusions. Re-localization added nine successes on T0 but lost 16 on the other tasks, a net loss of seven across 66 paired runs. This experiment used a different question and candidate set. Transfer of pairwise corner verification to this suite remains untested.

<!-- page -->

## 7  Conclusion

At equal visual convolution cost, routing a compact view to a tracked object improved manipulation success on familiar simulated tasks. Incorrect initialization concentrated distractor lifts in a small set of scenes. A second query with corner markers repaired target swaps across the layouts tested here. The value of that query depended on the baseline error rate. In a task where the initial choice was always correct, reviewing it introduced avoidable harm.

The results cover new initial states and constructed layout shifts in simulation. We have yet to test unseen task categories, longer action sequences or physical robots. The frozen redirection study used one policy checkpoint. Reset drift also limits some P2-C comparisons. In the main P2-C subset, 24 of 36 changed pairs matched on both hashes. Those pairs contributed 23 additional successes and 24 fewer lifts out of the full gains of 31 and 36, respectively.

### Reproducibility

The PDF embeds [results.zip](../docs/assets/results.zip) and [references.bib](references.bib). After extraction, run `python results/audit.py` with NumPy and SciPy for the policy statistics and verification tables. The command `python results/verify.py` isolates the marker comparison in §5.2, P4-A selection, P4-C validation, P5 and the matched analysis in §5.7. The archive includes per-scene decisions, paired outcomes, source digests and expected output. Timing benchmarks, collision classification, the early API investigation and the separate Object verification pilot require additional project records. Replaying the simulator or calling the VLM requires separate assets and services.

## References

1. B. Liu et al. [LIBERO: Benchmarking Knowledge Transfer for Lifelong Robot Learning](https://arxiv.org/abs/2306.03310). 2023.
2. S. Levine, C. Finn, T. Darrell and P. Abbeel [End-to-End Training of Deep Visuomotor Policies](https://arxiv.org/abs/1504.00702). 2015.
3. M. Jaderberg, K. Simonyan, A. Zisserman and K. Kavukcuoglu [Spatial Transformer Networks](https://arxiv.org/abs/1506.02025). 2015.
4. Z. Zhuang et al. [Attention from Action, for Action: Emergent Visual Bottlenecks for Policy Learning](https://arxiv.org/abs/2608.13422). 2026.
5. B. Chen, L. Zha, C. K. Liu and G. Tevet [FoveaVLA: Foveation Actions Replace the Wrist Camera in VLAs](https://arxiv.org/abs/2610.20064). 2026.
6. A. Zeng et al. [Transporter Networks: Rearranging the Visual World for Robotic Manipulation](https://arxiv.org/abs/2010.14406). 2020.
7. M. Shridhar, L. Manuelli and D. Fox [CLIPort: What and Where Pathways for Robotic Manipulation](https://arxiv.org/abs/2109.12098). 2021.
8. M. Shridhar, L. Manuelli and D. Fox [Perceiver-Actor: A Multi-Task Transformer for Robotic Manipulation](https://arxiv.org/abs/2209.05451). 2022.
9. Y. Jiang et al. [VIMA: General Robot Manipulation with Multimodal Prompts](https://arxiv.org/abs/2210.03094). 2022.
10. W. Huang et al. [VoxPoser: Composable 3D Value Maps for Robotic Manipulation with Language Models](https://arxiv.org/abs/2307.05973). 2023.
11. J. Yang et al. [Set-of-Mark Prompting Unleashes Extraordinary Visual Grounding in GPT-4V](https://arxiv.org/abs/2310.11441). 2023.
12. W. Huang et al. [Inner Monologue: Embodied Reasoning through Planning with Language Models](https://arxiv.org/abs/2207.05608). 2022.
13. Y. Guo, Y. Wang, L. Zha and J. Chen [DoReMi: Grounding Language Model by Detecting and Recovering from Plan-Execution Misalignment](https://arxiv.org/abs/2307.00329). 2023.
14. S. Fei et al. [LIBERO-Plus: In-depth Robustness Analysis of Vision-Language-Action Models](https://arxiv.org/abs/2510.13626). 2025.
15. S. Higham, R. A. Izzo, M. Matteucci and A. Suglia [Is Success All You Need? Investigating the Impact of Input Perturbations on VLA Behaviour in Tabletop Manipulation Tasks](https://arxiv.org/abs/2610.01351). 2026.
16. K. He, X. Zhang, S. Ren and J. Sun [Deep Residual Learning for Image Recognition](https://arxiv.org/abs/1512.03385). 2015.
