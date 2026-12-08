"""Global constants and run configuration for the Terminator 2 simulation."""
from dataclasses import dataclass

GRID_W, GRID_H = 30, 30

# Terrain codes
FLOOR, WALL, ROAD, HAZARD, SAFE, REPAIR = range(6)
TERRAIN_NAMES = {FLOOR: "floor", WALL: "wall", ROAD: "road",
                 HAZARD: "hazard", SAFE: "safe", REPAIR: "repair"}
# Movement cost of entering a cell (WALL is impassable)
TERRAIN_COST = {FLOOR: 2.0, ROAD: 1.0, HAZARD: 8.0, SAFE: 1.0, REPAIR: 1.0}

# Agent names (used as keys in perception / memory)
JOHN, T800, T1000 = "John", "T-800", "T-1000"

# Perception radii
VISION = {JOHN: 7, T800: 10, T1000: 9}

# Health / damage
MAX_HEALTH = {JOHN: 100.0, T800: 100.0, T1000: 100.0}
DAMAGE = {  # damage dealt per attack
    T1000 + "->" + JOHN: 15.0,
    T1000 + "->" + T800: 8.0,
    T800 + "->" + T1000: 12.0,
}
HAZARD_DAMAGE = {JOHN: 6.0, T800: 3.0, T1000: 12.0}  # per step on hazard
T1000_REGEN = 0.4        # health regained per step
T1000_REGEN_HIDDEN = 1.5  # extra regen when not seen by T-800 (RETREAT state)

# T-800 resources
MAX_ENERGY = 100.0
MOVE_ENERGY = 1.0
ATTACK_ENERGY = 2.0
REPAIR_RATE_ENERGY = 10.0
REPAIR_RATE_HEALTH = 5.0

# John utility weights (evasion)
PANIC_DIST = 5
W_THREAT, W_GOAL, W_ALLY, W_HAZARD, W_DEADEND, NOISE = 3.0, 0.6, 1.5, 6.0, 4.0, 0.4
ESCORT_WAIT_DIST = 8
MAX_WAIT = 6

# T-800 tactics
INTERCEPT_RANGE = 8


@dataclass
class SimConfig:
    seed: int = 0
    john_mode: str = "utility"      # 'utility' | 'naive'
    t800_mode: str = "full"         # 'full' | 'follow' | 'passive'
    t1000_mode: str = "adaptive"    # 'adaptive' | 'greedy'
    max_steps: int = 300
    log: bool = False               # record per-step decision log
