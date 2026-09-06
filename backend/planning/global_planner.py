import heapq
import math
from config.settings import config


class GlobalPlanner:
    """
    Grid-based A* global path planner through the drivable area.
    Architecture: Hybrid A* approximation — uses grid cells with Euclidean heuristic.
    The road is discretized at GRID_CELL_SIZE resolution.
    """

    def __init__(self):
        self.cached_path = []
        self.cache_key = None

    def plan(self, ego_state, destination, environment):
        cs = config.GRID_CELL_SIZE
        gw = config.CANVAS_W // cs
        gh = config.CANVAS_H // cs

        sx = int(ego_state['x'] / cs)
        sy = int(ego_state['y'] / cs)
        gx = int(destination[0] / cs)
        gy = int(destination[1] / cs)

        # Clamp to grid
        sx = max(0, min(gw - 1, sx))
        sy = max(0, min(gh - 1, sy))
        gx = max(0, min(gw - 1, gx))
        gy = max(0, min(gh - 1, gy))

        cache_key = (sx, sy, gx, gy)
        if cache_key == self.cache_key and self.cached_path:
            # Filter waypoints behind ego (already passed)
            return [wp for wp in self.cached_path
                    if wp[1] <= ego_state['y'] + 20]

        path_cells = self._astar(sx, sy, gx, gy, gw, gh, cs, environment)

        if not path_cells:
            # Fallback: straight line clipped to road
            path_cells = self._straight_line_path(
                ego_state['x'], ego_state['y'],
                destination[0], destination[1], environment
            )

        # Convert cells to world coords, subsample to ~20 points
        world_path = [[cx * cs + cs // 2, cy * cs + cs // 2] for cx, cy in path_cells]
        step = max(1, len(world_path) // 20)
        world_path = world_path[::step]

        self.cached_path = world_path
        self.cache_key = cache_key
        return world_path

    def _astar(self, sx, sy, gx, gy, gw, gh, cs, env):
        open_set = []
        heapq.heappush(open_set, (0, sx, sy))
        came_from = {}
        g_score = {(sx, sy): 0.0}
        f_score = {(sx, sy): self._h(sx, sy, gx, gy)}
        visited = set()

        # 8-directional movement
        neighbors = [(-1, 0), (1, 0), (0, -1), (0, 1),
                     (-1, -1), (-1, 1), (1, -1), (1, 1)]

        iterations = 0
        while open_set and iterations < 5000:
            iterations += 1
            _, cx, cy = heapq.heappop(open_set)

            if (cx, cy) in visited:
                continue
            visited.add((cx, cy))

            if cx == gx and cy == gy:
                return self._reconstruct(came_from, cx, cy)

            for dx, dy in neighbors:
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < gw and 0 <= ny < gh):
                    continue
                if (nx, ny) in visited:
                    continue

                wx = nx * cs + cs // 2
                wy = ny * cs + cs // 2
                if not env.is_drivable(wx, wy):
                    continue

                # Cost: diagonal = sqrt(2), edge penalty near boundaries
                move_cost = math.sqrt(dx * dx + dy * dy)
                # Edge penalty: prefer road center
                center_dist = abs(wx - config.CANVAS_W // 2) / (config.CANVAS_W // 2)
                move_cost += 0.3 * center_dist

                new_g = g_score[(cx, cy)] + move_cost
                key = (nx, ny)
                if new_g < g_score.get(key, float('inf')):
                    came_from[key] = (cx, cy)
                    g_score[key] = new_g
                    f_score[key] = new_g + self._h(nx, ny, gx, gy)
                    heapq.heappush(open_set, (f_score[key], nx, ny))

        # Return best partial path if goal not reached
        if came_from:
            best = min(visited, key=lambda p: self._h(p[0], p[1], gx, gy))
            return self._reconstruct(came_from, best[0], best[1])
        return []

    def _h(self, x, y, gx, gy):
        return math.sqrt((x - gx) ** 2 + (y - gy) ** 2)

    def _reconstruct(self, came_from, cx, cy):
        path = [(cx, cy)]
        while (cx, cy) in came_from:
            cx, cy = came_from[(cx, cy)]
            path.append((cx, cy))
        path.reverse()
        return path

    def _straight_line_path(self, x0, y0, x1, y1, env):
        cs = config.GRID_CELL_SIZE
        path = []
        steps = 20
        for i in range(steps):
            t = i / max(1, steps - 1)
            wx = x0 + (x1 - x0) * t
            wy = y0 + (y1 - y0) * t
            cx = int(wx / cs)
            cy = int(wy / cs)
            path.append((cx, cy))
        return path
