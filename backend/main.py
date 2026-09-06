import sys
import os
import asyncio
import random

sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from simulation.engine import SimulationEngine
from simulation.scenarios import SCENARIOS

app = FastAPI(title="TRJNX Autonomous Navigation Backend", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Spawn velocities for manual spawning
SPAWN_VELOCITIES = {
    'pedestrian': (-2.0, -1.0),
    'vehicle':    (0.0, -5.0),
    'motorcycle': (1.0, -7.0),
    'cattle':     (2.0, 0.3),
    'obstacle':   (0.0, 0.0),
}

@app.get("/")
def health():
    return {"status": "ok", "service": "TRJNX Backend", "version": "1.0.0"}

@app.get("/scenarios")
def get_scenarios():
    return {
        "scenarios": [
            {"id": k, "display_name": v.display_name, "description": v.description}
            for k, v in SCENARIOS.items()
        ]
    }

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    engine = SimulationEngine('normal_traffic')
    engine.running = True

    try:
        while True:
            # Non-blocking check for incoming commands
            try:
                data = await asyncio.wait_for(ws.receive_json(), timeout=0.001)
                ctype = data.get('type', '')

                if ctype == 'START':
                    engine.running = True
                elif ctype == 'PAUSE':
                    engine.running = False
                elif ctype == 'RESET':
                    engine.reset()
                    engine.running = True
                elif ctype == 'SCENARIO':
                    name = data.get('name', 'normal_traffic')
                    engine.set_scenario(name)
                    engine.running = True
                elif ctype == 'SPEED':
                    mult = float(data.get('multiplier', 1.0))
                    engine.speed_multiplier = max(0.1, min(10.0, mult))
                elif ctype == 'SPAWN':
                    cls = data.get('obj_class', 'pedestrian')
                    x = float(data.get('x', 400.0))
                    y = float(data.get('y', 500.0))
                    # Use sensible default velocities per class
                    vx, vy = SPAWN_VELOCITIES.get(cls, (0.0, -2.0))
                    # Add jitter so spawned objects aren't identical
                    vx += random.uniform(-0.5, 0.5)
                    vy += random.uniform(-0.5, 0.5)
                    behavior_map = {
                        'pedestrian': 'walking',
                        'vehicle': 'driving',
                        'motorcycle': 'driving',
                        'cattle': 'wandering',
                        'obstacle': 'stationary',
                    }
                    engine.add_object(cls, x, y, vx, vy,
                                      behavior_map.get(cls, 'walking'))

            except asyncio.TimeoutError:
                pass
            except Exception:
                pass

            if engine.running:
                engine.step()
                frame_data = engine.get_frame_data()
                await ws.send_json(frame_data)

            # Maintain target frame rate (20 Hz at 1x speed)
            await asyncio.sleep(0.05 / max(0.1, engine.speed_multiplier))

    except WebSocketDisconnect:
        pass
    except Exception:
        pass
