# TRJNX — Adaptive Autonomous Navigation
### SIH 2026 | Problem Statement: SIH26037 | Team: Trajnex

> **Research Prototype** — Simulation-based validation of adaptive path planning and collision avoidance for unstructured Indian roads. Not production-ready autonomous driving.

---

## 📋 Project Overview

TRJNX is an interactive browser-based simulation demonstrating a complete autonomous navigation pipeline for Indian unstructured roads — where conventional lane-based assumptions fail.

The system handles:
- Missing / unclear lane markings
- Mixed, non-lane-based traffic  
- Sudden pedestrian movement
- Informal vehicle merging
- Cattle / animal movement
- Unexpected obstacles
- Changing traffic conditions

**Core Innovation:** Drivable-area-based planning instead of lane-marking dependency.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Browser Dashboard (React + TypeScript + Canvas)         │
│  ┌──────────┐  ┌─────────────────┐  ┌───────────────┐  │
│  │  Control │  │ Simulation View │  │  Intelligence │  │
│  │  Panel   │  │   (Canvas 2D)   │  │    Panel      │  │
│  └──────────┘  └─────────────────┘  └───────────────┘  │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Pipeline | Explainability | Event Log           │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────┬───────────────────────────┘
                              │ WebSocket (JSON @20Hz)
