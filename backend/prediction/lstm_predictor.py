from prediction.base import PredictionEngine

class LSTMPredictor(PredictionEngine):
    def __init__(self, model_path=None):
        self.model = None
        self.history_len = 10
    
    def predict(self, tracks):
        return {}
    
    def get_uncertainties(self, tracks):
        return {}
