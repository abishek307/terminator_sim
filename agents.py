"""Agents: John (utility-based), T-800 (FSM + tactics), T-1000 (adaptive FSM).
Every decide(sim) returns an intent dict: move / attack / wait."""
from collections import deque
from config import *
from world import astar, manhattan, chebyshev

WAIT = {"type": "wait"}


class Agent:
    def __init__(self, name, pos):
        self.name, self.pos = name, pos
        self.max_health = MAX_HEALTH[name]
        self.health = self.max_health
        self.alive = True
        self.vision = VISION[name]
        self.state = "IDLE"
        self.visible = {}      # name -> pos (this step)
        self.memory = {}       # name -> (pos, step_seen)
        self.distance = 0
        self.damage_dealt = 0.0
        self.damage_taken = 0.0

    # ---- perception ---------------------------------------------------
    def perceive(self, sim):
        self.visible = {}
        for o in sim.agents:
            if o is self or not o.alive:
                continue
            dx, dy = o.pos[0] - self.pos[0], o.pos[1] - self.pos[1]
            if dx * dx + dy * dy <= self.vision ** 2 and sim.world.los(self.pos, o.pos):
                self.visible[o.name] = o.pos
                self.memory[o.name] = (o.pos, sim.t)

    def recall(self, name, t, max_age):
        """Position of `name` if seen within max_age steps, else None."""
        if name in self.visible:
            return self.visible[name]
        m = self.memory.get(name)
        return m[0] if m and t - m[1] <= max_age else None

    # ---- helpers ------------------------------------------------------
    def occupied(self, sim):
        return {a.pos for a in sim.agents if a is not self and a.alive}

    def move_to(self, sim, goal, extra=None):
        path = astar(sim.world, self.pos, goal, extra, self.occupied(sim))
        return {"type": "move", "to": path[0]} if path else WAIT

    def hurt(self, amount):
        self.health -= amount
        self.damage_taken += amount
        if self.health <= 0:
            self.health, self.alive = 0.0, False

    def heal(self, amount):
        self.health = min(self.max_health, self.health + amount)

    def decide(self, sim):  # pragma: no cover
        raise NotImplementedError


# ======================================================================
class JohnAgent(Agent):
    def __init__(self, pos):
        super().__init__(JOHN, pos)
        self.wait_count = 0
        self.last_utilities = {}

    def decide(self, sim):
        w, t = sim.world, sim.t
        threat = self.recall(T1000, t, 6)
        ally = self.recall(T800, t, 25)
        if sim.cfg.john_mode == "naive":          # baseline: ignores everything
            self.state = "TRAVEL"
            return self._follow_field(sim)
        if threat and manhattan(self.pos, threat) <= PANIC_DIST:
            self.state = "EVADE"
            return self._evade(sim, threat, ally)
        if self.health < 40 and ally and manhattan(self.pos, ally) > 1:
            self.state = "SEEK_PROTECTION"
            return self.move_to(sim, ally)
        if ally and manhattan(self.pos, ally) <= ESCORT_WAIT_DIST:
            self.wait_count = 0
        if (not threat and ally and manhattan(self.pos, ally) > ESCORT_WAIT_DIST
                and self.wait_count < MAX_WAIT):
            self.state = "WAIT_FOR_ESCORT"
            self.wait_count += 1
            return WAIT
        self.state = "TRAVEL"
        extra = {}
        if threat:                                # danger map around last seen threat
            for dx in range(-5, 6):
                for dy in range(-5, 6):
                    c = (threat[0] + dx, threat[1] + dy)
                    d = abs(dx) + abs(dy)
                    if w.in_bounds(c) and d <= 5:
                        extra[c] = (6 - d) * 3.0
        return self.move_to(sim, w.nearest_safe(self.pos), extra)

    def _follow_field(self, sim):
        w = sim.world
        occ = self.occupied(sim)
        opts = [n for n in w.neighbors(self.pos) if n not in occ]
        if not opts:
            return WAIT
        return {"type": "move", "to": min(opts, key=lambda n: w.goal_field.get(n, 1e9))}

    def _evade(self, sim, threat, ally):
        w = sim.world
        occ = self.occupied(sim)
        cands = [self.pos] + [n for n in w.neighbors(self.pos) if n not in occ]
        scores = {}
        for c in cands:
            u = W_THREAT * min(manhattan(c, threat), 8)
            u -= W_GOAL * w.goal_field.get(c, 999)
            if ally:
                u += W_ALLY * (manhattan(self.pos, ally) - manhattan(c, ally))
            if w.terrain(c) == HAZARD:
                u -= W_HAZARD
            if len(list(w.neighbors(c))) <= 1:
                u -= W_DEADEND
            if c == self.pos:
                u -= 0.5
            u += sim.rng.uniform(-NOISE, NOISE)
            scores[c] = round(u, 2)
        self.last_utilities = scores
        best = max(scores, key=scores.get)
        return WAIT if best == self.pos else {"type": "move", "to": best}


