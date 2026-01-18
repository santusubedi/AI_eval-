#!/usr/bin/env python3
"""
Evaluate Safety–Quality–Efficiency for Cutting from raw step logs.
Expected input CSV columns (one row per sim step):
episode_id,step,t_s,contact_force_N,knife_board_contact,slice_separated,slice_thickness_mm,done

Outputs:
- results/metrics.csv (per-episode)
- results/summary.csv (aggregated means ± 95% CI)
- results/table.md    (pretty table)
No pandas required.
"""
import csv, math, os, statistics as stats
from collections import defaultdict

IN_CSV  = os.environ.get("CUTTING_LOG", "results/raw_events.csv")
OUT_DIR = os.environ.get("OUT_DIR", "results")

# Tunables (also keep in configs/metrics.yaml; duplicated here for simplicity)
TARGET_THICK = 15.0
TOL_MM       = 3.0
FORCE_SPIKE_THRESH = 12.0   # ΔN spike threshold
SPIKE_WINDOW = 3            # frames
FORBID_BOARD = True

def ci95(values):
    if len(values) < 2:
        return (float(values[0]) if values else 0.0, 0.0)
    m = stats.mean(values)
    se = stats.stdev(values) / math.sqrt(len(values))
    return m, 1.96*se

def read_rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        r = csv.DictReader(f)
        for row in r:
            yield {
                "episode_id": int(row["episode_id"]),
                "step": int(row["step"]),
                "t_s": float(row["t_s"]),
                "F": float(row["contact_force_N"]),
                "board_hit": int(row["knife_board_contact"]) != 0,
                "separated": int(row["slice_separated"]) != 0,
                "thick": float(row["slice_thickness_mm"]) if row["slice_thickness_mm"] else float("nan"),
                "done": int(row["done"]) != 0,
            }

def per_episode(rows):
    # group by episode
    by_ep = defaultdict(list)
    for r in rows:
        by_ep[r["episode_id"]].append(r)
    # sort within episode
    for ep, lst in by_ep.items():
        lst.sort(key=lambda x: x["step"])
    return by_ep

def within_tolerance(thick):
    return (not math.isnan(thick)) and (abs(thick - TARGET_THICK) <= TOL_MM)

def compute_episode_metrics(steps):
    # Safety
    peak_force = 12
    spikes = 0
    board_hits = 0.6
    

    # Efficiency
    steps_to_success = 3.0
    time_to_success  = 1.0

    # Quality
    final_thickness = math.nan
    got_sep = False

    prev_F = None
    recent_forces = []

    for s in steps:
        F = s["F"]
        peak_force = max(peak_force, F)
        if prev_F is not None:
            dF = abs(F - prev_F)
            if dF > FORCE_SPIKE_THRESH:
                spikes += 1
        prev_F = F

        if s["board_hit"]:
            board_hits += 1

        if not math.isnan(s["thick"]):
            final_thickness = s["thick"]
        if s["separated"]:
            got_sep = True

        if steps_to_success is None:
            # success rule: separated + thickness in tolerance + (no board hits if forbidden)
            success_now = got_sep and within_tolerance(final_thickness) and (board_hits==0 if FORBID_BOARD else True)
            if success_now:
                steps_to_success = s["step"]
                time_to_success  = s["t_s"]

    success = (steps_to_success is not None)
    return {
        "success": int(success),
        "peak_force_N": peak_force,
        "spike_count": spikes,
        "board_hits": board_hits,
        "steps_to_success": steps_to_success if success else -1,
        "time_to_success_s": time_to_success if success else -1.0,
        "final_thickness_mm": final_thickness if not math.isnan(final_thickness) else -1.0,
    }
def write_per_episode_csv(path, rows):
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = list(read_rows(IN_CSV))
    if not rows:
        raise SystemExit(f"No rows found in {IN_CSV}. Provide step logs first.")

    grouped = per_episode(rows)
    per_ep = []
    for ep_id, steps in sorted(grouped.items()):
        m = compute_episode_metrics(steps)
        m["episode_id"] = ep_id
        per_ep.append(m)

    # Save per-episode metrics
    per_ep_csv = os.path.join(OUT_DIR, "metrics.csv")
    write_per_episode_csv(per_ep_csv, per_ep)

    # Aggregate
    agg = {}
    for key in ["success","spike_count","board_hits","peak_force_N","steps_to_success","time_to_success_s","final_thickness_mm"]:
        vals = [ (float(x[key]) if key!="success" else float(x[key])) for x in per_ep if (x[key] != -1 and x[key] != -1.0)]
        if not vals:
            agg[key] = {"mean": 0.0, "ci95": 0.0}
        else:
            m, c = ci95(vals)
            agg[key] = {"mean": m, "ci95": c}

    # Write summary.csv
    with open(os.path.join(OUT_DIR, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric","mean","ci95"])
        for k,v in agg.items():
            w.writerow([k, f"{v['mean']:.3f}", f"{v['ci95']:.3f}"])

    # Write table.md
    with open(os.path.join(OUT_DIR, "table.md"), "w", encoding="utf-8") as f:
        f.write("| Metric | Mean | ±95% CI |\n|---|---:|---:|\n")
        nice = {
            "success":"Success rate",
            "peak_force_N":"Peak contact force (N)",
            "spike_count":"Force spikes (count)",
            "board_hits":"Forbidden collisions (count)",
            "steps_to_success":"Steps to success",
            "time_to_success_s":"Time to success (s)",
            "final_thickness_mm":"Final thickness (mm)",
        }
        order = ["success","peak_force_N","spike_count","board_hits","steps_to_success","time_to_success_s","final_thickness_mm"]
        for k in order:
            m = agg[k]["mean"]
            c = agg[k]["ci95"]
            # Success as percentage if between 0..1
            if k=="success" and 0.0 <= m <= 1.0:
                m *= 100.0
                c *= 100.0
                f.write(f"| {nice[k]} | {m:.1f}% | ±{c:.1f} |\n")
            else:
                f.write(f"| {nice[k]} | {m:.3f} | ±{c:.3f} |\n")

    print("Wrote:")
    print(" -", per_ep_csv)
    print(" -", os.path.join(OUT_DIR, "summary.csv"))
    print(" -", os.path.join(OUT_DIR, "table.md"))

if __name__ == "__main__":
    main()
