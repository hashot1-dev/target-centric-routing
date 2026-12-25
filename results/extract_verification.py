"""Export whitelisted fields only. No API payloads, credentials or image data."""

P2 = "p1224_p2c_brand_new_unseen/"
P3 = "p1224_p3c_t035_hard_unseen/"
DEV = "p1224_p3ab_ablation_and_fair/"
P4 = "p1224_p4a_final_selection/"
CONF = "p1224_p4c_frozen_final_validation/"
P5 = "p1224_p5_anti_shortcut/"


def key(r):
    return (
        r.get("scene_id") or r.get("item_id") or f"T{r['task_id']}_I{r['init_idx']:02d}"
    )


def export(read, write, loc, spatial):
    scenes, reviews, outcomes = [], [], {}
    for cohort, records in [
        ("Dev", loc),
        ("P2-C", read(P2 + "t0_p2c_240.jsonl")),
        ("P3-C", read(P3 + "t0_p3c_210.jsonl")),
        ("P4-C", read(CONF + "t0_p4c_200.jsonl")),
        ("P5", read(P5 + "t0_p5_160.jsonl")),
    ]:
        for r in records:
            gt = r["audit_gt"]
            scenes.append(
                dict(
                    scene=key(r),
                    cohort=cohort,
                    split=r.get("split", "dev"),
                    task=r["task_id"],
                    regime=r.get("regime", ""),
                    instruction=r["language"],
                    state=r.get("state_hash", ""),
                    valid=int(r["ok"]),
                    ax=r["target_box"][0],
                    ay=r["target_box"][1],
                    bx=r["other_box"][0],
                    by=r["other_box"][1],
                    tx=gt["target"][0],
                    ty=gt["target"][1],
                    ox=gt["other"][0],
                    oy=gt["other"][1],
                    correct=int(r["audit_correct"]),
                )
            )
    write("verification_scenes", " ".join(scenes[0]), scenes)

    def arm(prefix, name):
        for r in read(prefix + "_reviews.jsonl"):
            reviews.append(
                dict(
                    scene=key(r),
                    arm=name,
                    choice=r["semantic_choice"],
                    finish=r["finish_reason"],
                    ms=r["total_ms"],
                    tokens=r["completion_tokens"],
                    image=r["img_sha256"],
                )
            )

    arm(DEV + "P1_Box512_th768", "box_slow")
    arm(DEV + "A01_BoxGlobal_CleanZoom_th768_sup200", "box_clean_slow")
    arm(DEV + "A01b_BoxGlobal_BoxZoom_th768_sup200", "box_box_slow")
    arm(DEV + "A10_Corner512_th768_sup200", "corner_slow")
    arm(P4 + "dev_sup200_A10_Corner512_nt768", "corner_fast")
    arm(P3 + "A10_Corner512_th768", "corner_slow")
    arm(P4 + "p3c_210_A10_Corner512_nt768", "corner_fast")
    for budget, speed in [("th768", "slow"), ("nt768", "fast")]:
        arm(DEV + "P2_MS768_" + budget, "zoom_" + speed)
        arm(P3 + "P2_MS768_" + budget, "zoom_" + speed)
        arm(P4 + "p2c_sup120_A10_Corner512_" + budget, "corner_" + speed)
        arm(P4 + "p2c_sup120_P2_MS768_" + budget, "zoom_" + speed)
    arm(CONF + "frozen_OnSymEdge_A10_th768", "corner_slow")
    arm(P5 + "frozen_A10_Corner512_th768", "corner_slow")
    write("verification_reviews", " ".join(reviews[0]), reviews)

    def add(mode, r, source):
        k = (key(r), int(r["seed"]), mode)
        if k in outcomes:
            # Same precedence as P4-A. P0-D2 supersedes 90 development replays.
            assert outcomes[k]["source"] == "P0-B" and source == "P0-D2", k
        outcomes[k] = dict(
            scene=k[0],
            seed=k[1],
            mode=mode,
            success=r["success"],
            lift=r.get("wrong_lift", r.get("wrong_bowl")),
            init_hash=r.get("init_state_hash", ""),
            obs_hash=r.get("obs0_hash", ""),
            source=source,
        )

    for r in spatial:
        if r["arm"] == "Crop48_Gaze_NoJEPA":
            add("orig", r, "historical")
    for filename, tag in [
        ("p1224_p0_abc/p0b_B_full", "P0-B"),
        ("p1224_p0_d2/flipped_closed_loop", "P0-D2"),
        ("p1224_p1c_gate/additional_flips", "P1-C"),
        ("p1224_p2a_multiscale_verifier/extra_flipped_cl", "P2-A"),
        (P2 + "closed_loop_orig", "P2-C"),
        (P2 + "closed_loop_flipped", "P2-C"),
        (P3 + "closed_loop_paired", "P3-C"),
        (CONF + "closed_loop_paired", "P4-C"),
        (P5 + "closed_loop_paired", "P5"),
    ]:
        for r in read(filename + ".jsonl"):
            add(r.get("mode", "flip"), r, tag)
    write(
        "verification_rollouts",
        "scene seed mode success lift init_hash obs_hash source",
        (outcomes[k] for k in sorted(outcomes)),
    )
