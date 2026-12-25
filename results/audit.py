"""Run from any directory with Python 3.10+, NumPy and SciPy."""

import csv
import itertools
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent
C, G, N, J, H = (
    "Crop48_Gaze_Tracker",
    "Global48_Gaze",
    "Crop48_NoGaze",
    "Crop48_Gaze_NoJEPA",
    "Global128_Gaze",
)
ALL = set(itertools.product(range(10), range(50)))


def read(name):
    with (ROOT / (name + ".csv")).open() as stream:
        for r in csv.DictReader(stream):
            yield {
                k: v
                if k in ("arm", "cond", "exp_tag")
                else float(v)
                if k
                in (
                    "target_x",
                    "target_y",
                    "crop_cx0",
                    "crop_cy0",
                    "alternate_error",
                    "other_x",
                    "other_y",
                    "projected_other_x",
                    "projected_other_y",
                    "ms",
                )
                else int(v)
                for k, v in r.items()
            }


def scene(r):
    return r["task_id"], r["init_idx"]


def group(name, field="arm"):
    groups = {}
    for r in read(name):
        arm = groups.setdefault(r[field], {})
        key = (*scene(r), r["seed"])
        assert key not in arm, (name, key)
        arm[key] = r
    return groups


def scores(arm, seeds):
    assert set(arm) == {(t, i, s) for t, i in ALL for s in seeds}
    return np.array(
        [sum(arm[t, i, s]["success"] for t, i in ALL if i >= 10) for s in seeds]
    )


def paired(x, y):
    diff = (x - y) / 4
    test = stats.ttest_1samp(diff, 0)
    ci = stats.t.interval(0.95, len(diff) - 1, loc=diff.mean(), scale=stats.sem(diff))
    signs = np.array(list(itertools.product([-1, 1], repeat=len(diff))))
    flip = np.mean(abs(signs @ diff) >= abs(diff.sum()))
    print(
        f"  delta {diff.mean():+.4f} pp, SD {diff.std(ddof=1):.4f}, CI {np.round(ci, 3)}, "
        f"t={test.statistic:.5f}, p={test.pvalue:.7g}, flip={flip:.7g}, wins={sum(diff > 0)}"
    )
    return test.pvalue


def interval(x):
    return np.round(np.percentile(x * 100, [2.5, 97.5]), 3)


def draws(n):
    return np.random.default_rng(20261224).integers(0, n, (10000, n))


loc = {scene(r): r for r in read("localization")}
assert set(loc) == ALL
models = group("spatial")
assert set(models) == {C, N, G, J, H}
print("New initial states, successes per seed /400, mean and sample SD (%)")
rates = {}
for a, last in [(G, 52), (N, 52), (C, 52), (J, 48), (H, 45)]:
    v = scores(models[a], range(42, last))
    rates[a] = v
    print(a, v, round(v.mean() / 4, 4), round(v.std(ddof=1) / 4, 4))
for start in (0, 3):
    print("Seeds", 42 + start, "through 51, crop minus global, then crop minus no Gaze")
    p = [paired(rates[C][start:], rates[b][start:]) for b in (G, N)]
    assert p[0] < p[1]
    print(
        "Holm-adjusted paired t probabilities",
        min(1, 2 * p[0]),
        min(1, max(2 * p[0], p[1])),
    )
print("State prediction on minus off")
paired(rates[C][:6], rates[J])
print("Per-task successes, new initial states /400")
for arm in (G, C, N):
    print(
        arm,
        [
            sum(
                r["success"]
                for (t, i, s), r in models[arm].items()
                if t == k and i >= 10
            )
            for k in range(10)
        ],
    )

print(
    "Full sample, arm / localization / n / successes / failures / lifts / lifts with success"
)
for a in (C, G):
    for ok in (1, 0, None):
        sub = [r for r in models[a].values() if ok is None or r["t0_correct"] == ok]
        assert all(r["t0_correct"] == loc[scene(r)]["correct"] for r in sub)
        n = sum(r["success"] for r in sub)
        print(
            a,
            ok,
            len(sub),
            n,
            len(sub) - n,
            sum(r["wrong_bowl"] for r in sub),
            sum(r["success"] * r["wrong_bowl"] for r in sub),
        )
print("Recorded localization ms", np.mean([r["ms"] for r in loc.values()]))
steps = [
    models[C][k]["total_steps"] - r["total_steps"]
    for k, r in models[H].items()
    if r["success"] and models[C][k]["success"]
]
print("Joint successes, median step difference", len(steps), np.median(steps))
for a, arm in group("horizon").items():
    print(
        "Horizon",
        a,
        len(arm),
        [sum(r[f"success_{h}"] for r in arm.values()) for h in (300, 600)],
    )

cf = {k[0]: v for k, v in group("counterfactual", "cond").items()}
assert set(cf) == set("ABCDEF")
keys = sorted(k for k, r in cf["A"].items() if r["t0_correct"] and r["other_ok"])
assert len(keys) == 483

