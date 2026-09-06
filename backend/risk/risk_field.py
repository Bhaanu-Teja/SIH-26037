import math
import numpy as np
from config.settings import config

CLASS_RISK_WEIGHTS = {
    'pedestrian': 1.4, 'child': 1.8, 'cattle': 1.6,
    'motorcycle': 1.1, 'vehicle': 1.0, 'obstacle': 1.3
}
CLASS_SIZE = {
    'pedestrian': 15, 'child': 12, 'cattle': 30,
    'motorcycle': 20, 'vehicle': 35, 'obstacle': 25
}

class RiskField:
    """
    APF-style (Artificial Potential Field) dynamic risk field.
    Risk depends on: distance, predicted trajectory, uncertainty, relative velocity, TTC, object type.
    Uncertainty expands the effective risk zone.
    """

    def compute(self, ego_state, tracks, predictions, uncertainties, ttc_data,
                grid_w=80, grid_h=90, cell_size=10):
        grid = [0.0] * (grid_w * grid_h)
        ex, ey = ego_state['x'], ego_state['y']

        # Build risk for each grid cell from all tracks + predicted paths
        for t in tracks:
            weight = CLASS_RISK_WEIGHTS.get(t.obj_class, 1.0)
            unc = uncertainties.get(t.id, {})
            unc_radius = unc.get('radius', 2.0)
            ttc_info = ttc_data.get(t.id, {})
            ttc_val = ttc_info.get('ttc', 30.0)

            # TTC multiplier: short TTC amplifies risk
            if ttc_val < 0.001:
                ttc_mult = 5.0
            elif ttc_val < config.TTC_THRESHOLDS['critical']:
                ttc_mult = 4.0
            elif ttc_val < config.TTC_THRESHOLDS['warning']:
                ttc_mult = 2.5
            elif ttc_val < config.TTC_THRESHOLDS['caution']:
                ttc_mult = 1.5
            else:
                ttc_mult = 1.0

            # Base sigma: safety margin + uncertainty expansion
            sigma = (config.SAFETY_MARGIN + unc_radius * 3.0) * weight

            # Current position contribution
            self._add_gaussian(grid, grid_w, grid_h, cell_size,
                               t.x, t.y, sigma, weight * ttc_mult * 0.7)

            # Predicted path contributions (diminishing weight further ahead)
            pred_path = predictions.get(t.id, [])
            for step_i, (px, py) in enumerate(pred_path):
                decay = 0.3 * (0.85 ** step_i)
                pred_sigma = sigma * (1.0 + step_i * 0.15)  # widens with time
                self._add_gaussian(grid, grid_w, grid_h, cell_size,
                                   px, py, pred_sigma, weight * decay)

        # Clamp all cells to [0, 1]
        for i in range(len(grid)):
            grid[i] = min(1.0, grid[i])

        # Overall risk = weighted mean along ego's forward path
        overall_risk = self._sample_ego_path(grid, grid_w, grid_h, cell_size, ex, ey)
        max_risk = max(grid) if grid else 0.0

        return {
            'grid': grid,
            'overall_risk': overall_risk,
            'max_risk': max_risk,
            'risk_at_ego': self._sample_cell(grid, grid_w, grid_h, cell_size, ex, ey)
        }

    def _add_gaussian(self, grid, gw, gh, cs, ox, oy, sigma, amplitude):
        """Paint a Gaussian blob centered at (ox, oy) onto the risk grid."""
        if sigma < 0.001:
            return
        # Compute affected cell range (3-sigma)
        r_cells = int(3 * sigma / cs) + 1
        cx0 = int(ox / cs)
        cy0 = int(oy / cs)
        inv2s2 = 1.0 / (2.0 * sigma * sigma)

        for dy in range(-r_cells, r_cells + 1):
            for dx in range(-r_cells, r_cells + 1):
                cx = cx0 + dx
                cy = cy0 + dy
                if 0 <= cx < gw and 0 <= cy < gh:
                    wx = cx * cs + cs / 2
                    wy = cy * cs + cs / 2
                    dist2 = (wx - ox) ** 2 + (wy - oy) ** 2
                    val = amplitude * math.exp(-dist2 * inv2s2)
                    idx = cy * gw + cx
                    grid[idx] = min(1.0, grid[idx] + val)

    def _sample_cell(self, grid, gw, gh, cs, x, y):
        cx = int(x / cs)
        cy = int(y / cs)
        if 0 <= cx < gw and 0 <= cy < gh:
            return grid[cy * gw + cx]
        return 0.0

    def _sample_ego_path(self, grid, gw, gh, cs, ex, ey):
        """Sample risk along a 150px forward corridor from ego."""
        samples = []
        for step in range(1, 16):
            # Forward = upward (decreasing y)
            sy = ey - step * 10
            samples.append(self._sample_cell(grid, gw, gh, cs, ex, sy))
            # Also sample left/right of center
            samples.append(self._sample_cell(grid, gw, gh, cs, ex - 15, sy))
            samples.append(self._sample_cell(grid, gw, gh, cs, ex + 15, sy))
        if not samples:
            return 0.0
        return sum(samples) / len(samples)
