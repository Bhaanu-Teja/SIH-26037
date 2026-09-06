# TRJNX Demo Guide
## SIH 2026 Live Demonstration Script

---

## Pre-Demo Setup (5 minutes before)

```bash
# Terminal 1 — Backend
cd SIH-26037/backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Frontend  
cd SIH-26037/frontend
npm run dev
```

Open `http://localhost:5173` — verify **● CONNECTED** in header.

---

## Demo Script (15 minutes)

### 1. Introduction (2 min)
Point to the dashboard and explain:
- **Left panel**: Scenario controls, simulation speed, manual spawn
- **Center**: Live road simulation with drivable-area-based planning
- **Right panel**: System intelligence — decision, TTC, risk, object table
- **Bottom**: Pipeline stages, explainability, event log

> *"This is not a lane-following system. The road has no painted lanes — the planner uses the full drivable area."*

---

### 2. Scenario 1 — Normal Traffic (1 min)

1. Select **"Normal Unstructured Traffic"**
2. Show vehicles, motorcycles, pedestrians moving without lane discipline
3. Point to **CONTINUE** decision and low risk (green)
4. Point to predicted trajectories (dashed lines from each object)

---

### 3. Scenario 2 — Pedestrian Crossing ⭐ (3 min)

1. Select **"Sudden Pedestrian Crossing"**
2. Click **▶ Start**
3. Wait ~3 seconds — pedestrian darts from the side

**Show judges:**
- Bounding box appears around pedestrian (Perception)
- ID label stays consistent across frames (Tracking)
- Dashed line shows predicted trajectory (Prediction)
- Risk heatmap (orange/red) appears ahead (Risk Field)
- Selected cyan trajectory curves away (Local Planner)
- Decision changes to **AVOID** (red badge)

**Point to Explainability Panel:**
> *"Pedestrian #1 predicted to intersect ego trajectory. TTC=1.8s. Alternative safe trajectory selected."*

---

### 4. Scenario 3 — Cattle on Road ⭐ (2 min)

1. Select **"Cattle Entering Road"**
2. Show larger uncertainty ellipse around cattle (more unpredictable)
3. Show expanded risk zone — safety margin for cattle is 60% larger
4. Decision shows **SLOW** or **AVOID**

> *"Cattle are classified as high-uncertainty objects. The risk margin expands proportionally."*

---

### 5. Scenario 5 — Unexpected Obstacle (2 min)

1. Select **"Unexpected Obstacle"**
2. Obstacle appears in ego path at t=5s
3. Show candidate trajectories (orange lines) — the straight path is rejected
4. Selected trajectory curves around obstacle

> *"The current-path candidate scores critically high collision risk. The planner selects the minimum-cost safe alternative."*

---

### 6. Scenario 7 — Multiple Simultaneous Hazards ⭐ (2 min)

1. Select **"Multiple Simultaneous Hazards"**
2. Show: cattle + merging vehicle + darting pedestrian all active
3. Overall Risk spikes to WARNING/CRITICAL level
4. Decision cycles between SLOW/AVOID
5. Replanning counter advances rapidly

> *"The system handles compound hazard scenarios — the risk field aggregates all threats simultaneously."*

---

### 7. Manual Spawn Demo (1 min)

With any scenario running:
1. Click **🚶 Spawn Pedestrian** — pedestrian appears ahead
2. Watch immediate detection → tracking → risk update → trajectory change

---

### 8. Pipeline Walkthrough (1 min)

Point to bottom Pipeline View:
- Each stage lights up as it runs
- Click any stage to see its current data
- Show REPLANNING stage confirms continuous operation

---

### 9. Comparison Point (1 min)

> *"A conventional lane-following system on this road would simply fail — there are no lane markings to follow. Our system operates purely on the drivable area polygon, which can be estimated from any road geometry regardless of markings."*

---

## Key Talking Points

| Judge Question | Answer |
|----------------|--------|
| "Is this YOLO?" | "Perception uses simulation-based detection now. The architecture uses `PerceptionEngine` abstraction — YOLOv8 is a drop-in replacement." |
| "Is the LSTM trained?" | "The baseline Kalman predictor is algorithmic. The `LSTMPredictor` interface is defined — connecting a trained model requires one file swap." |
| "Is this Hybrid A*?" | "It's a grid-based A* approximation — same search principle, without the continuous heading dimension. The architecture accepts a full Hybrid A* planner through the same interface." |
| "What dataset?" | "IDD (Indian Driving Dataset) adapter is implemented. Without local access, we use synthetic simulation data that replicates IDD road characteristics." |
| "How does replanning work?" | "Every 50ms: perceive → track → predict → risk → plan → decide → control. If an object changes direction, the risk field updates and a new trajectory is scored in the same cycle." |

---

## Emergency Fallbacks

- **Backend not connecting:** Restart with `python -m uvicorn main:app --port 8000`
- **Dashboard shows DISCONNECTED:** Refresh browser — WebSocket auto-reconnects
- **Simulation too fast:** Set speed to **0.5x** for judge demonstration
- **Scenario reset:** Click **⏹ Reset** to restart current scenario

---

*TRJNX | SIH 2026 | Team Trajnex | PS: SIH26037*
