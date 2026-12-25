"""Recompute P4-A, P4-C, P5 and matched gate comparisons from event rows."""

import csv
import math
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, fisher_exact

HERE = Path(__file__).resolve().parent
SEEDS = range(42, 48)


def index(table, fields):
    out = {}
    with (HERE / ("verification_" + table + ".csv")).open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = tuple(row[k] for k in fields)
            if len(key) == 1:
                key = key[0]
            if key in out:
                raise ValueError(f"Duplicate {table} key {key}")
            out[key] = row
    return out


def point(row, prefix):
    return tuple(float(row[prefix + axis]) for axis in "xy")


def hits(row, box):
    b = point(row, box)
    return row["valid"] == "1" and math.dist(b, point(row, "t")) < min(
        0.095, math.dist(b, point(row, "o"))
    )


def edge(row):
    a, b = point(row, "a"), point(row, "b")
    return min(a[0], 1 - a[0], b[0], 1 - b[0]) < 0.14 or math.dist(a, b) < 0.16


def change(base, alt):
    # Each missing binary outcome can be either 0 or 1, including missing originals.
    return tuple(
        (int(alt[k]) if alt else end) - (int(base[k]) if base else 1 - end)
        for k in ("success", "lift")
        for end in (0, 1)
    )


def matched(a, b):
    return all(a[h] and a[h] == b[h] for h in ("init_hash", "obs_hash"))


def report(label, population, gate, visual="corner", mode="slow", exact=False):
    selected = population & gate
    flips, stops = set(), set()
    ms = 0.0
    trunc = calls = 0
    for s in sorted(selected):
        if mode in ("fast", "cascade"):
            r = review[s, visual + "_fast"]
            calls += 1
            ms += float(r["ms"])
        if mode == "slow" or (
            mode == "cascade" and r["choice"] in ("ORIG_OTH", "UNCERTAIN")
        ):
            r = review[s, visual + "_slow"]
            ms += float(r["ms"])
            calls += 1
            trunc += r["finish"] == "length"
        if r["choice"] == "ORIG_OTH":
            flips.add(s)
        elif r["choice"] == "UNCERTAIN" and mode != "cascade":
            stops.add(s)
    repaired = {s for s in flips & errors if hits(scenes[s], "b")}
    bounds = np.zeros(4, dtype=int)
    strict = np.zeros(4, dtype=int)
    n_exact = 0
    for s in flips | stops:
        for seed in SEEDS:
            a = rolls.get((s, str(seed), "orig"))
            b = (
                rolls.get((s, str(seed), "flip"))
                if s in flips
                else dict(success=0, lift=0)
            )
            delta = change(a, b)
            bounds += delta
            if s in flips and a and b and matched(a, b):
                n_exact += 1
                strict += delta
    lo, hi, wl, wh = bounds.tolist()
    if mode != "fast":
        assert lo == hi and wl == wh, (label, bounds)

    def fmt(x, y):
        return f"{x:+}" if x == y else f"[{x:+},{y:+}]"

    n_err = len(population & support & errors)
    repair_rate = f"{len(repaired)}/{n_err}" if n_err else "NA"
    print(
        f"{label:18} {visual:6} {mode:7} n={len(population)} gate={len(selected)} "
        f"calls={calls} ms={ms / len(population):.1f} trunc={trunc} stop={len(stops)} "
        f"rep={repair_rate} "
        f"ff={len(flips - errors)}/{len(selected - errors)} "
        f"dSuccess={fmt(lo, hi)} dLift={fmt(wl, wh)}"
    )
    if exact:
        print(
            f"  strict pairs {n_exact}/{6 * len(flips)}: {strict[0]:+} / {strict[2]:+}"
        )
    return flips, tuple(bounds.tolist())


