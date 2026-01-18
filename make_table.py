#!/usr/bin/env python3
"""
Combine multiple summary.csv files into one markdown comparison table.
Usage:
  python scripts/make_table.py results/bc/summary.csv results/ppo/summary.csv
"""
import sys, csv, os

def read_summary(path):
    out = {}
    with open(path, newline='', encoding='utf-8') as f:
        r = csv.DictReader(f)
        for row in r:
            out[row["metric"]] = (row["mean"], row["ci95"])
    return out

def main():
    if len(sys.argv) < 2:
        print("Provide one or more summary.csv paths")
        return
    names = [os.path.basename(os.path.dirname(p)) or os.path.basename(p) for p in sys.argv[1:]]
    summaries = [read_summary(p) for p in sys.argv[1:]]
    metrics = ["success","peak_force_N","spike_count","board_hits","steps_to_success","time_to_success_s","final_thickness_mm"]

    print("| Metric | " + " | ".join(names) + " |")
    print("|---" + "|---" * len(names) + "|")
    for m in metrics:
        row = [m]
        for s in summaries:
            mean = s.get(m, ("0","0"))[0]
            ci   = s.get(m, ("0","0"))[1]
            row.append(f"{mean} ± {ci}")
        print("| " + " | ".join(row) + " |")

if __name__ == "__main__":
    main()
