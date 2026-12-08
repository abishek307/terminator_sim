"""Grid environment, line-of-sight and A* pathfinding (standard library only)."""
import heapq
import random
from collections import deque
from config import *

DIRS4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def chebyshev(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def bresenham(a, b):
    x0, y0 = a
    x1, y1 = b
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    pts = []
    while True:
        pts.append((x0, y0))
        if (x0, y0) == (x1, y1):
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
    return pts


class World:
    """Fixed 30x30 city/steel-mill map. grid[y][x] holds a terrain code."""

    JOHN_START, T800_START, T1000_START = (2, 27), (3, 27), (27, 14)

    def __init__(self):
        self.w, self.h = GRID_W, GRID_H
        self.grid = [[FLOOR] * self.w for _ in range(self.h)]
        self._build()
        self.safe_cells = [(x, y) for y in range(self.h) for x in range(self.w)
                           if self.grid[y][x] == SAFE]
        self.repair_cells = [(x, y) for y in range(self.h) for x in range(self.w)
                             if self.grid[y][x] == REPAIR]
        self.goal_field = self._dijkstra(self.safe_cells)

    # ---- construction -------------------------------------------------
    def _rect(self, x0, y0, x1, y1, t):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.grid[y][x] = t

    def _build(self):
        for r in (5, 15, 25):                     # roads
            self._rect(0, r, self.w - 1, r, ROAD)
            self._rect(r, 0, r, self.h - 1, ROAD)
        for b in [(7, 7, 13, 12), (17, 7, 23, 12), (7, 17, 13, 22), (1, 8, 3, 13),
                  (27, 8, 28, 13), (7, 27, 13, 28), (17, 27, 23, 28), (1, 17, 3, 22),
                  (27, 17, 28, 22), (8, 1, 13, 3), (17, 1, 22, 3)]:
            self._rect(*b, WALL)                  # buildings
        self._rect(18, 17, 22, 21, HAZARD)        # molten-steel pool
        self._rect(26, 1, 28, 3, SAFE)            # safe zone
        for (x, y) in [(4, 14), (14, 24), (24, 6)]:
            self.grid[y][x] = REPAIR
        rng = random.Random(42)                   # fixed crates -> same map always
        protected = {self.JOHN_START, self.T800_START, self.T1000_START}
        placed = 0
        while placed < 25:
            x, y = rng.randrange(self.w), rng.randrange(self.h)
            if self.grid[y][x] == FLOOR and (x, y) not in protected:
                self.grid[y][x] = WALL
                placed += 1

    # ---- queries ------------------------------------------------------
    def in_bounds(self, p):
        return 0 <= p[0] < self.w and 0 <= p[1] < self.h

    def terrain(self, p):
        return self.grid[p[1]][p[0]]

    def walkable(self, p):
        return self.in_bounds(p) and self.terrain(p) != WALL

    def cost(self, p):
        return TERRAIN_COST[self.terrain(p)]

    def neighbors(self, p):
        for dx, dy in DIRS4:
            n = (p[0] + dx, p[1] + dy)
            if self.walkable(n):
                yield n

    def los(self, a, b):
        """Line of sight: no WALL strictly between a and b."""
        return all(self.terrain(c) != WALL for c in bresenham(a, b)[1:-1])

    def nearest_repair(self, p):
        return min(self.repair_cells, key=lambda c: manhattan(p, c))

    def nearest_safe(self, p):
        return min(self.safe_cells, key=lambda c: manhattan(p, c))

    def _dijkstra(self, goals):
        field = {g: 0.0 for g in goals}
        pq = [(0.0, g) for g in goals]
        heapq.heapify(pq)
        while pq:
            d, p = heapq.heappop(pq)
            if d > field[p]:
                continue
            for q in self.neighbors(p):
                nd = d + self.cost(p)      # cost of q stepping into p
                if nd < field.get(q, float("inf")):
                    field[q] = nd
                    heapq.heappush(pq, (nd, q))
        return field

    def reachable(self, a, b):
        seen, dq = {a}, deque([a])
        while dq:
            p = dq.popleft()
            if p == b:
                return True
            for n in self.neighbors(p):
                if n not in seen:
                    seen.add(n)
                    dq.append(n)
        return False


def astar(world, start, goal, extra=None, blocked=None, max_nodes=3000):
    """A* over terrain costs. `extra` adds per-cell penalties (danger maps);
    `blocked` cells (other agents) are avoided unless they are the goal."""
    extra = extra or {}
    blocked = blocked or set()
    if start == goal:
        return []
    g = {start: 0.0}
    came = {}
    pq = [(manhattan(start, goal), 0.0, start)]
    nodes = 0
    while pq and nodes < max_nodes:
        _, gc, cur = heapq.heappop(pq)
        if gc > g.get(cur, float("inf")):
            continue
        nodes += 1
        if cur == goal:
            path = [cur]
            while path[-1] in came:
                path.append(came[path[-1]])
            path.reverse()
            return path[1:]
        for n in world.neighbors(cur):
            if n in blocked and n != goal:
                continue
            ng = gc + world.cost(n) + extra.get(n, 0.0)
            if ng < g.get(n, float("inf")):
                g[n] = ng
                came[n] = cur
                heapq.heappush(pq, (ng + manhattan(n, goal), ng, n))
    return None
