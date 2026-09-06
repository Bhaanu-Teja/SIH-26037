# TRJNX Architecture Reference

## SIH26037 | Team Trajnex

---

## Module Architecture

```
SIH-26037/
├── backend/                          # Python FastAPI simulation server
│   ├── main.py                       # WebSocket server + REST endpoints
│   ├── requirements.txt
│   ├── config/
│   │   └── settings.py               # All thresholds, params (single config source)
│   ├── simulation/
│   │   ├── engine.py                 # Closed-loop simulation orchestrator
│   │   ├── environment.py            # Indian road model (irregular boundaries)
│   │   └── scenarios.py              # 8 scenario definitions + random
│   ├── perception/
│   │   ├── base.py                   # PerceptionEngine ABC
│   │   ├── simulation_perception.py  # [SIMULATION] Detections from sim state
│   │   └── yolo_perception.py        # [STUB] YOLOv8/RT-DETR future integration
│   ├── tracking/
│   │   ├── base.py                   # Tracker ABC
│   │   └── baseline_tracker.py       # [ALGORITHMIC] Hungarian + Kalman tracker
│   ├── prediction/
│   │   ├── base.py                   # PredictionEngine ABC
│   │   ├── kalman_predictor.py       # [ALGORITHMIC] Constant-velocity Kalman
│   │   └── lstm_predictor.py         # [STUB] LSTM future integration
│   ├── risk/
│   │   ├── ttc.py                    # [ALGORITHMIC] Time-to-Collision
│   │   ├── uncertainty.py            # [ALGORITHMIC] Uncertainty wrapper
│   │   └── risk_field.py             # [ALGORITHMIC] APF Gaussian risk grid
│   ├── planning/
│   │   ├── global_planner.py         # [ALGORITHMIC] Grid A* (Hybrid A* approx)
│   │   └── local_planner.py          # [ALGORITHMIC] DWA trajectory scoring
│   ├── decision/
│   │   └── decision_maker.py         # [RULE-BASED] CONTINUE/SLOW/AVOID/STOP
│   ├── control/
│   │   └── vehicle_controller.py     # [SIMULATION] Kinematic bicycle model
│   └── dataset/
│       ├── adapter.py                # IDD dataset adapter interface
│       └── README.md                 # IDD integration instructions
├── frontend/                         # React + TypeScript dashboard
│   └── src/
│       ├── types/simulation.ts       # TypeScript interfaces (SimFrame etc.)
│       ├── hooks/useSimulation.ts    # WebSocket connection hook
│       ├── components/
│       │   ├── SimulationCanvas.tsx  # Main Canvas 2D renderer
│       │   ├── ControlPanel.tsx      # Left: controls + scenarios + spawn
│       │   ├── IntelligencePanel.tsx # Right: status + decision + telemetry
│       │   ├── PipelineView.tsx      # Bottom: pipeline stage indicator
│       │   ├── ExplainabilityPanel.tsx # Bottom: "Why did it do this?"
│       │   └── EventLog.tsx          # Bottom: real-time event log
│       ├── App.tsx                   # Root 3-panel layout
│       └── index.css                 # Dark AV command center theme
├── tests/
│   ├── test_units.py                 # TTC, Risk, Decision, Planner unit tests
│   └── acceptance_test.py            # 8 end-to-end acceptance tests
├── README.md
├── ARCHITECTURE.md                   # This file
└── DEMO_GUIDE.md
```

---

## Data Flow

```
WebSocket Frame (JSON) ─── 50ms → Frontend

Backend pipeline per frame:
  1. [SCENARIO]    Process timed event triggers (spawn objects at t=Xs)
  2. [PHYSICS]     Update all object positions (behavior-aware kinematic model)
  3. [PERCEPTION]  Generate detections with noise from simulation state
  4. [TRACKING]    Hungarian assignment + Kalman update → persistent tracks
  5. [PREDICTION]  Forward-project 10 steps × 50ms = 0.5s horizon
  6. [UNCERTAINTY] Covariance + class + behavior → uncertainty ellipses
  7. [TTC]         Per-object time-to-collision calculation
  8. [RISK FIELD]  APF Gaussian grid (80×90 cells, 10px each)
  9. [GLOBAL PLAN] A* every 60 frames (3s) — cached between runs
 10. [LOCAL PLAN]  9 candidate trajectories, 6-factor DWA scoring
 11. [DECISION]    Rule-based: CONTINUE / SLOW / AVOID / STOP
 12. [CONTROL]     Kinematic bicycle model update
 13. [METRICS]     Rolling average speed, risk, TTC, avoidances
 14. [SERIALIZE]   JSON frame → WebSocket → Frontend
```

---

## WebSocket Protocol

**Direction:** Backend → Frontend (push, ~20 Hz)

**Command Direction:** Frontend → Backend (on-demand)

### Incoming Commands (Frontend → Backend)
```json
{ "type": "START" }
{ "type": "PAUSE" }
{ "type": "RESET" }
{ "type": "SCENARIO", "name": "pedestrian_crossing" }
{ "type": "SPEED", "multiplier": 2.0 }
{ "type": "SPAWN", "obj_class": "pedestrian", "x": 350, "y": 500 }
```

### Frame Schema (Backend → Frontend)
Full schema defined in `frontend/src/types/simulation.ts` (`SimFrame` interface).  
Key fields: `ego`, `objects[]`, `drivable_area`, `risk_grid`, `selected_trajectory`,  
`candidate_trajectories[]`, `decision`, `decision_reason`, `pipeline_data`, `metrics`, `event_log`.

---

## Extensibility Points

### Replace Perception with YOLO
```python
# engine.py line 33:
self.perception = YOLOPerception(model_path='yolov8n.pt')
```

### Replace Kalman with LSTM
```python
# engine.py line 36:
self.predictor = LSTMPredictor(model_path='lstm_traj.pt')
```

### Add RRT* Global Planner
```python
class RRTStarPlanner(GlobalPlanner):
    def plan(self, ego_state, destination, environment): ...
```

### Add MPC Local Planner
```python
class MPCPlanner(LocalPlanner):
    def generate_candidates(self, ...): ...
    def score_candidates(self, ...): ...
```

---

## Configuration Reference (`backend/config/settings.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `SIM_DT` | 0.05s | Simulation timestep (20 Hz) |
| `CANVAS_W/H` | 800×900 | Simulation canvas size |
| `SAFETY_MARGIN` | 25.0 px | Base collision safety margin |
| `VEHICLE_MAX_SPEED` | 15.0 | Maximum ego speed |
| `PREDICTION_HORIZON` | 10 | Future prediction steps |
| `GLOBAL_PLAN_INTERVAL` | 60 | Frames between global replanning |
| `RISK_THRESHOLDS` | safe=0.3, caution=0.5, warning=0.7, critical=0.85 | Risk level boundaries |
| `TTC_THRESHOLDS` | safe=5s, caution=3s, warning=2s, critical=1s | TTC severity |
| `RISK_WEIGHTS` | pedestrian=1.4, cattle=1.6, child=1.8 | Per-class risk amplifiers |