┌─────────────────────────────▼───────────────────────────┐
│  FastAPI Backend (Python)                                │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │Perception│  │ Tracking │  │Prediction│              │
│  │(Sim/YOLO)│  │(Kalman)  │  │(Kalman/  │              │
│  └────┬─────┘  └────┬─────┘  │ LSTM stub│              │
│       │              │        └────┬─────┘              │
│  ┌────▼──────────────▼────────────▼─────────────────┐  │
│  │           Dynamic Risk Field (APF)                │  │
│  └────────────────────┬──────────────────────────────┘  │
│  ┌────────────────────▼──────────────────────────────┐  │
│  │   Global Planner (A*)  +  Local Planner (DWA)     │  │
│  └────────────────────┬──────────────────────────────┘  │
│  ┌────────────────────▼──────────────────────────────┐  │
│  │  Decision: CONTINUE / SLOW / AVOID / STOP         │  │
│  └────────────────────┬──────────────────────────────┘  │
│  ┌────────────────────▼──────────────────────────────┐  │
│  │  Vehicle Controller (Kinematic Bicycle Model)      │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend UI | React 18 + TypeScript + Vite |
| Simulation rendering | HTML5 Canvas 2D API |
| Backend API | Python 3.13 + FastAPI |
| Real-time comms | WebSocket (JSON frames @ ~20 Hz) |
| Math / numerics | NumPy 2.4, SciPy 1.17 |
| Tracking assignment | SciPy `linear_sum_assignment` (Hungarian) |

---

## 📦 Installation

### Prerequisites
- Python 3.10+ 
- Node.js 18+
- npm 9+

### Backend Setup
```bash
cd backend
pip install fastapi uvicorn websockets pydantic numpy scipy
```

### Frontend Setup
```bash
cd frontend
npm install
```

---

## 🚀 Running the Application

### Step 1: Start Backend
```bash
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Backend available at: `http://localhost:8000`

### Step 2: Start Frontend
```bash
cd frontend
npm run dev
```
Dashboard available at: `http://localhost:5173`

### Step 3: Open Dashboard
Open `http://localhost:5173` in your browser. The dashboard automatically connects to the backend via WebSocket and begins the simulation.

---

## 🎬 Scenarios

| # | Scenario | Description |
|---|----------|-------------|
| 1 | Normal Unstructured Traffic | Mixed vehicles, motorcycles, pedestrians — no lanes |
| 2 | Sudden Pedestrian Crossing | Pedestrian darts across road at t=3s |
| 3 | Cattle Entering Road | Cattle wander onto road from shoulder |
| 4 | Vehicle Suddenly Merging | Vehicle aggressively merges into ego path |
| 5 | Unexpected Obstacle | Stationary obstacle appears in ego path |
| 6 | Dense Mixed Traffic | 10+ objects in chaotic Indian road mix |
| 7 | Multiple Simultaneous Hazards | Cattle + pedestrian + merging vehicle at once |
| 8 | Changing Traffic Conditions | Progressive density increase + obstacle |
| R | 🎲 Random | Random scenario selection |

---

## 🧮 Algorithm Explanation

### Perception (Simulation-based)
- **Type:** Simulation-based (YOLO-replaceable)
- Objects detected from simulation state with Gaussian position noise
- Each detection: ID, class, x/y, velocity, confidence, bounding box, distance

### Multi-Object Tracking (Algorithmic — DeepSORT/ByteTrack concept)
- Hungarian algorithm assignment using `scipy.optimize.linear_sum_assignment`
- Kalman filter state update for each track: `[x, y, vx, vy]`
- Persistent object IDs across frames, tracking confidence scoring

### Motion Prediction (Algorithmic — Kalman baseline)
- **Implementation:** Baseline Kalman predictor (LSTM architecture stub provided)
- Constant-velocity prediction for 10 future timesteps (0.5s horizon)
- Uncertainty grows with tracking confidence loss and class-based factors

### Uncertainty Estimation (Algorithmic)
- Base uncertainty from Kalman covariance
- Class multipliers: cattle=2.0x, pedestrian=1.5x, vehicle=0.8x
- Tracking multiplier: `1.0 + (1.0 - tracking_confidence)`
- Uncertainty directly expands safety margins in risk field

### TTC — Time To Collision (Algorithmic)
- Relative closing speed projection: `closing_speed = -(dx·dvx + dy·dvy) / dist`
- TTC = distance / closing_speed
- Severity: SAFE >5s, CAUTION >3s, WARNING >2s, CRITICAL ≤1s

### Dynamic Risk Field (Algorithmic — APF-style)
- Gaussian potential fields centered on each object
- σ = SAFETY_MARGIN + uncertainty_radius × 3 × class_weight
- TTC multiplier amplifies risk for approaching objects
- Predicted path contributes diminishing risk corridor (expanding with time)
- Grid resolution: 10px/cell over 800×900 canvas

### Global Planning (Algorithmic — Hybrid A* approximation)
- Grid-based A* through drivable area at 10px cell resolution
- 8-directional movement with diagonal cost √2
- Center-road preference penalty
- Falls back to straight-line clipped to drivable area

### Local Planning (Algorithmic — DWA concept)
- 9 candidate trajectories at steering angles [-0.4, -0.3, ..., 0.4] rad
- Kinematic simulation: 15 steps × 10px ≈ 150px forward
- **6-factor trajectory cost:**
  - Collision risk (40%) — from risk grid samples
  - TTC risk (20%) — proximity to object corridors
  - Uncertainty cost (10%) — nearby uncertain objects
  - Smoothness (10%) — heading change sum
  - Progress (10%) — alignment with goal direction
  - Boundary violation (10%) — drivable area compliance

### Decision Making (Rule-based)
```
No safe path → STOP
TTC < 1.0s   → STOP
Risk > 0.85 or TTC < 2.0s → AVOID
Risk > 0.70 or TTC < 3.0s → SLOW
Risk > 0.50             → SLOW (caution)
Otherwise               → CONTINUE
```

### Vehicle Control (Simulation — Kinematic Bicycle Model)
- Speed control based on decision (STOP=0, SLOW=50%, AVOID=70%, CONTINUE=100%)
- Steering from waypoint heading error
- Position update: `x += v·cos(θ)·dt`, `y -= v·sin(θ)·dt`

---

## 📊 Dataset Integration

### IDD Dataset (Indian Driving Dataset)
Architecture supports IDD via the `DatasetAdapter` interface in `backend/dataset/adapter.py`.

**To integrate IDD:**
1. Download from https://idd.insaan.iiit.ac.in/
2. Set `IDD_PATH` in `backend/config/settings.py`
3. Replace `SimulationPerception` with `IDDAdapter` + `YOLOPerception` in `engine.py`

See `backend/dataset/README.md` for detailed instructions.

---

## 🎯 YOLO Integration

```python
# Replace in backend/simulation/engine.py:
# FROM:
self.perception = SimulationPerception()
# TO:
self.perception = YOLOPerception(model_path='path/to/yolov8.pt')
```

Install: `pip install ultralytics`  
Requires: YOLOv8 model trained on IDD or similar Indian road dataset.

---

## ⚠️ Limitations

- Simulation-based perception (not real camera input)
- Kalman baseline prediction (no trained LSTM)
- Grid A* approximation (not full Hybrid A*)
- Kinematic bicycle model (not full vehicle dynamics)
- Single-agent planning (no multi-agent cooperation)
- 2D only (no 3D/point cloud perception)

---

## 🔮 Future Work

1. Integration with actual YOLOv8/RT-DETR models trained on IDD dataset
2. LSTM/Transformer trajectory prediction
3. Full Hybrid A* with vehicle kinematic constraints
4. MPC-based local planning
5. ROS2 integration for real hardware
6. 3D simulation with LiDAR
7. Multi-agent scenario support
8. V2X communication simulation

---

## 🎤 SIH Demonstration Guide

See `DEMO_GUIDE.md` for the complete live demonstration script.

### Quick Demo Steps:
1. Open `http://localhost:5173`
2. Select **"Sudden Pedestrian Crossing"** scenario
3. Click **▶ Start**
4. Watch: Detection → Tracking → Prediction → Risk → AVOID decision
5. Switch to **"Multiple Simultaneous Hazards"**
6. Use **Manual Spawn** buttons to add objects live
7. Show the **Explainability Panel** to judges

---

## 🧪 Running Tests

```bash
# Unit tests
cd SIH-26037
python -m pytest tests/test_units.py -v

# Acceptance tests
python tests/acceptance_test.py
```

---

*TRJNX — Research Prototype | SIH 2026 | Team Trajnex*
