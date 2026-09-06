def compute_ttc(ego_state, tracks):
    ttc_data = {}
    for t in tracks:
        dx = t.x - ego_state['x']
        dy = t.y - ego_state['y']
        dvx = t.vx
        dvy = t.vy - (-ego_state['speed'])
        
        dist = (dx**2 + dy**2)**0.5
        if dist == 0: dist = 0.001
        
        closing_speed = -(dx*dvx + dy*dvy) / dist
        if closing_speed <= 0:
            ttc = 30.0
        else:
            ttc = dist / closing_speed
            
        ttc = min(30.0, max(0.0, ttc))
        sev = 'SAFE'
        if ttc <= 1.0: sev = 'CRITICAL'
        elif ttc <= 2.0: sev = 'WARNING'
        elif ttc <= 3.0: sev = 'CAUTION'
        
        ttc_data[t.id] = {
            'ttc': ttc, 'closing_speed': closing_speed, 'distance': dist,
            'severity': sev, 'color': '#FF0000' if sev=='CRITICAL' else '#00FF00'
        }
    return ttc_data
