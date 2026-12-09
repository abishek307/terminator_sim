"""Simulation engine: perceive -> decide -> act -> environment -> terminate."""
import random
from config import *
from world import World, chebyshev, manhattan
from agents import JohnAgent, T800Agent, T1000Agent


class Simulation:
    def __init__(self, cfg=None):
        self.cfg = cfg or SimConfig()
        self.rng = random.Random(self.cfg.seed)
        self.world = World()
        self.john = JohnAgent(World.JOHN_START)
        self.t800 = T800Agent(World.T800_START)
        self.t1000 = T1000Agent(World.T1000_START)
        self.agents = [self.john, self.t800, self.t1000]
        self.t = 0
        self.outcome = None
        self.decision_log, self.events = [], []
        self.first_detect = None        # first step T-1000 sees John
        self.first_contact = None       # first T-800 attack on T-1000
        self.encounters, self._close = 0, False
        self.john_hist = []

    def event(self, kind, **kw):
        self.events.append({"step": self.t, "event": kind, **kw})

    # ------------------------------------------------------------------
    def step(self):
        if self.outcome:
            return
        self.t += 1
        for a in self.agents:                       # 1. perceive
            if a.alive:
                a.perceive(self)
        if self.first_detect is None and JOHN in self.t1000.visible:
            self.first_detect = self.t
            self.event("T1000_DETECTS_JOHN")
        intents = {a.name: a.decide(self) for a in self.agents if a.alive}   # 2-3 decide
        if self.cfg.log:
            for a in self.agents:
                if a.alive:
                    self.decision_log.append({
                        "step": self.t, "agent": a.name, "state": a.state,
                        "pos": a.pos, "health": round(a.health, 1),
                        "sees": "|".join(sorted(a.visible)),
                        "intent": intents[a.name]["type"]})
        order = [a for a in self.agents if a.alive]
        self.rng.shuffle(order)                     # fair action ordering
        for a in order:                             # 4. act
            self._act(a, intents[a.name])
        self._environment()                         # 5. environment update
        self._terminate()                           # 6. termination / metrics
        close = self.john.alive and self.t1000.alive and chebyshev(self.john.pos, self.t1000.pos) <= 2
        if close and not self._close:
            self.encounters += 1
        self._close = close

    def _act(self, a, intent):
        if not a.alive:
            return
        if a.name == T800 and self.t800.energy <= 0 and self.t % 2 == 0:
            return                                  # exhausted: half speed
        if intent["type"] == "move":
            to = intent["to"]
            if (self.world.walkable(to) and manhattan(a.pos, to) == 1
                    and all(o.pos != to for o in self.agents if o.alive and o is not a)):
                a.pos = to
                a.distance += 1
                if a.name == T800:
                    self.t800.energy = max(0.0, self.t800.energy - MOVE_ENERGY)
        elif intent["type"] == "attack":
            tgt = next(o for o in self.agents if o.name == intent["target"])
            if tgt.alive and chebyshev(a.pos, tgt.pos) <= 1:
                dmg = DAMAGE[a.name + "->" + tgt.name]
                tgt.hurt(dmg)
                a.damage_dealt += dmg
                if a.name == T800:
                    self.t800.energy = max(0.0, self.t800.energy - ATTACK_ENERGY)
                    if self.first_contact is None:
                        self.first_contact = self.t
                        self.event("T800_FIRST_HIT")
                self.event("ATTACK", attacker=a.name, target=tgt.name, damage=dmg)

    def _environment(self):
        for a in self.agents:
            if not a.alive:
                continue
            terr = self.world.terrain(a.pos)
            if terr == HAZARD:
                a.hurt(HAZARD_DAMAGE[a.name])
                self.event("HAZARD_DAMAGE", agent=a.name)
                if not a.alive:
                    continue
            if terr == REPAIR:
                a.heal(REPAIR_RATE_HEALTH if a.name != JOHN else 2.0)
                if a.name == T800:
                    self.t800.energy = min(MAX_ENERGY, self.t800.energy + REPAIR_RATE_ENERGY)
        if self.t1000.alive:
            self.t1000.heal(T1000_REGEN + (T1000_REGEN_HIDDEN if self.t1000.state == "RETREAT" else 0))
        self.john_hist.append(self.john.health)

    def _terminate(self):
        if not self.john.alive:
            self.outcome = "JOHN_ELIMINATED"
        elif self.world.terrain(self.john.pos) == SAFE:
            self.outcome = "JOHN_ESCAPED"
        elif not self.t1000.alive:
            self.outcome = "T1000_ELIMINATED"
        elif self.t >= self.cfg.max_steps:
            self.outcome = "TIMEOUT"
        if self.outcome:
            self.event("END", outcome=self.outcome)

    # ------------------------------------------------------------------
    def run(self):
        while not self.outcome:
            self.step()
        return self.metrics()

    def metrics(self):
        delay = (self.first_contact - self.first_detect
                 if self.first_contact and self.first_detect else None)
        return {
            "outcome": self.outcome, "steps": self.t,
            "john_survival_time": self.t,
            "john_health": round(self.john.health, 1),
            "t800_health": round(self.t800.health, 1),
            "t1000_health": round(self.t1000.health, 1),
            "t800_energy": round(self.t800.energy, 1),
            "john_distance": self.john.distance,
            "t800_distance": self.t800.distance,
            "t1000_distance": self.t1000.distance,
            "encounters": self.encounters,
            "t1000_detection_time": self.first_detect,
            "t800_intervention_delay": delay,
            "t800_damage_dealt": round(self.t800.damage_dealt, 1),
            "t1000_damage_dealt": round(self.t1000.damage_dealt, 1),
            "t1000_strategy_switches": self.t1000.strategy_switches,
        }
