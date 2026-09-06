import numpy as np
from perception.base import PerceptionEngine

class SimulationPerception(PerceptionEngine):
    def detect(self, objects, ego_state):
        detections = []
        for obj in objects:
            if not obj.active: continue
            dist = ((obj.x - ego_state['x'])**2 + (obj.y - ego_state['y'])**2)**0.5
            if dist > 500: continue
            
            noise = np.random.normal(0, 1.0 + dist/100.0)
            conf = max(0.1, 1.0 - (dist/500.0))
            
            detections.append({
                'obj_id': obj.id, 'class': obj.obj_class,
                'x': obj.x + noise, 'y': obj.y + noise,
                'vx': obj.vx + noise*0.1, 'vy': obj.vy + noise*0.1,
                'heading': obj.heading, 'confidence': conf, 'distance': dist,
                'bbox': [obj.x-10, obj.y-10, 20, 20]
            })
        return detections
