from perception.base import PerceptionEngine

class YOLOPerception(PerceptionEngine):
    def __init__(self, model_path=None):
        self.model = None
        if model_path:
            try:
                from ultralytics import YOLO
                self.model = YOLO(model_path)
            except ImportError:
                pass
                
    def detect(self, frame, ego_state):
        return []
