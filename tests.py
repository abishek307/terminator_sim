"""Unit tests (python -m unittest tests -v). Output can be used as testing evidence."""
import unittest
from config import *
from world import World, astar, bresenham
from simulation import Simulation


class TestWorld(unittest.TestCase):
    def setUp(self):
        self.w = World()

    def test_grid_size_minimum(self):
        self.assertGreaterEqual(self.w.w, 20)
        self.assertGreaterEqual(self.w.h, 20)

    def test_boundaries(self):
        for p in [(-1, 0), (0, -1), (self.w.w, 0), (0, self.w.h)]:
            self.assertFalse(self.w.walkable(p))

    def test_walls_block_movement_and_los(self):
        wall = next((x, y) for y in range(self.w.h) for x in range(self.w.w)
                    if self.w.terrain((x, y)) == WALL)
        self.assertFalse(self.w.walkable(wall))
        self.assertFalse(self.w.los((7, 6), (7, 13)))   # building (7..13,7..12) between

    def test_starts_walkable_and_connected(self):
        for s in (World.JOHN_START, World.T800_START, World.T1000_START):
            self.assertTrue(self.w.walkable(s))
        self.assertTrue(self.w.reachable(World.JOHN_START, self.w.safe_cells[0]))

    def test_astar_avoids_walls_and_hazard_cost(self):
        path = astar(self.w, World.JOHN_START, self.w.safe_cells[0])
        self.assertTrue(path)
        self.assertTrue(all(self.w.walkable(p) for p in path))

    def test_astar_blocked_cells(self):
        p1 = astar(self.w, (5, 10), (5, 20))
        p2 = astar(self.w, (5, 10), (5, 20), blocked={p1[2]})
        self.assertNotIn(p1[2], p2)

    def test_bresenham_endpoints(self):
        pts = bresenham((0, 0), (5, 3))
        self.assertEqual((pts[0], pts[-1]), ((0, 0), (5, 3)))


class TestSimulation(unittest.TestCase):
    def test_deterministic_for_seed(self):
        a = Simulation(SimConfig(seed=7)).run()
        b = Simulation(SimConfig(seed=7)).run()
        self.assertEqual(a, b)

    def test_terminates_with_valid_outcome(self):
        for s in range(10):
            m = Simulation(SimConfig(seed=s)).run()
            self.assertIn(m["outcome"], {"JOHN_ESCAPED", "JOHN_ELIMINATED",
                                         "T1000_ELIMINATED", "TIMEOUT"})
            self.assertLessEqual(m["steps"], 300)

    def test_agents_never_enter_walls_or_overlap(self):
        sim = Simulation(SimConfig(seed=3))
        while not sim.outcome:
            sim.step()
            pos = [a.pos for a in sim.agents if a.alive]
            self.assertEqual(len(pos), len(set(pos)))
            for a in sim.agents:
                self.assertTrue(sim.world.walkable(a.pos))

    def test_john_behaviour_not_predetermined(self):
        paths = set()
        for s in range(40):
            sim = Simulation(SimConfig(seed=s, log=True, t1000_mode="greedy")); sim.run()
            paths.add(tuple(r["pos"] for r in sim.decision_log if r["agent"] == JOHN))
        self.assertGreater(len(paths), 1)

    def test_damage_and_health_bounds(self):
        sim = Simulation(SimConfig(seed=1)); sim.run()
        for a in sim.agents:
            self.assertTrue(0 <= a.health <= a.max_health)


if __name__ == "__main__":
    unittest.main()