def random_gate(ids):
    # Keep original acquisition file order to reproduce the frozen random draws.
    ordered = [s for s in scenes if s in ids]
    k = len(ids & geometric)
    rows = []
    for s in ordered:
        flip = review[s, "corner_slow"]["choice"] == "ORIG_OTH"
        delta = np.zeros(4, dtype=int)
        if flip:
            for seed in SEEDS:
                delta += change(
                    rolls[s, str(seed), "orig"], rolls[s, str(seed), "flip"]
                )
        rows.append(
            [
                int(flip and s in errors and hits(scenes[s], "b")),
                int(flip and s not in errors),
                delta[0],
                delta[2],
            ]
        )
    vals = np.array(rows)
    rng = np.random.default_rng(20261225)
    draws = np.array(
        [vals[rng.choice(len(ids), k, replace=False)].sum(0) for _ in range(1000)]
    )
    print(
        "  random mean repairs, false flips, dSuccess, dLift",
        draws.mean(0),
        "dSuccess central 95% of draws",
        np.percentile(draws[:, 2], [2.5, 97.5]),
    )
    counts = [
        [len(g & errors), len(g - errors)] for g in (ids & geometric, ids - geometric)
    ]
    print("  risk table", counts, "Fisher two-sided %.6f" % fisher_exact(counts)[1])


def paired_outcomes(ids):
    for mode in ("orig", "flip"):
        rr = [rolls[s, str(i), mode] for s in ids for i in SEEDS]
        print(
            " ",
            mode,
            len(rr),
            "success/lift",
            *(sum(int(r[k]) for r in rr) for k in ("success", "lift")),
        )


