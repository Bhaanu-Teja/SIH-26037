from dataclasses import dataclass

@dataclass
class Settings:
    SIM_DT: float = 0.05
    CANVAS_W: int = 800
    CANVAS_H: int = 900
    EGO_START: tuple = (400, 800)
    EGO_DEST: tuple = (400, 100)
    VEHICLE_MAX_SPEED: float = 15.0
    VEHICLE_MAX_STEERING: float = 0.5
    VEHICLE_LENGTH: int = 30
    VEHICLE_WIDTH: int = 15
    SAFETY_MARGIN: float = 25.0
    UNCERTAINTY_GROWTH_RATE: float = 0.1
    GRID_CELL_SIZE: int = 10
    WS_PORT: int = 8000
    MAX_CANDIDATES: int = 9
    PREDICTION_HORIZON: int = 10
    GLOBAL_PLAN_INTERVAL: int = 60
    RISK_THRESHOLDS: dict = None
    TTC_THRESHOLDS: dict = None
    RISK_WEIGHTS: dict = None

    def __post_init__(self):
        self.RISK_THRESHOLDS = {'safe': 0.3, 'caution': 0.5, 'warning': 0.7, 'critical': 0.85}
        self.TTC_THRESHOLDS = {'safe': 5.0, 'caution': 3.0, 'warning': 2.0, 'critical': 1.0}
        self.RISK_WEIGHTS = {'pedestrian': 1.4, 'child': 1.8, 'cattle': 1.6, 'motorcycle': 1.2, 'vehicle': 1.0, 'obstacle': 1.3}

config = Settings()
