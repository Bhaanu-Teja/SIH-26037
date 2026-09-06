import math
import random
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple

from config.settings import config
from simulation.environment import RoadEnvironment
from simulation.scenarios import SCENARIOS, ScenarioConfig
from perception.simulation_perception import SimulationPerception
from tracking.baseline_tracker import BaselineTracker
from prediction.kalman_predictor import KalmanPredictor
from risk.ttc import compute_ttc
from risk.risk_field import RiskField
from planning.global_planner import GlobalPlanner
from planning.local_planner import LocalPlanner
from decision.decision_maker import DecisionMaker
from control.vehicle_controller import VehicleController


@dataclass
class SimObject:
    id: int
    obj_class: str
    x: float
    y: float
    vx: float
    vy: float
    heading: float
    speed: float
    behavior: str
    active: bool = True
    age: int = 0
    direction_timer: float = 0.0  # for wandering/walking direction changes


class SimulationEngine:
    def __init__(self, scenario_name: str = 'normal_traffic'):
        self.environment = RoadEnvironment()
        self.perception = SimulationPerception()
        self.tracker = BaselineTracker()
        self.predictor = KalmanPredictor()
        self.risk_engine = RiskField()
        self.global_planner = GlobalPlanner()
        self.local_planner = LocalPlanner()
        self.decision_maker = DecisionMaker()
        self.controller = VehicleController()

        self.metrics: Dict = {}
        self.event_log: List[Dict] = []
        self.running: bool = False
        self.speed_multiplier: float = 1.0
        self.next_obj_id: int = 1
        self.frame: int = 0
        self.objects: List[SimObject] = []
        self.scenario_config: Optional[ScenarioConfig] = None

        # Pipeline state
        self.pipeline_stage: str = 'INIT'
        self.ego_state: Dict = {}
        self.global_path: List = []
        self.selected_trajectory: List = []
        self.candidate_trajectories: List = []
        self.current_decision: str = 'CONTINUE'
        self.decision_reason: str = 'Initialising'
        self.decision_color: str = '#00FF88'
        self.overall_risk: float = 0.0
        self.min_ttc_val: float = 30.0
        self.replanning_count: int = 0
        self.last_predictions: Dict = {}
        self.last_uncertainties: Dict = {}
        self.last_ttc_data: Dict = {}
        self.last_tracks: List = []

        self.set_scenario(scenario_name)

    # ------------------------------------------------------------------ #
    #  Scenario management                                                 #
    # ------------------------------------------------------------------ #

    def set_scenario(self, name: str):
        if name == 'random':
            name = random.choice([k for k in SCENARIOS if k != 'random'])
        self.reset(name)

    def reset(self, scenario_name: Optional[str] = None):
        if scenario_name:
            self.scenario_config = SCENARIOS.get(scenario_name, SCENARIOS['normal_traffic'])
        self.environment.reset()
        self.tracker.reset()
        self.global_planner.cached_path = []
        self.global_planner.cache_key = None

        self.frame = 0
        self.objects = []
        self.next_obj_id = 1
        self.event_log = []
        self.replanning_count = 0
        self.global_path = []
        self.selected_trajectory = []
        self.candidate_trajectories = []
        self.current_decision = 'CONTINUE'
        self.decision_reason = 'Scenario started'
        self.decision_color = '#00FF88'
        self.pipeline_stage = 'INIT'
        self.overall_risk = 0.0
        self.min_ttc_val = 30.0
        self.last_predictions = {}
        self.last_uncertainties = {}
        self.last_ttc_data = {}
        self.last_tracks = []

        self.ego_state = {
            'x': float(config.EGO_START[0]),
            'y': float(config.EGO_START[1]),
            'heading': math.pi / 2,  # pointing up (toward y=0)
            'speed': self.scenario_config.ego_speed,
            'target_speed': self.scenario_config.ego_speed,
            'steering': 0.0,
            'acceleration': 0.0,
            'brake': False,
        }

        self.metrics = {
            'collision_count': 0, 'near_misses': 0,
            'avg_ttc': 30.0, 'min_ttc': 30.0,
            'avg_risk': 0.0, 'avg_speed': 0.0,
            'emergency_stops': 0, 'successful_avoidances': 0,
            'replanning_count': 0, 'route_completion': 0.0,
        }

        for obj in self.scenario_config.initial_objects:
            self._spawn_object(obj)

        self.add_event('SYSTEM', f'Scenario started: {self.scenario_config.display_name}', 'INFO')

    # ------------------------------------------------------------------ #
    #  Object management                                                   #
    # ------------------------------------------------------------------ #

    def _spawn_object(self, obj_cfg: Dict):
        # Support both 'class' (initial_objects) and 'obj_class' (event_triggers)
        cls = obj_cfg.get('class') or obj_cfg.get('obj_class', 'vehicle')
        speed = math.sqrt(obj_cfg['vx'] ** 2 + obj_cfg['vy'] ** 2)
        heading = math.atan2(-obj_cfg['vy'], obj_cfg['vx'])
        obj = SimObject(
            id=self.next_obj_id,
            obj_class=cls,
            x=obj_cfg['x'], y=obj_cfg['y'],
            vx=obj_cfg['vx'], vy=obj_cfg['vy'],
            heading=heading, speed=speed,
            behavior=obj_cfg.get('behavior', 'walking'),
        )
        self.objects.append(obj)
        self.next_obj_id += 1
        self.add_event('DETECTION', f'{obj.obj_class.capitalize()} #{obj.id} spawned at ({obj.x:.0f},{obj.y:.0f})', 'INFO')

    def add_object(self, obj_class: str, x: float, y: float, vx: float, vy: float, behavior: str = 'walking'):
        self._spawn_object({'class': obj_class, 'x': x, 'y': y, 'vx': vx, 'vy': vy, 'behavior': behavior})

    # ------------------------------------------------------------------ #
    #  Event log                                                           #
    # ------------------------------------------------------------------ #

    def add_event(self, evt_type: str, message: str, severity: str = 'INFO'):
        ts = time.strftime('%H:%M:%S')
        entry = {'time': ts, 'type': evt_type, 'message': message, 'severity': severity}
        self.event_log.append(entry)
        if len(self.event_log) > 100:
            self.event_log = self.event_log[-100:]

    # ------------------------------------------------------------------ #
    #  Physics                                                             #
    # ------------------------------------------------------------------ #

    def _update_object_physics(self, obj: SimObject, dt: float):
        obj.age += 1
        obj.direction_timer -= dt

        b = obj.behavior

        if b == 'stationary':
            obj.vx = 0.0
            obj.vy = 0.0
            return

        if b == 'driving':
            # Gradually move toward road centre if drifting
            cx = config.CANVAS_W / 2
            drift = (cx - obj.x) * 0.002
            obj.vx += drift
            # Add subtle speed variation
            obj.vy += random.gauss(0, 0.05)
            obj.vy = max(-10.0, min(-2.0, obj.vy))

        elif b == 'walking':
            if obj.direction_timer <= 0:
                obj.vx += random.gauss(0, 0.3)
                obj.vy += random.gauss(0, 0.2)
                obj.vx = max(-1.5, min(1.5, obj.vx))
                obj.vy = max(-1.0, min(1.0, obj.vy))
                obj.direction_timer = random.uniform(1.5, 3.5)

        elif b == 'wandering':
            # Cattle-like: slow meandering with occasional direction changes
            if obj.direction_timer <= 0:
                angle = obj.heading + random.gauss(0, 0.6)
                new_speed = random.uniform(0.5, 2.5)
                obj.vx = new_speed * math.cos(angle)
                obj.vy = -new_speed * math.sin(angle)
                obj.direction_timer = random.uniform(1.0, 3.0)

        elif b == 'merging':
            # Merge toward road centre
            target_x = 400.0
            obj.vx = (target_x - obj.x) * 0.03
            obj.vy = max(-7.0, obj.vy - 0.01)

        elif b == 'darting':
            # Fast crossing pedestrian — moves quickly across road
            # Keep horizontal velocity, slight forward drift
            obj.vy = min(0.2, obj.vy)

        elif b == 'crossing':
            # Steady cross-road pedestrian
            pass

        # Update position
        obj.x += obj.vx * dt
        obj.y += obj.vy * dt
        obj.speed = math.sqrt(obj.vx ** 2 + obj.vy ** 2)
        if obj.speed > 0.01:
            obj.heading = math.atan2(-obj.vy, obj.vx)

        # Boundary correction — keep objects on road (except obstacles)
        if obj.behavior != 'stationary':
            lx = 100 + 20 * math.sin(obj.y * 0.015 + self.environment.phase)
            rx = 700 - 20 * math.sin(obj.y * 0.013 + self.environment.phase2)
            margin = 5.0
            if obj.x < lx + margin:
                obj.x = lx + margin
                obj.vx = abs(obj.vx)
            elif obj.x > rx - margin:
                obj.x = rx - margin
                obj.vx = -abs(obj.vx)

        # Remove objects that have passed the destination or gone too far
        if obj.y < 50 or obj.y > config.CANVAS_H + 50:
            obj.active = False

    # ------------------------------------------------------------------ #
    #  Main simulation step                                                #
    # ------------------------------------------------------------------ #

    def step(self):
        if not self.running:
            return

        dt = config.SIM_DT * self.speed_multiplier
        current_time = self.frame * config.SIM_DT

        # ── Process scenario triggers ──────────────────────────────────
        for trig in self.scenario_config.event_triggers:
            if abs(current_time - trig['time']) < config.SIM_DT:
                self._spawn_object(trig)
                self.add_event('SCENARIO', f"Trigger: {trig['obj_class']} spawned", 'WARNING')

        # ── Update object physics ──────────────────────────────────────
        self.pipeline_stage = 'PERCEPTION'
        for obj in self.objects:
            if obj.active:
                self._update_object_physics(obj, dt)
        self.objects = [o for o in self.objects if o.active]

        # ── Perception ────────────────────────────────────────────────
        active_objects = [o for o in self.objects if o.active]
        detections = self.perception.detect(active_objects, self.ego_state)

        # ── Tracking ──────────────────────────────────────────────────
        self.pipeline_stage = 'TRACKING'
        tracks = self.tracker.update(detections)
        self.last_tracks = tracks

        # Log new detections
        if self.frame % 40 == 0 and tracks:
            self.add_event('TRACKING', f'{len(tracks)} objects tracked', 'INFO')

        # ── Prediction ────────────────────────────────────────────────
        self.pipeline_stage = 'PREDICTION'
        predictions = self.predictor.predict(tracks)
        uncertainties = self.predictor.get_uncertainties(tracks)
        self.last_predictions = predictions
        self.last_uncertainties = uncertainties

        # ── TTC + Risk ────────────────────────────────────────────────
        self.pipeline_stage = 'UNCERTAINTY'
        ttc_data = compute_ttc(self.ego_state, tracks)
        self.last_ttc_data = ttc_data

        self.pipeline_stage = 'RISK_FIELD'
        risk_data = self.risk_engine.compute(
            self.ego_state, tracks, predictions, uncertainties, ttc_data
        )
        self.overall_risk = risk_data['overall_risk']

        # Compute min TTC
        if ttc_data:
            self.min_ttc_val = min(v['ttc'] for v in ttc_data.values())
        else:
            self.min_ttc_val = 30.0

        # Log risk events
        if self.min_ttc_val < config.TTC_THRESHOLDS['warning']:
            self.add_event('RISK', f'TTC={self.min_ttc_val:.1f}s — WARNING', 'WARNING')
        if self.min_ttc_val < config.TTC_THRESHOLDS['critical']:
            self.add_event('RISK', f'TTC={self.min_ttc_val:.1f}s — CRITICAL', 'CRITICAL')

        # ── Global Planning ───────────────────────────────────────────
        self.pipeline_stage = 'GLOBAL_PLANNING'
        if self.frame % config.GLOBAL_PLAN_INTERVAL == 0 or not self.global_path:
            self.global_path = self.global_planner.plan(
                self.ego_state, config.EGO_DEST, self.environment
            )

        # ── Local Planning ────────────────────────────────────────────
        self.pipeline_stage = 'LOCAL_PLANNING'
        candidates = self.local_planner.generate_candidates(
            self.ego_state, self.global_path, self.environment
        )
        scored = self.local_planner.score_candidates(
            candidates, risk_data, tracks, ttc_data, self.ego_state
        )
        selected_traj, all_candidates = self.local_planner.select(scored)
        self.selected_trajectory = selected_traj or []
        self.candidate_trajectories = all_candidates

        # ── Decision ──────────────────────────────────────────────────
        self.pipeline_stage = 'DECISION'
        prev_decision = self.current_decision
        self.current_decision, self.decision_reason, self.decision_color = \
            self.decision_maker.decide(
                risk_data, ttc_data, selected_traj, tracks, self.environment
            )

        # Log decision changes
        if self.current_decision != prev_decision:
            sev = 'CRITICAL' if self.current_decision == 'STOP' else \
                  'WARNING' if self.current_decision in ('AVOID', 'SLOW') else 'SUCCESS'
            self.add_event('DECISION', f'Decision: {self.current_decision} — {self.decision_reason}', sev)
            if self.current_decision == 'AVOID':
                self.metrics['successful_avoidances'] += 1
            if self.current_decision == 'STOP':
                self.metrics['emergency_stops'] += 1

        # Track replanning
        if self.current_decision != 'CONTINUE':
            self.replanning_count += 1
            self.metrics['replanning_count'] += 1

        # ── Control ───────────────────────────────────────────────────
        self.pipeline_stage = 'CONTROL'
        control = self.controller.compute(self.ego_state, self.selected_trajectory, self.current_decision)
        self.ego_state = self.controller.update(self.ego_state, control, dt)

        # ── Metrics update ────────────────────────────────────────────
        self.pipeline_stage = 'REPLANNING'
        self._update_metrics()

        # ── Check destination ─────────────────────────────────────────
        dist_to_dest = math.sqrt(
            (self.ego_state['x'] - config.EGO_DEST[0]) ** 2 +
            (self.ego_state['y'] - config.EGO_DEST[1]) ** 2
        )
        if dist_to_dest < 60:
            self.add_event('SYSTEM', 'Destination reached — restarting scenario', 'SUCCESS')
            self.reset()

        self.frame += 1

    def _update_metrics(self):
        m = self.metrics
        # Route completion
        total_dist = config.EGO_START[1] - config.EGO_DEST[1]  # 700px
        travelled = config.EGO_START[1] - self.ego_state['y']
        m['route_completion'] = round(min(100.0, max(0.0, travelled / total_dist * 100)), 1)

        # Rolling avg speed
        alpha = 0.02
        m['avg_speed'] = round(m['avg_speed'] * (1 - alpha) + self.ego_state['speed'] * alpha, 2)

        # Rolling avg risk
        m['avg_risk'] = round(m['avg_risk'] * (1 - alpha) + self.overall_risk * alpha, 3)

        # TTC
        m['avg_ttc'] = round(m['avg_ttc'] * (1 - alpha) + self.min_ttc_val * alpha, 2)
        if self.min_ttc_val < m['min_ttc']:
            m['min_ttc'] = round(self.min_ttc_val, 2)

        # Near miss: TTC < 2s but no collision
        if self.min_ttc_val < 2.0 and self.current_decision != 'STOP':
            if self.frame % 20 == 0:
                m['near_misses'] += 1

    # ------------------------------------------------------------------ #
    #  Frame serialisation                                                 #
    # ------------------------------------------------------------------ #

    def get_frame_data(self) -> Dict:
        # Build enriched per-object data
        obj_data = []
        nearest_dist = float('inf')
        nearest_id = None

        for t in self.last_tracks:
            ttc_info = self.last_ttc_data.get(t.id, {'ttc': 30.0, 'severity': 'SAFE'})
            unc = self.last_uncertainties.get(t.id, {'radius': 2.0, 'rx': 2.0, 'ry': 2.0, 'angle': 0.0, 'score': 1.0})
            pred_path = self.last_predictions.get(t.id, [])

            # Per-object risk from risk grid
            cs = config.GRID_CELL_SIZE
            gw, gh = 80, 90
            risk_grid = self.risk_engine.compute(
                self.ego_state, [t], {t.id: pred_path},
                {t.id: unc}, {t.id: ttc_info}
            ) if False else None  # skip per-object recompute for performance

            # Simple per-object risk estimate
            obj_risk = min(1.0, max(0.0,
                (1.0 - min(t.distance, 300) / 300) * 0.5 +
                (1.0 - min(ttc_info['ttc'], 10) / 10) * 0.5
            ))

            # Bounding box sizes by class
            sizes = {'pedestrian': (16, 28), 'motorcycle': (22, 35), 'vehicle': (40, 60),
                     'cattle': (35, 45), 'obstacle': (30, 30)}
            w, h = sizes.get(t.obj_class, (25, 35))

            if t.distance < nearest_dist:
                nearest_dist = t.distance
                nearest_id = t.id

            obj_data.append({
                'id': t.id,
                'class': t.obj_class,
                'x': round(t.x, 1), 'y': round(t.y, 1),
                'vx': round(t.vx, 2), 'vy': round(t.vy, 2),
                'heading': round(t.heading, 3),
                'speed': round(t.speed, 2),
                'confidence': round(t.confidence, 3),
                'tracking_confidence': round(t.tracking_confidence, 3),
                'distance': round(t.distance, 1),
                'ttc': round(ttc_info['ttc'], 2),
                'risk': round(obj_risk, 3),
                'bbox': [t.x - w/2, t.y - h/2, w, h],
                'predicted_path': [[round(p[0], 1), round(p[1], 1)] for p in pred_path],
                'uncertainty_radius': round(unc.get('radius', 2.0), 2),
                'uncertainty_ellipse': {
                    'rx': round(unc.get('rx', 2.0), 2),
                    'ry': round(unc.get('ry', 2.0), 2),
                    'angle': round(unc.get('angle', 0.0), 3),
                },
            })

        # Pipeline data for display
        pipeline_data = {
            'perception':      {'object_count': len(obj_data), 'active': True},
            'tracking':        {'tracked_count': len(obj_data), 'active': True},
            'prediction':      {'predicted_count': len(self.last_predictions), 'active': True},
            'uncertainty':     {
                'avg_uncertainty': round(
                    sum(u.get('score', 1.0) for u in self.last_uncertainties.values()) /
                    max(1, len(self.last_uncertainties)), 3
                ),
                'active': True
            },
            'risk_field':      {'max_risk': round(self.overall_risk, 3), 'active': True},
            'global_planning': {'path_length': len(self.global_path), 'active': True},
            'local_planning':  {'candidates': len(self.candidate_trajectories), 'active': True},
            'decision':        {'decision': self.current_decision, 'active': True},
            'control':         {'speed': round(self.ego_state['speed'], 2), 'active': True},
            'replanning':      {'count': self.replanning_count, 'frequency': 20.0, 'active': True},
        }

        # Compute risk grid (with dynamic objects)
        risk_data = self.risk_engine.compute(
            self.ego_state, self.last_tracks,
            self.last_predictions, self.last_uncertainties, self.last_ttc_data
        )

        return {
            'frame': self.frame,
            'timestamp': round(self.frame * config.SIM_DT, 2),
            'scenario': self.scenario_config.name,
            'ego': {k: round(v, 4) if isinstance(v, float) else v
                    for k, v in self.ego_state.items()},
            'objects': obj_data,
            'drivable_area': self.environment.get_drivable_polygon(),
            'road_boundaries': self.environment.get_boundaries(),
            'risk_grid': {
                'width': 80, 'height': 90, 'cell_size': config.GRID_CELL_SIZE,
                'data': [round(v, 3) for v in risk_data['grid']],
            },
            'selected_trajectory': [[round(p[0], 1), round(p[1], 1)]
                                     for p in self.selected_trajectory],
            'candidate_trajectories': [
                {
                    'path': [[round(p[0], 1), round(p[1], 1)] for p in c['path']],
                    'cost': round(c['cost'], 4),
                    'selected': c.get('selected', False),
                }
                for c in self.candidate_trajectories
            ],
            'decision': self.current_decision,
            'decision_reason': self.decision_reason,
            'decision_color': self.decision_color,
            'pipeline_stage': self.pipeline_stage,
            'pipeline_data': pipeline_data,
            'metrics': {k: round(v, 3) if isinstance(v, float) else v
                        for k, v in self.metrics.items()},
            'event_log': list(reversed(self.event_log[-50:])),
            'system_status': {
                'perception': True, 'tracking': True, 'prediction': True,
                'risk_engine': True, 'planner': True, 'controller': True,
                'replanning': True,
            },
            'overall_risk': round(self.overall_risk, 4),
            'min_ttc': round(self.min_ttc_val, 2),
            'nearest_object_distance': round(nearest_dist if nearest_dist < float('inf') else 999, 1),
            'nearest_object_id': nearest_id,
            'replanning_count': self.replanning_count,
            'route_completion': self.metrics.get('route_completion', 0.0),
        }
