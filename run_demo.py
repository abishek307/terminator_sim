"""Headless demo: run one seeded game, print decision trace and save logs.
Usage: python run_demo.py [seed] [john_mode] [t800_mode] [t1000_mode]"""
import csv, sys
from config import SimConfig
from simulation import Simulation

a = sys.argv[1:]
cfg = SimConfig(seed=int(a[0]) if a else 0, john_mode=a[1] if len(a) > 1 else "utility",
                t800_mode=a[2] if len(a) > 2 else "full",
                t1000_mode=a[3] if len(a) > 3 else "adaptive", log=True)
sim = Simulation(cfg)
m = sim.run()
for r in sim.decision_log[:30]:
    print(r)
print("...\nMETRICS:", m)
with open("decision_log.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=sim.decision_log[0].keys()); w.writeheader(); w.writerows(sim.decision_log)
with open("events.csv", "w", newline="") as f:
    keys = sorted({k for e in sim.events for k in e})
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(sim.events)
print("saved decision_log.csv and events.csv")