# ======================================================================
class T800Agent(Agent):
    def __init__(self, pos):
        super().__init__(T800, pos)
        self.energy = MAX_ENERGY
        self.recharging = False

    def decide(self, sim):
        mode, w, t = sim.cfg.t800_mode, sim.world, sim.t
        if mode == "passive":
            self.state = "IDLE"
            return WAIT
        john = self.recall(JOHN, t, 15)
        threat = self.recall(T1000, t, 5)
        if john is None:
            self.state = "SEARCH_JOHN"
            occ = self.occupied(sim)
            opts = [n for n in w.neighbors(self.pos) if n not in occ]
            return ({"type": "move", "to": min(opts, key=lambda n: w.goal_field.get(n, 1e9))}
                    if opts else WAIT)
        if threat and chebyshev(self.pos, threat) <= 1 and T1000 in self.visible:
            self.state = "ENGAGE"
            return {"type": "attack", "target": T1000}
        if mode == "follow":
            self.state = "FOLLOW"
            return self.move_to(sim, john) if manhattan(self.pos, john) > 2 else WAIT
        # ---- full tactical FSM
        danger_to_john = threat is not None and manhattan(threat, john) <= INTERCEPT_RANGE
        if self.recharging and self.energy >= 70 and self.health >= 60:
            self.recharging = False
        if (self.health < 35 or self.energy < 20) and not danger_to_john:
            self.recharging = True
        if self.recharging and not danger_to_john:
            self.state = "RECHARGE"
            r = w.nearest_repair(self.pos)
            return WAIT if self.pos == r else self.move_to(sim, r)
        if danger_to_john:
            self.state = "INTERCEPT"
            occ = self.occupied(sim)
            cells = [(john[0] + dx, john[1] + dy) for dx in range(-2, 3) for dy in range(-2, 3)
                     if abs(dx) + abs(dy) <= 2]
            cells = [c for c in cells if w.walkable(c) and c not in occ]
            if not cells:
                return WAIT
            goal = min(cells, key=lambda c: manhattan(c, threat) + 0.3 * manhattan(self.pos, c))
            return WAIT if goal == self.pos else self.move_to(sim, goal)
        if threat and self.energy > 40 and self.health > 50 and manhattan(self.pos, threat) <= 10:
            self.state = "PURSUE"
            return self.move_to(sim, threat)
        self.state = "ESCORT"
        if manhattan(self.pos, john) > 2:
            return self.move_to(sim, john)
        return WAIT


