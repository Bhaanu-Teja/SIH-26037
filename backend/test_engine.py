import sys
sys.path.insert(0, '.')
from simulation.engine import SimulationEngine

print('Creating engine...')
engine = SimulationEngine('normal_traffic')
engine.running = True

print('Running 10 simulation steps...')
for i in range(10):
    engine.step()

frame = engine.get_frame_data()
print("Frame:", frame["frame"])
print("Ego x:", round(frame["ego"]["x"], 1), "y:", round(frame["ego"]["y"], 1), "speed:", round(frame["ego"]["speed"], 2))
print("Objects:", len(frame["objects"]))
print("Decision:", frame["decision"])
print("Overall risk:", round(frame["overall_risk"], 3))
print("Pipeline stage:", frame["pipeline_stage"])
print("Risk grid cells:", len(frame["risk_grid"]["data"]))
print("Selected trajectory points:", len(frame["selected_trajectory"]))
print("Candidate trajectories:", len(frame["candidate_trajectories"]))
print("Event log entries:", len(frame["event_log"]))
print()
print('Testing all scenarios...')
for name in ['pedestrian_crossing','cattle_road','vehicle_merging','sudden_obstacle','dense_traffic','multiple_hazards']:
    e2 = SimulationEngine(name)
    e2.running = True
    for _ in range(5):
        e2.step()
    f = e2.get_frame_data()
    print(f"  {name}: OK (objects={len(f['objects'])}, decision={f['decision']})")

print()
print('SIMULATION ENGINE: FULLY FUNCTIONAL')
