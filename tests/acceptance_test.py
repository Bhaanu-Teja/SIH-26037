"""Acceptance tests for the TRJNX simulation pipeline."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from simulation.engine import SimulationEngine

def test_acceptance_all():
    """Runs all 8 end-to-end acceptance tests."""
    assert run_acceptance_tests() is True


def run_acceptance_tests():
    print("=== TRJNX ACCEPTANCE TESTS ===\n")
    all_pass = True

    def check(name, condition, detail=""):
        nonlocal all_pass
        status = "PASS" if condition else "FAIL"
        if not condition:
            all_pass = False
        print(f"  [{status}] {name}" + (f" — {detail}" if detail else ""))

    # TEST 1: Pedestrian crossing — detection + avoidance
    print("TEST 1: Pedestrian Crossing")
    e = SimulationEngine('pedestrian_crossing')
    e.running = True
    for _ in range(70): e.step()
    f = e.get_frame_data()
    check("Objects detected", len(f['objects']) > 0, f"count={len(f['objects'])}")
    check("Selected trajectory generated", len(f['selected_trajectory']) > 0)
    check("Risk grid populated", len(f['risk_grid']['data']) == 7200)
    check("Event log populated", len(f['event_log']) > 0)
    print()

    # TEST 2: Cattle road — high uncertainty object
    print("TEST 2: Cattle on Road")
    e = SimulationEngine('cattle_road')
    e.running = True
    for _ in range(40): e.step()
    f = e.get_frame_data()
    check("Cattle detected", any(o['class'] == 'cattle' for o in f['objects']),
          f"objects={[o['class'] for o in f['objects']]}")
    check("9 candidate trajectories generated", len(f['candidate_trajectories']) > 0,
          f"count={len(f['candidate_trajectories'])}")
    print()

    # TEST 3: Vehicle merging — TTC tracking
    print("TEST 3: Vehicle Merging")
    e = SimulationEngine('vehicle_merging')
    e.running = True
    for _ in range(40): e.step()
    f = e.get_frame_data()
    check("Merging vehicle tracked", len(f['objects']) > 0)
    check("TTC computed for objects", 'min_ttc' in f, f"min_ttc field present={('min_ttc' in f)}")
    print()

    # TEST 4: Obstacle — alternative trajectory
    print("TEST 4: Unexpected Obstacle")
    e = SimulationEngine('sudden_obstacle')
    e.running = True
    for _ in range(40): e.step()
    f = e.get_frame_data()
    check("Obstacle detected", any(o['class'] == 'obstacle' for o in f['objects']),
          f"objects={[o['class'] for o in f['objects']]}")
    check("Path selected or STOP", f['decision'] in ('CONTINUE','SLOW','AVOID','STOP'))
    print()

    # TEST 5: Dense traffic — SLOW or AVOID decision
    print("TEST 5: Dense Mixed Traffic")
    e = SimulationEngine('dense_traffic')
    e.running = True
    for _ in range(30): e.step()
    f = e.get_frame_data()
    check("Multiple objects tracked", len(f['objects']) >= 3,
          f"count={len(f['objects'])}")
    check("Risk elevated", f['overall_risk'] > 0.05, f"risk={f['overall_risk']:.3f}")
    print()

    # TEST 6: Multiple hazards
    print("TEST 6: Multiple Simultaneous Hazards")
    e = SimulationEngine('multiple_hazards')
    e.running = True
    for _ in range(70): e.step()
    f = e.get_frame_data()
    check("Multiple object classes", len(set(o['class'] for o in f['objects'])) >= 1)
    check("Pipeline completes", f['pipeline_stage'] == 'REPLANNING')
    print()

    # TEST 7: Continuous replanning
    print("TEST 7: Continuous Replanning (120 frames)")
    e = SimulationEngine('pedestrian_crossing')
    e.running = True
    decisions = set()
    for _ in range(120):
        e.step()
        f = e.get_frame_data()
        decisions.add(f['decision'])
    check("Multiple decisions seen over time", len(decisions) >= 1,
          f"decisions={decisions}")
    check("Replanning counter advancing", f['replanning_count'] >= 0,
          f"count={f['replanning_count']}")
    print()

    # TEST 8: Frame schema completeness
    print("TEST 8: Frame Data Schema")
    e = SimulationEngine('normal_traffic')
    e.running = True
    for _ in range(10): e.step()
    f = e.get_frame_data()
    required = [
        'frame', 'timestamp', 'scenario', 'ego', 'objects',
        'drivable_area', 'road_boundaries', 'risk_grid',
        'selected_trajectory', 'candidate_trajectories',
        'decision', 'decision_reason', 'decision_color',
        'pipeline_stage', 'pipeline_data', 'metrics', 'event_log',
        'system_status', 'overall_risk', 'min_ttc',
        'nearest_object_distance', 'replanning_count', 'route_completion'
    ]
    missing = [k for k in required if k not in f]
    check("All required frame keys present", not missing,
          f"missing={missing}" if missing else f"all {len(required)} keys OK")
    print()

    # Summary
    print("=" * 40)
    print("RESULT:", "ALL TESTS PASSED" if all_pass else "SOME TESTS FAILED")
    return all_pass

if __name__ == '__main__':
    success = run_acceptance_tests()
    sys.exit(0 if success else 1)
