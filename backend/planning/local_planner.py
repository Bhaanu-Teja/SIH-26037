import math
from config.settings import config

CLASS_SIZE = {
    'pedestrian': 15, 'child': 12, 'cattle': 30,
    'motorcycle': 20, 'vehicle': 35, 'obstacle': 25
}


class LocalPlanner:
    """
    DWA-style (Dynamic Window Approach) local trajectory planner.
    Generates candidate trajectories by varying steering angle,
    then scores each based on collision risk, TTC, uncertainty,
    smoothness, progress, and boundary violations.
    Cost = weighted sum — lower is better.
    """

    def generate_candidates(self, ego_state, global_path, environment):
        candidates = []
        steerings = [-0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4]

        for st in steerings:
            path = []
            cx = ego_state['x']
            cy = ego_state['y']
            heading = ego_state.get('heading', math.pi / 2)
            speed = max(ego_state.get('speed', 5.0), 3.0)

            valid = True
            for _ in range(15):
                heading += (speed / config.VEHICLE_LENGTH) * math.tan(st) * config.SIM_DT
                cx += speed * math.cos(heading) * config.SIM_DT * 10  # 10x for visual scale
                cy -= speed * math.sin(heading) * config.SIM_DT * 10

                # Check boundary
                if not environment.is_drivable(cx, cy):
                    valid = False
                    break
                path.append([cx, cy])

            if path:
                candidates.append({'path': path, 'steering': st, 'valid': valid})

        # If all filtered, include at least center candidate
        if not candidates:
            # Emergency: straight ahead
            cx, cy = ego_state['x'], ego_state['y']
            path = [[cx, cy - i * 10] for i in range(1, 16)]
            candidates.append({'path': path, 'steering': 0.0, 'valid': True})

        return candidates

    def score_candidates(self, candidates, risk_field, tracks, ttc_data, ego_state):
        scored = []
        risk_grid = risk_field.get('grid', [])
        gw = 80
        gh = 90
        cs = config.GRID_CELL_SIZE

        # Goal direction
        goal_dx = config.EGO_DEST[0] - ego_state['x']
        goal_dy = config.EGO_DEST[1] - ego_state['y']
        goal_dist = math.sqrt(goal_dx**2 + goal_dy**2) or 1.0
        goal_dx /= goal_dist
        goal_dy /= goal_dist

        min_ttc = min([d['ttc'] for d in ttc_data.values()] + [30.0])

        for cand in candidates:
            path = cand['path']
            if not path:
                continue

            # 1. Collision risk: max risk along path from risk grid
            path_risks = []
            for px, py in path:
                gcx = int(px / cs)
                gcy = int(py / cs)
                if 0 <= gcx < gw and 0 <= gcy < gh:
                    path_risks.append(risk_grid[gcy * gw + gcx])
                else:
                    path_risks.append(1.0)
            collision_risk = max(path_risks) if path_risks else 0.5

            # 2. TTC risk: how close are objects to this path
            ttc_risk = 0.0
            for t in tracks:
                for px, py in path:
                    d = math.sqrt((px - t.x)**2 + (py - t.y)**2)
                    size = CLASS_SIZE.get(t.obj_class, 20) + config.SAFETY_MARGIN
                    if d < size:
                        ttc = ttc_data.get(t.id, {}).get('ttc', 30.0)
                        if ttc > 0:
                            ttc_risk = max(ttc_risk, min(1.0, 3.0 / ttc))

            # 3. Uncertainty cost
            uncertainty_cost = 0.0
            for t in tracks:
                for px, py in path[:5]:  # only near portion
                    d = math.sqrt((px - t.x)**2 + (py - t.y)**2)
                    if d < 80:
                        unc = 1.0 - t.tracking_confidence
                        uncertainty_cost = max(uncertainty_cost, unc * (1.0 - d / 80.0))

            # 4. Smoothness cost: sum of heading changes
            smoothness_cost = 0.0
            if len(path) > 2:
                for i in range(1, len(path) - 1):
                    dx1 = path[i][0] - path[i-1][0]
                    dy1 = path[i][1] - path[i-1][1]
                    dx2 = path[i+1][0] - path[i][0]
                    dy2 = path[i+1][1] - path[i][1]
                    angle1 = math.atan2(dy1, dx1)
                    angle2 = math.atan2(dy2, dx2)
                    diff = abs(self._angle_diff(angle1, angle2))
                    smoothness_cost += diff
                smoothness_cost /= len(path)

            # 5. Progress cost: how much path moves toward goal
            if path:
                end = path[-1]
                path_dx = end[0] - ego_state['x']
                path_dy = end[1] - ego_state['y']
                path_dist = math.sqrt(path_dx**2 + path_dy**2) or 1.0
                path_dx /= path_dist
                path_dy /= path_dist
                progress = path_dx * goal_dx + path_dy * goal_dy  # dot product
                progress_cost = max(0.0, 1.0 - progress)
            else:
                progress_cost = 1.0

            # 6. Boundary cost
            boundary_cost = 0.0 if cand.get('valid', True) else 1.0

            # Weighted total cost
            total = (0.40 * collision_risk +
                     0.20 * ttc_risk +
                     0.10 * uncertainty_cost +
                     0.10 * smoothness_cost +
                     0.10 * progress_cost +
                     0.10 * boundary_cost)

            scored.append({
                'path': path,
                'steering': cand.get('steering', 0.0),
                'cost': round(total, 4),
                'collision_risk': round(collision_risk, 4),
                'ttc_risk': round(ttc_risk, 4),
                'smoothness_cost': round(smoothness_cost, 4),
                'progress_cost': round(progress_cost, 4),
                'boundary_cost': boundary_cost,
                'selected': False
            })

        scored.sort(key=lambda x: x['cost'])
        return scored

    def select(self, scored_candidates):
        if not scored_candidates:
            return [], []

        best = scored_candidates[0]

        # If best path has collision_risk > 0.9, signal STOP
        if best['collision_risk'] > 0.9:
            return None, scored_candidates

        best['selected'] = True
        return best['path'], scored_candidates

    def _angle_diff(self, a1, a2):
        diff = a2 - a1
        while diff > math.pi:
            diff -= 2 * math.pi
        while diff < -math.pi:
            diff += 2 * math.pi
        return diff
