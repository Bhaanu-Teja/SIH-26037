from prediction.base import PredictionEngine
from config.settings import config

class KalmanPredictor(PredictionEngine):
    def predict(self, tracks):
        preds = {}
        dt = config.SIM_DT
        for t in tracks:
            path = []
            cx, cy = t.x, t.y
            for _ in range(config.PREDICTION_HORIZON):
                cx += t.vx * dt
                cy += t.vy * dt
                path.append([cx, cy])
            preds[t.id] = path
        return preds
        
    def get_uncertainties(self, tracks):
        unc = {}
        for t in tracks:
            base = 1.0 + (1.0 - t.tracking_confidence)
            unc[t.id] = {'radius': base * 2.0, 'rx': base * 2.0, 'ry': base * 2.0, 'angle': 0.0, 'score': base}
        return unc
