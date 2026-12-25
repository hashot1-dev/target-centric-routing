"""Rebuild the aggregate-free CSVs from the companion repository. No model loading."""

import csv
import hashlib
import json
import sys
from pathlib import Path
from extract_verification import export

ROOT = Path(sys.argv[1]) / "runs/cx"
HERE = Path(__file__).resolve().parent
manifest = {}


def read(rel):
    raw = (ROOT / rel).read_bytes()
    manifest[rel] = hashlib.sha256(raw).hexdigest()
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def write(name, keys, rows):
    with (HERE / (name + ".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(
            f, keys.split(), extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in writer.fieldnames})


keys = "task_id init_idx seed "
base = "p255_fair_ablation/"
spatial = read(base + "episodes.jsonl") + read("p258_p1c_jepa_10seeds/episodes.jsonl")
write("spatial", keys + "arm success wrong_bowl total_steps t0_correct", spatial)
loc = read(base + "t0_libero_spatial_500.jsonl")
for r in loc:
    r["target_x"], r["target_y"] = r["audit_gt"]["target"]
    r["correct"] = int(r["audit_correct"])
    r["other_present"] = int(r["other_box"][4] >= 0.5)
    r["other_x"], r["other_y"] = r["other_box"][:2]
    r["projected_other_x"], r["projected_other_y"] = r["audit_gt"]["other"]
    r["alternate_error"] = (
        sum((x - y) ** 2 for x, y in zip(r["other_box"][:2], r["audit_gt"]["target"]))
        ** 0.5
    )
write(
    "localization",
    "task_id init_idx target_x target_y correct alternate_error ms other_present other_x other_y projected_other_x projected_other_y",
    loc,
)
cf = read("p257_p1a_cf_horizon/episodes.jsonl")
write(
    "counterfactual",
    keys + "cond t0_correct other_ok crop_cx0 crop_cy0 success wrong_bowl",
    (r for r in cf if "cond" in r),
)
write("horizon", keys + "arm success_300 success_600", (r for r in cf if "arm" in r))
write(
    "center_ablation",
    keys + "arm success wrong_bowl",
    read("p258_p1b_center_controls/episodes.jsonl"),
)
write(
    "object",
    keys + "exp_tag success",
    (
        r
        for r in read("p257_p0_object_causal/episodes.jsonl")
        if r["exp_tag"].startswith("P03_")
    ),
)
write(
    "paired_intervention",
    keys + "cond success wrong_lift",
    (
        r
        for cond in ("A_orig", "B_full", "C_pos")
        for r in read("p1224_p0_abc/p0b_" + cond + ".jsonl")
    ),
)
export(read, write, loc, spatial)

(HERE / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n")
