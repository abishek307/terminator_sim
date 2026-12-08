# CPS5002 Terminator 2 - Multi-Agent AI Simulation
Python 3.12, standard library only (tkinter for GUI, matplotlib optional for charts).

| File | Purpose |
|---|---|
| config.py | constants, weights, SimConfig |
| world.py | grid, terrain, line-of-sight, Dijkstra field, A* |
| agents.py | JohnAgent (utility), T800Agent (FSM), T1000Agent (adaptive FSM) |
| simulation.py | step loop, combat, hazards, termination, metrics |
| main.py | GUI (`python main.py`) |
| run_demo.py | one headless run + decision_log.csv / events.csv |
| experiments.py | N-seed comparison of V0..V4 -> results/*.csv, *.png |
| tests.py | `python -m unittest tests -v` |

AI switches (SimConfig): john_mode utility|naive, t800_mode full|follow|passive, t1000_mode adaptive|greedy.
