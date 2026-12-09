"""Repeatable experiments: compare AI configurations over N seeded runs.
Usage: python experiments.py [runs]   -> results/raw_results.csv, summary.csv, charts"""
import csv, os, statistics, sys
from config import SimConfig
from simulation import Simulation

CONFIGS = {   # each row = one development iteration / ablation
    "V0 baseline (naive John, no T-800, greedy T-1000)": ("naive", "passive", "greedy"),
    "V1 + utility-based John": ("utility", "passive", "greedy"),
    "V2 + T-800 follows John": ("utility", "follow", "greedy"),
    "V3 + T-800 tactical FSM": ("utility", "full", "greedy"),
    "V4 + adaptive T-1000": ("utility", "full", "adaptive"),
}


def run_all(runs=100, out="results"):
    os.makedirs(out, exist_ok=True)
    rows = []
    for name, (jm, tm, em) in CONFIGS.items():
        for seed in range(runs):
            m = Simulation(SimConfig(seed=seed, john_mode=jm, t800_mode=tm, t1000_mode=em)).run()
            rows.append({"config": name, "seed": seed, **m})
    with open(f"{out}/raw_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    return rows


def mean_sd(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "n/a"
    return f"{statistics.mean(vals):.1f}±{statistics.pstdev(vals):.1f}"


def summarise(rows, out="results"):
    lines = []
    header = ["config", "n", "escape%", "john_dead%", "t1000_dead%", "timeout%", "steps",
              "john_hp", "encounters", "detect_t", "t800_delay", "t800_dmg"]
    for name in CONFIGS:
        r = [x for x in rows if x["config"] == name]
        n = len(r)
        pct = lambda o: f"{100 * sum(x['outcome'] == o for x in r) / n:.0f}"
        lines.append([name, n, pct("JOHN_ESCAPED"), pct("JOHN_ELIMINATED"), pct("T1000_ELIMINATED"),
                      pct("TIMEOUT"), mean_sd([x["steps"] for x in r]),
                      mean_sd([x["john_health"] for x in r]), mean_sd([x["encounters"] for x in r]),
                      mean_sd([x["t1000_detection_time"] for x in r]),
                      mean_sd([x["t800_intervention_delay"] for x in r]),
                      mean_sd([x["t800_damage_dealt"] for x in r])])
    with open(f"{out}/summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(lines)
    print(" | ".join(header))
    for l in lines:
        print(" | ".join(map(str, l)))


def charts(rows, out="results"):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed - skipping charts")
        return
    names = list(CONFIGS)
    short = [n.split(" ")[0] for n in names]
    outs = ["JOHN_ESCAPED", "JOHN_ELIMINATED", "T1000_ELIMINATED", "TIMEOUT"]
    bottom = [0] * len(names)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for o in outs:
        vals = []
        for n in names:
            r = [x for x in rows if x["config"] == n]
            vals.append(100 * sum(x["outcome"] == o for x in r) / len(r))
        ax.bar(short, vals, bottom=bottom, label=o)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_ylabel("% of runs")
    ax.set_title("Outcome distribution by AI version")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(f"{out}/outcomes.png", dpi=150)
    fig2, ax2 = plt.subplots(figsize=(8, 4.5))
    ax2.boxplot([[x["john_health"] for x in rows if x["config"] == n] for n in names])
    ax2.set_xticklabels(short)
    ax2.set_ylabel("John final health")
    ax2.set_title("John final health by AI version")
    fig2.tight_layout()
    fig2.savefig(f"{out}/john_health.png", dpi=150)
    print("charts saved in", out)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    data = run_all(n)
    summarise(data)
    charts(data)