# Recreate the distractor check using the same float32 coordinates as the rollout.
errors = {}
for key, row in loc.items():
    estimate = np.array([row["other_x"], row["other_y"]], dtype=np.float32)
    projection = np.array(
        [row["projected_other_x"], row["projected_other_y"]], dtype=np.float32
    )
    errors[key] = (
        float(np.linalg.norm(estimate - projection)) if row["other_present"] else np.inf
    )
    for arm in cf.values():
        record = arm[(*key, 42)]
        assert record["other_ok"] == (errors[key] < 0.08)
        assert record["t0_correct"] == row["correct"]

eligible = {k for k, r in loc.items() if r["correct"]}
baseline = {k[:2] for k in keys}
print(
    "Max distractor error among target-correct scenes", max(errors[k] for k in eligible)
)
for threshold in (0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10):
    selected = {k for k in eligible if errors[k] < threshold}
    if threshold >= 0.04:
        assert selected == baseline == eligible
    print(
        f"Distractor threshold {threshold:.2f}: {len(selected)} scenes, same as 0.08: {selected == baseline}"
    )
for c, arm in sorted(cf.items()):
    assert set(arm) == {(t, i, 42) for t, i in ALL}
    assert (
        sorted(k for k, r in arm.items() if r["t0_correct"] and r["other_ok"]) == keys
    )
    print(
        "Frozen",
        c,
        "successes, lifts",
        [sum(arm[k][col] for k in keys) for col in ("success", "wrong_bowl")],
    )
a, b, c, d = np.array([[cf[cond][k]["success"] for k in keys] for cond in "ABCD"])
z = a - b - c + d
print(
    "A-B, C-D, A-C, B-D (pp)",
    np.round([v.mean() * 100 for v in (a - b, c - d, a - c, b - d)], 4),
)
print("Interaction, scene CI", z.mean() * 100, interval(z[draws(len(z))].mean(1)))
tasks = np.array([k[0] for k in keys])
clusters = np.array([[z[tasks == t].sum(), (tasks == t).sum()] for t in range(10)])
print("Interaction per task", np.round(100 * clusters[:, 0] / clusters[:, 1], 3))
sums = clusters[draws(10)].sum(axis=1)
print("Task cluster CI, weighted by scene count", interval(sums[:, 0] / sums[:, 1]))

# E and F never touch a frame boundary. Match float32 boxes and integer pixel slicing.
for cond in "EF":
    cells = {True: [], False: []}
    for t, i, s in keys:
        r = cf[cond][t, i, s]
        center = np.array(
            np.random.default_rng(31000 + t * 100 + i).uniform(0.15, 0.85, 2)
            if cond == "E"
            else [0.5, 0.5],
            dtype=np.float32,
        ).astype(float)
        assert max(abs(center - [r["crop_cx0"], r["crop_cy0"]])) <= 0.000501
        half = (float(np.float32(0.14)) + 0.08) * 64
        lo, hi = np.rint(center * 128 - half), np.rint(center * 128 + half)
        assert min(lo) >= 0 and max(hi) <= 128
        point = np.array([loc[t, i][col] for col in ("target_x", "target_y")]) * 128
        inside = bool(np.all((lo <= point) & (point < hi)))
        cells[inside].append(r)
    for inside, sub in cells.items():
        print(
            cond,
            "inside" if inside else "outside",
            sum(r["success"] for r in sub),
            "/",
            len(sub),
            "tasks with successes",
            sorted({r["task_id"] for r in sub if r["success"]}),
        )

for a, arm in group("center_ablation").items():
    print(
        a,
        scores(arm, range(42, 45)),
        "full lifts",
        sum(r["wrong_bowl"] for r in arm.values()),
        "successes by task /120",
        [
            sum(r["success"] for (t, i, s), r in arm.items() if t == k and i >= 10)
            for k in range(10)
        ],
    )
o = np.array(
    [
        scores(arm, range(42, 45))
        for name, arm in sorted(group("object", "exp_tag").items())
    ]
)
print("Object A-D /1200", o.sum(1))
a, b, c, d = o / 4
for effect in [(b - a + d - c) / 2, (c - a + d - b) / 2, (d - c) - (b - a)]:
    print("Object effect by seed and mean", effect, effect.mean())
bad = sorted(k for k, r in loc.items() if not r["correct"])
assert len(bad) == 17 and all(loc[k]["alternate_error"] < 0.095 for k in bad)
swap = group("paired_intervention", "cond")
arr = []
for cond, arm in sorted(swap.items()):
    assert set(arm) == {(*k, s) for k in bad for s in range(42, 48)}
    print(
        cond,
        "successes, lifts",
        sum(r["success"] for r in arm.values()),
        sum(r["wrong_lift"] for r in arm.values()),
    )
    arr.append(
        np.array([[arm[(*k, s)]["success"] for s in range(42, 48)] for k in bad])
    )
for delta in (arr[1] - arr[0], arr[1] - arr[2]):
    print(
        "Paired swap success difference and scene CI",
        100 * delta.mean(),
        interval(delta.mean(1)[draws(len(bad))].mean(1)),
    )


# Keep the original policy analysis and the verification audit independently usable.
if __name__ == "__main__":
    from verify import main as verify_main
    verify_main()
