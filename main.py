"""Tkinter GUI for the Terminator 2 simulation.  Run: python main.py"""
import csv
import tkinter as tk
from tkinter import ttk, filedialog
from config import *
from simulation import Simulation

CELL = 20
COLORS = {FLOOR: "#e8e4d8", WALL: "#4a4a4a", ROAD: "#b0b0b0", HAZARD: "#ff6a00",
          SAFE: "#5ec26a", REPAIR: "#4aa3ff"}
AGENT_COL = {JOHN: "#1e3a8a", T800: "#111111", T1000: "#c0c0ff"}
AGENT_TXT = {JOHN: "J", T800: "T8", T1000: "T1K"}


class App:
    def __init__(self, root):
        self.root = root
        root.title("CPS5002 - Terminator 2: Judgement Day")
        self.canvas = tk.Canvas(root, width=GRID_W * CELL, height=GRID_H * CELL)
        self.canvas.grid(row=0, column=0, rowspan=2, padx=6, pady=6)
        side = ttk.Frame(root)
        side.grid(row=0, column=1, sticky="n", padx=6, pady=6)
        self.seed = tk.StringVar(value="0")
        self.jm = tk.StringVar(value="utility")
        self.tm = tk.StringVar(value="full")
        self.em = tk.StringVar(value="adaptive")
        self.speed = tk.IntVar(value=120)
        self.show_vis = tk.BooleanVar(value=True)
        for lbl, var, vals in [("John AI", self.jm, ["utility", "naive"]),
                               ("T-800 AI", self.tm, ["full", "follow", "passive"]),
                               ("T-1000 AI", self.em, ["adaptive", "greedy"])]:
            ttk.Label(side, text=lbl).pack(anchor="w")
            ttk.Combobox(side, textvariable=var, values=vals, state="readonly", width=12).pack()
        ttk.Label(side, text="Seed").pack(anchor="w")
        ttk.Entry(side, textvariable=self.seed, width=14).pack()
        ttk.Label(side, text="Delay (ms)").pack(anchor="w")
        ttk.Scale(side, from_=10, to=500, variable=self.speed).pack(fill="x")
        ttk.Checkbutton(side, text="Show vision", variable=self.show_vis,
                        command=self.draw).pack(anchor="w")
        for txt, cmd in [("Reset", self.reset), ("Start / Pause", self.toggle), ("Step", self.step),
                         ("Export decision log (CSV)", self.export_log),
                         ("Save snapshot (.ps)", self.snapshot)]:
            ttk.Button(side, text=txt, command=cmd).pack(fill="x", pady=2)
        self.info = tk.StringVar()
        ttk.Label(root, textvariable=self.info, font=("Courier", 9), justify="left").grid(
            row=1, column=1, sticky="nw", padx=6)
        self.running = False
        self.reset()

    def reset(self):
        self.running = False
        cfg = SimConfig(seed=int(self.seed.get() or 0), john_mode=self.jm.get(),
                        t800_mode=self.tm.get(), t1000_mode=self.em.get(), log=True)
        self.sim = Simulation(cfg)
        self.draw()

    def toggle(self):
        self.running = not self.running
        if self.running:
            self.loop()

    def loop(self):
        if self.running and not self.sim.outcome:
            self.step()
            self.root.after(int(self.speed.get()), self.loop)

    def step(self):
        self.sim.step()
        self.draw()

    def draw(self):
        c, s = self.canvas, self.sim
        c.delete("all")
        for y in range(GRID_H):
            for x in range(GRID_W):
                c.create_rectangle(x * CELL, y * CELL, (x + 1) * CELL, (y + 1) * CELL,
                                   fill=COLORS[s.world.grid[y][x]], outline="#999999")
        if self.show_vis.get():
            for a in s.agents:
                if a.alive:
                    for pos in a.visible.values():
                        c.create_line(a.pos[0] * CELL + CELL / 2, a.pos[1] * CELL + CELL / 2,
                                      pos[0] * CELL + CELL / 2, pos[1] * CELL + CELL / 2,
                                      fill=AGENT_COL[a.name] if a.name != T1000 else "red", dash=(2, 2))
        for a in s.agents:
            if a.alive:
                x, y = a.pos
                c.create_oval(x * CELL + 1, y * CELL + 1, (x + 1) * CELL - 1, (y + 1) * CELL - 1,
                              fill=AGENT_COL[a.name], outline="white")
                c.create_text(x * CELL + CELL / 2, y * CELL + CELL / 2, text=AGENT_TXT[a.name],
                              fill="white" if a.name != T1000 else "black", font=("Arial", 7, "bold"))
        t = s
        self.info.set(
            f"Step {t.t:>3}   Outcome: {t.outcome}\n"
            f"John   HP {t.john.health:5.1f}  {t.john.state}\n"
            f"T-800  HP {t.t800.health:5.1f}  EN {t.t800.energy:5.1f}  {t.t800.state}\n"
            f"T-1000 HP {t.t1000.health:5.1f}  {t.t1000.state}\n"
            f"Encounters {t.encounters}")

    def export_log(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv")
        if path and self.sim.decision_log:
            with open(path, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=self.sim.decision_log[0].keys())
                w.writeheader()
                w.writerows(self.sim.decision_log)

    def snapshot(self):
        path = filedialog.asksaveasfilename(defaultextension=".ps")
        if path:
            self.canvas.postscript(file=path)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
