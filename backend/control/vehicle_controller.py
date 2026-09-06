import math
from config.settings import config

class VehicleController:
    def compute(self, ego_state, trajectory, decision):
        target_speed = config.VEHICLE_MAX_SPEED
        if decision == 'STOP': target_speed = 0.0
        elif decision == 'SLOW': target_speed *= 0.5
        elif decision == 'AVOID': target_speed *= 0.7
        
        target_heading = ego_state['heading']
        if trajectory and len(trajectory) > 1:
            dx = trajectory[1][0] - ego_state['x']
            dy = trajectory[1][1] - ego_state['y']
            target_heading = math.atan2(-dy, dx)
            
        diff = target_heading - ego_state['heading']
        steering = max(-config.VEHICLE_MAX_STEERING, min(config.VEHICLE_MAX_STEERING, diff))
        accel = (target_speed - ego_state['speed']) * 0.3
        
        return {'target_speed': target_speed, 'steering': steering, 'acceleration': accel, 'brake': target_speed < ego_state['speed']}
        
    def update(self, ego_state, control, dt):
        ego_state['speed'] += control['acceleration'] * dt
        ego_state['speed'] = max(0.0, ego_state['speed'])
        
        if ego_state['speed'] > 0:
            ego_state['heading'] += (ego_state['speed'] / config.VEHICLE_LENGTH) * math.tan(control['steering']) * dt
            ego_state['x'] += ego_state['speed'] * math.cos(ego_state['heading']) * dt
            ego_state['y'] -= ego_state['speed'] * math.sin(ego_state['heading']) * dt
            
        ego_state['steering'] = control['steering']
        ego_state['acceleration'] = control['acceleration']
        ego_state['brake'] = control['brake']
        ego_state['target_speed'] = control['target_speed']
        
        return ego_state
