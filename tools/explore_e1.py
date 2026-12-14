#!/usr/bin/env python3
"""Exploratory follow-up E1 of Scrambled Brains (scrambled-brains PREREGISTRATION.md section 10, entry 2, 2026-12-13): readouts
screened on each brain beyond R3. Not part of the preregistered test.

Rides (ride-readout.sbatch, top-32 or random-32 plus the 12-group lane channel, 60 generations, 4.5 m/s, GPU, 340 min cap, as the
secondary design in tools/submit_secondary.py): R3.5 (draw 1, scale 0.47) and R5 (draw 1, scale 2.0), CEM seeds 211 to 215; R4
(draw 1, scale 1.2), seeds 212 to 215; random-32 on R0, READOUT_SEED 3 to 7, CEM seed 211. Replays (tools/heldout.py, condition
seed201): every top-32 and random-32 plus lane decoder at 4.5 m/s, old and new. tools/submit_serial.py queues both after
everything else, the replays of decoders that exist first, then each ride followed by its replay.

    python3 tools/explore_e1.py            the table of what is done (last generation and replay, per decoder and per group)
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import submit_secondary as ss  # noqa: E402

SEEDS = ss.SEEDS
CONDITION = "seed201"


def rides():
    """The 19 E1 rides: (job name, sbatch arguments, environment, cem.json), in queue order."""
    out = [ss.readout("4.5", s, "r35_s1", "topk") for s in SEEDS]
    out += [ss.readout("4.5", s, "r5_s1", "topk", ws="2") for s in SEEDS]
    out += [ss.readout("4.5", s, "r4_s1", "topk", ws="1.2") for s in SEEDS[1:]]
    out += [ss.readout("4.5", 211, "r0", "randk", rseed=r) for r in range(3, 8)]
    return out


def groups():
    """{group: [cem.json, ...]} of every decoder E1 replays, old and new."""
    top = lambda tag, s: ss.RESULTS / tag / "top32_lane12" / f"v4.5_s{s}" / "cem.json"  # noqa: E731
    g = {"R0 top-32": [top("r0", s) for s in SEEDS]}
    for r in ("r1", "r2", "r3"):
        g[f"{r.upper()} top-32"] = [top(f"{r}_s{d}", 211) for d in (3, 4, 5)]
    g["R3.5 top-32"] = [top("r35_s1", s) for s in SEEDS]
    g["R4 top-32"] = [top("r4_s1_w1.2", s) for s in SEEDS]
    g["R5 top-32"] = [top("r5_s1_w2", s) for s in SEEDS]
    g["R0 random-32"] = [ss.RESULTS / "r0" / f"rand32_r{r}_lane12" / "v4.5_s211" / "cem.json" for r in range(8)]
    return g


def replay_name(cem):
    p = Path(cem).parent
    return f"ho-e1-{p.parent.parent.name}-{p.parent.name}-{p.name}"


def replay_file(cem):
    return Path(cem).parent / "heldout" / f"{CONDITION}.json"


def table():
    rows, med = [], {}
    for name, cems in groups().items():
        last, rep = [], []
        for cem in cems:
            if ss.generations(cem) >= ss.GENS:
                last.append(json.load(open(cem))["history"][-1]["upright_mean"])
            if replay_file(cem).exists():
                rep.append(json.load(open(replay_file(cem)))["outcome"]["upright_mean"])
        med[name] = statistics.median(rep) if rep else None
        rows.append(f"| {name} | {len(last)}/{len(cems)} | " + (f"{statistics.median(last):.2f}" if last else "") + f" | {len(rep)}/{len(cems)} | "
                    + (f"{med[name]:.2f}" if rep else "") + " | " + ", ".join(f"{x:.2f}" for x in rep) + " |")
    print("| Group | Searches done | Last generation, median (s) | Replays done | Replay, median (s) | Replays (s) |\n|---|---|---|---|---|---|")
    print("\n".join(rows))
    rnd, r0 = med["R0 random-32"], med["R0 top-32"]
    if rnd is not None:
        for g in ("R3.5 top-32", "R4 top-32", "R5 top-32"):
            if med[g] is not None:
                print(f"signal, {g}: {med[g]:.2f} s against random-32 {rnd:.2f} s -> {'above' if med[g] > rnd else 'not above'}")
    if r0 is not None and med["R3.5 top-32"] is not None:
        print(f"break: R3.5 at {med['R3.5 top-32'] / r0:.0%} of R0 top-32 ({r0:.2f} s) -> {'survives' if med['R3.5 top-32'] < 0.7 * r0 else 'does not survive'} (bound 70%)")
    print("(final readings only once every group has all its replays)")


if __name__ == "__main__":
    import os
    os.chdir(Path(__file__).resolve().parent.parent)
    table()