# ======================================================================
class T1000Agent(Agent):
    def __init__(self, pos):
        super().__init__(T1000, pos)
        self.hist = deque(maxlen=8)       # distance-to-John history
        self.flank_until = -1
        self.search_target = None
        self.search_since = 0
        self.visits = {}
        self.last_john_step = 0
        self.strategy_switches = 0

    def decide(self, sim):
        self.visits[self.pos] = self.visits.get(self.pos, 0) + 1
        if sim.cfg.t1000_mode == "greedy":
            return self._greedy(sim)
        return self._adaptive(sim)

    # -- baseline: chase last seen position, otherwise random walk
    def _greedy(self, sim):
        w, t = sim.world, sim.t
        j_now = self.visible.get(JOHN)
        if j_now and chebyshev(self.pos, j_now) <= 1:
            self.state = "ATTACK_JOHN"
            return {"type": "attack", "target": JOHN}
        mem = self.recall(JOHN, t, 40)
        if j_now:
            self.state = "PURSUE"
            return self.move_to(sim, j_now)
        if mem and mem != self.pos:
            self.state = "HUNT_LAST_SEEN"
            return self.move_to(sim, mem)
        self.state = "RANDOM_WALK"
        opts = [n for n in w.neighbors(self.pos) if n not in self.occupied(sim)]
        return {"type": "move", "to": sim.rng.choice(opts)} if opts else WAIT

    # -- adaptive: flanking, retreat/regeneration, ambush, directed search
    def _adaptive(self, sim):
        w, t = sim.world, sim.t
        john = self.visible.get(JOHN)
        t800 = self.recall(T800, t, 3)
        if john:
            self.last_john_step = t
        # 1. retreat to regenerate when badly damaged and T-800 is close
        if self.health < 35 and t800 and manhattan(self.pos, t800) <= 6:
            self.state = "RETREAT"
            occ = self.occupied(sim)
            opts = [n for n in w.neighbors(self.pos) if n not in occ and w.terrain(n) != HAZARD]
            if opts:
                return {"type": "move", "to": max(opts, key=lambda n: manhattan(n, t800))}
            return WAIT
        # 2. attack
        if john and chebyshev(self.pos, john) <= 1:
            self.state = "ATTACK_JOHN"
            return {"type": "attack", "target": JOHN}
        if (T800 in self.visible and chebyshev(self.pos, self.visible[T800]) <= 1
                and (not john or manhattan(self.pos, john) > 3)):
            self.state = "FIGHT_T800"
            return {"type": "attack", "target": T800}
        # 3. pursue / flank
        if john:
            self.hist.append(manhattan(self.pos, john))
            stuck = (len(self.hist) == 8 and self.hist[-1] >= self.hist[0]
                     and t800 is not None and manhattan(t800, john) <= 4)
            if stuck and t > self.flank_until:
                self.flank_until = t + 12
                self.strategy_switches += 1
                self.hist.clear()
            if t <= self.flank_until and t800:
                self.state = "FLANK"
                extra = {}
                for dx in range(-3, 4):
                    for dy in range(-3, 4):
                        c = (t800[0] + dx, t800[1] + dy)
                        d = abs(dx) + abs(dy)
                        if w.in_bounds(c) and d <= 3:
                            extra[c] = (4 - d) * 6.0
                return self.move_to(sim, john, extra)
            self.state = "PURSUE"
            return self.move_to(sim, john)
        # 4. lost John: hunt last seen, then ambush or search
        mem = self.recall(JOHN, t, 60)
        if mem and mem != self.pos and t - self.last_john_step <= 25:
            self.state = "HUNT_LAST_SEEN"
            return self.move_to(sim, mem)
        if t - self.last_john_step > 25:
            return self._ambush(sim)
        return self._search(sim)

    def _ambush(self, sim):
        w = sim.world
        cells = [c for c, v in w.goal_field.items() if 3 <= v <= 6 and w.terrain(c) != HAZARD]
        goal = min(cells, key=lambda c: manhattan(self.pos, c))
        if manhattan(self.pos, goal) <= 1:
            self.state = "AMBUSH_WAIT"
            return WAIT
        self.state = "AMBUSH_ROUTE"
        return self.move_to(sim, goal)

    def _search(self, sim):
        w = sim.world
        if (self.search_target is None or self.pos == self.search_target
                or sim.t - self.search_since > 25):
            cands = []
            while len(cands) < 10:      # sample candidate frontier cells
                c = (sim.rng.randrange(w.w), sim.rng.randrange(w.h))
                if w.walkable(c) and w.terrain(c) != HAZARD:
                    cands.append(c)
            self.search_target = min(cands, key=lambda c: self.visits.get(c, 0) * 3
                                     + manhattan(self.pos, c) * 0.2)
            self.search_since = sim.t
        self.state = "SEARCH"
        return self.move_to(sim, self.search_target)
