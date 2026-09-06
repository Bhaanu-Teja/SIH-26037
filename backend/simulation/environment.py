import numpy as np
from config.settings import config

class RoadEnvironment:
    def __init__(self):
        self.reset()
        
    def reset(self):
        self.phase = np.random.rand() * 2 * np.pi
        self.phase2 = np.random.rand() * 2 * np.pi
        self.left_boundary = []
        self.right_boundary = []
        
        for y in range(0, config.CANVAS_H + 50, 50):
            lx = 100 + 20 * np.sin(y * 0.015 + self.phase)
            rx = 700 - 20 * np.sin(y * 0.013 + self.phase2)
            self.left_boundary.append([lx, float(y)])
            self.right_boundary.append([rx, float(y)])
            
        self.road_polygon = self.left_boundary + self.right_boundary[::-1]
        self.drivable_area = self.road_polygon
        
    def is_drivable(self, x, y):
        lx = 100 + 20 * np.sin(y * 0.015 + self.phase)
        rx = 700 - 20 * np.sin(y * 0.013 + self.phase2)
        return lx <= x <= rx
        
    def get_drivable_polygon(self):
        return self.drivable_area
        
    def get_risk_grid_cells(self, grid_w, grid_h, cell_size):
        grid = []
        for cy in range(grid_h):
            for cx in range(grid_w):
                x = cx * cell_size
                y = cy * cell_size
                if not self.is_drivable(x, y):
                    grid.append(1.0)
                else:
                    dist = abs(x - 400)
                    grid.append(min(1.0, (dist / 300.0) ** 2))
        return grid
        
    def get_boundaries(self):
        return {"left": self.left_boundary, "right": self.right_boundary}