def main():
    global scenes, review, rolls, errors, support, geometric
    if not __debug__:
        raise RuntimeError("Run without -O to enable integrity checks")
    scenes = index("scenes", ["scene"])
    review = index("reviews", ["scene", "arm"])
    rolls = index("rollouts", ["scene", "seed", "mode"])
    assert (len(scenes), len(review), len(rolls)) == (1310, 3840, 6744)
    assert all(hits(r, "a") == bool(int(r["correct"])) for r in scenes.values())
    assert all(
        s in scenes
        and int(i) in SEEDS
        and m in ("orig", "flip")
        and r["success"] in ("0", "1")
        and r["lift"] in ("0", "1")
        for (s, i, m), r in rolls.items()
    )
    assert all(
        len({i for i in SEEDS if (s, str(i), m) in rolls}) == 6 for s, _, m in rolls
    )
    for (s, arm), r in review.items():
        assert s in scenes and r["choice"] in {
            "ORIG_TGT",
            "ORIG_OTH",
            "UNCERTAIN",
            "PARSE_FAILED",
        }
        if arm.endswith("fast"):
            assert review[s, arm.replace("fast", "slow")]["image"] == r["image"]
    errors = {s for s, r in scenes.items() if not hits(r, "a")}
    support = {
        s
        for s, r in scenes.items()
        if " on " in r["instruction"].lower().split(" and place")[0]
    }
    geometric = {s for s in support if edge(scenes[s])}
    fixed = {s for s, r in scenes.items() if int(r["task"]) in (3, 7, 9)}
    dev, p2, p3, conf, p5 = [
        {s for s, r in scenes.items() if r["cohort"] == c}
        for c in ("Dev", "P2-C", "P3-C", "P4-C", "P5")
    ]
    assert list(map(len, (dev, p2, p3, conf, p5))) == [500, 240, 210, 200, 160]
    assert len({scenes[s]["state"] for s in p2 | p3 | conf | p5} - {""}) == 810
    assert {s for s, arm in review if s in conf} == conf & geometric
    selection = dev | p2 | p3
    natural = {
        s
        for s, r in scenes.items()
        if r["split"] in ("dev", "p2_main_200", "p3c_nat_150", "p4c_frozen_200")
    }
    print("\nP3-A | markers on 200 development support scenes")
    for arm in (
        "box_slow",
        "corner_slow",
        "box_box_slow",
        "box_clean_slow",
        "zoom_slow",
    ):
        group = dev & support
        flips = {s for s in group if review[s, arm]["choice"] == "ORIG_OTH"}
        print(
            arm,
            "repairs/false flips/truncations",
            sum(hits(scenes[s], "b") for s in flips & errors),
            len(flips - errors),
            sum(review[s, arm]["finish"] == "length" for s in group),
            "mean ms / tokens",
            *(
                round(
                    sum(float(review[s, arm][k]) for s in sorted(group)) / len(group), 1
                )
                for k in ("ms", "tokens")
            ),
        )
    print("\nP4-A | 950 selection scenes. Denominator for repairs = support errors.")
    print(
        "Natural scenes, geometry vs fixed disagreements",
        len(natural),
        len(natural & (fixed ^ geometric)),
    )
    for name, gate in (("edge", geometric), ("support", support)):
        for v in ("corner", "zoom"):
            for mode in ("fast", "slow", "cascade"):
                report(name, selection, gate, v, mode)
                for d in (dev, p2, p3):
                    report("  " + scenes[min(d)]["cohort"], d, gate, v, mode)
    report("fixed post hoc", selection, fixed)
    report(
        "P2-C main",
        {s for s in p2 if scenes[s]["split"] == "p2_main_200"},
        geometric,
        exact=True,
    )
    report("P2-C + P3-C", p2 | p3, geometric, exact=True)
    for name, ids in (("P2-C strict", p2), ("P3-C strict", p3), ("P4-C strict", conf)):
        flips, _ = report(name, ids, geometric, exact=True)
    assert flips == conf & errors
    assert all(
        matched(rolls[s, str(i), "orig"], rolls[s, str(i), "flip"])
        for s in flips
        for i in SEEDS
    )
    print(
        "  errors by task",
        [
            (t, sum(scenes[s]["task"] == t for s in flips))
            for t in sorted({scenes[s]["task"] for s in flips})
        ],
    )
    paired_outcomes(flips)
    ci = binomtest(len(flips), len(conf & errors)).proportion_ci()
    print(f"  exact scene CI [{ci.low:.6f}, {ci.high:.6f}]")
    report("edge + P4-C", selection | conf, geometric)
    report("unseen", p2 | p3 | conf, geometric, exact=True)
    print("\nP5 | within-task layout test")
    balanced = {s for s in p5 if scenes[s]["split"] == "p5_balanced_120"}
    assert len(balanced) == 120 and p5 <= support
    assert all(review[s, "corner_slow"]["choice"] != "UNCERTAIN" for s in p5)
    for group in sorted({(scenes[s]["task"], scenes[s]["regime"]) for s in p5}):
        ids = {s for s in p5 if (scenes[s]["task"], scenes[s]["regime"]) == group}
        print(
            group,
            "n, triggers, errors",
            len(ids),
            len(ids & geometric),
            len(ids & errors),
        )
    for population in (balanced, p5):
        report("edge", population, geometric)
        report("fixed", population, fixed)
        flips, _ = report("support", population, support, exact=True)
        random_gate(population)
    assert all(
        matched(rolls[s, str(i), "orig"], rolls[s, str(i), "flip"])
        for s in flips
        for i in SEEDS
    )
    paired_outcomes(flips & errors)
    print("P5 false flips", sorted(flips - errors))
    paired_outcomes(flips - errors)
    print("\nMatched comparison excluding P4-C")
    common = selection | p5
    print(
        "All errors, support errors",
        len(common & errors),
        len(common & support & errors),
    )
    report("edge", common, geometric)
    fx, fx_delta = report("fixed", common, fixed)
    sup, sup_delta = report("support", common, support)
    extra = common & (support - fixed)
    assert fixed <= support and {scenes[s]["task"] for s in extra} == {"5"}
    assert sup & errors == fx & errors == support & common & errors
    assert not extra & errors
    print(
        "T5 extra reviews, errors, flips",
        len(extra),
        len(extra & errors),
        sorted(sup - fx),
    )
    for name, d in (("Dev", dev), ("P2-C", p2), ("P3-C", p3), ("P5", p5)):
        report("T5 " + name, d & extra, support)
    _, delta = report("T5 total", extra, support)
    assert np.array_equal(np.subtract(sup_delta, fx_delta), delta)


if __name__ == "__main__":
    main()
