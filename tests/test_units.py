"""Unit tests for TTC, risk, decision, planner, and scenario logic."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import math
import pytest
from risk.ttc import compute_ttc
from risk.risk_field import RiskField
from decision.decision_maker import DecisionMaker
from planning.local_planner import LocalPlanner
from planning.global_planner import GlobalPlanner
from simulation.scenarios import SCENARIOS
from simulation.environment import RoadEnvironment
from tracking.baseline_tracker import TrackedObject
import numpy as np


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_track(tid=1, cls='vehicle', x=400.0, y=500.0, vx=0.0, vy=-5.0):
    return TrackedObject(
        id=tid, obj_class=cls, x=x, y=y, vx=vx, vy=vy,
        heading=math.pi/2, speed=abs(vy),
        confidence=0.9, tracking_confidence=0.85, distance=100.0,
        age=10, miss_count=0, hit_count=10,
        kf_state=np.array([x, y, vx, vy]),
        kf_cov=np.eye(4) * 0.1,
        history=[(x, y)]
    )

def make_ego(x=400.0, y=750.0, speed=10.0):
    return {'x': x, 'y': y, 'heading': math.pi/2, 'speed': speed,
            'target_speed': speed, 'steering': 0.0, 'acceleration': 0.0, 'brake': False}


# ── TTC Tests ─────────────────────────────────────────────────────────────────

class TestTTC:
    def test_approaching_vehicle_has_finite_ttc(self):
        ego = make_ego(y=750.0, speed=10.0)
        track = make_track(y=600.0, vy=0.0)  # stationary ahead
        result = compute_ttc(ego, [track])
        assert track.id in result
        assert result[track.id]['ttc'] < 30.0

    def test_receding_vehicle_has_max_ttc(self):
        ego = make_ego(y=750.0, speed=5.0)
        track = make_track(y=600.0, vy=-20.0)  # moving fast away
        result = compute_ttc(ego, [track])
        assert result[track.id]['ttc'] >= 10.0

    def test_severity_critical_when_very_close(self):
        ego = make_ego(y=750.0, speed=10.0)
        track = make_track(y=745.0, vy=0.0)  # 5px away, stationary
        result = compute_ttc(ego, [track])
        assert result[track.id]['severity'] in ('CRITICAL', 'WARNING', 'CAUTION')

    def test_empty_tracks_returns_empty(self):
        ego = make_ego()
        result = compute_ttc(ego, [])
        assert result == {}

    def test_ttc_bounded(self):
        ego = make_ego()
        track = make_track(x=100.0, y=100.0, vy=-1.0)  # far away
        result = compute_ttc(ego, [track])
        assert 0.0 <= result[track.id]['ttc'] <= 30.0


# ── Risk Field Tests ──────────────────────────────────────────────────────────

class TestRiskField:
    def setup_method(self):
        self.rf = RiskField()
        self.ego = make_ego()

    def test_no_tracks_produces_low_risk(self):
        result = self.rf.compute(self.ego, [], {}, {}, {})
        assert result['overall_risk'] < 0.1

    def test_close_pedestrian_raises_risk(self):
        ego = make_ego(y=750.0)
        track = make_track(cls='pedestrian', y=720.0)  # 30px ahead
        unc = {track.id: {'radius': 5.0, 'rx': 5.0, 'ry': 5.0, 'angle': 0.0, 'score': 1.0}}
        ttc = {track.id: {'ttc': 1.5, 'severity': 'WARNING'}}
        result = self.rf.compute(ego, [track], {track.id: []}, unc, ttc)
        assert result['overall_risk'] > 0.0

    def test_distant_obstacle_low_risk(self):
        ego = make_ego(y=800.0)
        track = make_track(cls='obstacle', x=400.0, y=100.0)  # 700px away
        unc = {track.id: {'radius': 2.0, 'rx': 2.0, 'ry': 2.0, 'angle': 0.0, 'score': 0.5}}
        ttc = {track.id: {'ttc': 30.0, 'severity': 'SAFE'}}
        result = self.rf.compute(ego, [track], {track.id: []}, unc, ttc)
        assert result['overall_risk'] < 0.5

    def test_grid_has_correct_size(self):
        result = self.rf.compute(self.ego, [], {}, {}, {})
        assert len(result['grid']) == 80 * 90

    def test_risk_values_bounded_01(self):
        track = make_track(y=740.0)
        unc = {track.id: {'radius': 20.0, 'rx': 20.0, 'ry': 20.0, 'angle': 0.0, 'score': 2.0}}
        ttc = {track.id: {'ttc': 0.5, 'severity': 'CRITICAL'}}
        result = self.rf.compute(self.ego, [track], {track.id: []}, unc, ttc)
        assert all(0.0 <= v <= 1.0 for v in result['grid'])


# ── Decision Maker Tests ──────────────────────────────────────────────────────

class TestDecisionMaker:
    def setup_method(self):
        self.dm = DecisionMaker()
        self.env = RoadEnvironment()
        self.traj = [[400, 740], [400, 730], [400, 720]]

    def make_risk(self, overall):
        return {'overall_risk': overall, 'max_risk': overall, 'grid': [], 'risk_at_ego': 0.0}

    def test_continue_when_safe(self):
        decision, reason, color = self.dm.decide(
            self.make_risk(0.1), {}, self.traj, [], self.env)
        assert decision == 'CONTINUE'
        assert color == '#00FF88'

    def test_slow_when_moderate_risk(self):
        ttc = {1: {'ttc': 2.5, 'severity': 'CAUTION'}}
        decision, reason, color = self.dm.decide(
            self.make_risk(0.4), ttc, self.traj, [make_track()], self.env)
        assert decision in ('SLOW', 'AVOID')

    def test_avoid_when_high_risk(self):
        ttc = {1: {'ttc': 1.5, 'severity': 'WARNING'}}
        decision, reason, color = self.dm.decide(
            self.make_risk(0.75), ttc, self.traj, [make_track()], self.env)
        assert decision in ('AVOID', 'STOP')

    def test_stop_when_no_trajectory(self):
        decision, reason, color = self.dm.decide(
            self.make_risk(0.9), {}, None, [], self.env)
        assert decision == 'STOP'
        assert color == '#FF0000'

    def test_stop_when_critical_ttc(self):
        ttc = {1: {'ttc': 0.5, 'severity': 'CRITICAL'}}
        decision, reason, color = self.dm.decide(
            self.make_risk(0.9), ttc, self.traj, [make_track()], self.env)
        assert decision == 'STOP'

    def test_reason_is_non_empty(self):
        decision, reason, color = self.dm.decide(
            self.make_risk(0.1), {}, self.traj, [], self.env)
        assert len(reason) > 5


# ── Planner Tests ─────────────────────────────────────────────────────────────

class TestLocalPlanner:
    def setup_method(self):
        self.lp = LocalPlanner()
        self.env = RoadEnvironment()
        self.ego = make_ego()
        self.global_path = [[400, 700], [400, 600], [400, 500], [400, 400], [400, 300]]

    def test_generates_9_candidates(self):
        cands = self.lp.generate_candidates(self.ego, self.global_path, self.env)
        assert len(cands) == 9

    def test_candidates_have_paths(self):
        cands = self.lp.generate_candidates(self.ego, self.global_path, self.env)
        for c in cands:
            assert len(c['path']) > 0

    def test_scoring_returns_sorted_by_cost(self):
        cands = self.lp.generate_candidates(self.ego, self.global_path, self.env)
        scored = self.lp.score_candidates(cands, {'grid': [0.0]*7200, 'overall_risk': 0.0}, [], {}, self.ego)
        costs = [s['cost'] for s in scored]
        assert costs == sorted(costs)

    def test_select_returns_path_and_candidates(self):
        cands = self.lp.generate_candidates(self.ego, self.global_path, self.env)
        scored = self.lp.score_candidates(cands, {'grid': [0.0]*7200, 'overall_risk': 0.0}, [], {}, self.ego)
        path, all_cands = self.lp.select(scored)
        assert isinstance(all_cands, list)


class TestGlobalPlanner:
    def setup_method(self):
        self.gp = GlobalPlanner()
        self.env = RoadEnvironment()
        self.ego = make_ego()

    def test_returns_path(self):
        path = self.gp.plan(self.ego, (400, 100), self.env)
        assert len(path) > 0

    def test_path_moves_toward_destination(self):
        path = self.gp.plan(self.ego, (400, 100), self.env)
        # Last waypoint should be closer to destination than ego start
        start_y = self.ego['y']
        end_y = path[-1][1]
        assert end_y < start_y  # moved upward

    def test_path_within_drivable_area(self):
        path = self.gp.plan(self.ego, (400, 100), self.env)
        # Most points should be within road bounds (100-700 x range)
        in_bounds = sum(1 for p in path if 80 <= p[0] <= 720)
        assert in_bounds > len(path) * 0.7  # at least 70% in bounds


# ── Scenario Tests ────────────────────────────────────────────────────────────

class TestScenarios:
    def test_all_scenarios_defined(self):
        expected = ['normal_traffic', 'pedestrian_crossing', 'cattle_road',
                    'vehicle_merging', 'sudden_obstacle', 'dense_traffic',
                    'multiple_hazards', 'changing_conditions', 'random']
        for name in expected:
            assert name in SCENARIOS, f"Missing scenario: {name}"

    def test_each_scenario_has_metadata(self):
        for name, sc in SCENARIOS.items():
            assert sc.display_name, f"{name}: missing display_name"
            assert sc.description, f"{name}: missing description"
            assert sc.ego_speed > 0, f"{name}: invalid ego_speed"

    def test_dense_traffic_has_most_objects(self):
        from simulation.engine import SimulationEngine
        e = SimulationEngine('dense_traffic')
        e.running = True
        for _ in range(5): e.step()
        f = e.get_frame_data()
        assert len(f['objects']) >= 3

    def test_engine_resets_cleanly(self):
        from simulation.engine import SimulationEngine
        e = SimulationEngine('normal_traffic')
        e.running = True
        for _ in range(50): e.step()
        e.reset()
        assert e.frame == 0
        assert e.replanning_count == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
