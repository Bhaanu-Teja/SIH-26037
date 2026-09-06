export interface EgoState {
  x: number; y: number; heading: number;
  speed: number; target_speed: number;
  steering: number; acceleration: number; brake: boolean;
}

export interface TrackedObject {
  id: number; class: string;
  x: number; y: number; vx: number; vy: number;
  heading: number; speed: number;
  confidence: number; tracking_confidence: number;
  distance: number; ttc: number; risk: number;
  bbox: [number, number, number, number];
  predicted_path: [number, number][];
  uncertainty_radius: number;
  uncertainty_ellipse: { rx: number; ry: number; angle: number };
}

export interface RiskGrid {
  width: number; height: number; cell_size: number;
  data: number[];
}

export interface Metrics {
  collision_count: number;
  near_misses: number;
  avg_ttc: number;
  min_ttc: number;
  avg_risk: number;
  avg_speed: number;
  emergency_stops: number;
  successful_avoidances: number;
  replanning_count: number;
  route_completion: number;
}

export interface EventLogEntry {
  time: string;
  type: string;
  message: string;
  severity: 'INFO' | 'WARNING' | 'CRITICAL' | 'SUCCESS';
}

export interface PipelineStageData {
  object_count?: number;
  tracked_count?: number;
  predicted_count?: number;
  avg_uncertainty?: number;
  max_risk?: number;
  path_length?: number;
  candidates?: number;
  decision?: string;
  speed?: number;
  count?: number;
  frequency?: number;
  active: boolean;
}

export interface PipelineData {
  perception: PipelineStageData;
  tracking: PipelineStageData;
  prediction: PipelineStageData;
  uncertainty: PipelineStageData;
  risk_field: PipelineStageData;
  global_planning: PipelineStageData;
  local_planning: PipelineStageData;
  decision: PipelineStageData;
  control: PipelineStageData;
  replanning: PipelineStageData;
}

export interface SimFrame {
  frame: number;
  timestamp: number;
  scenario: string;
  ego: EgoState;
  objects: TrackedObject[];
  drivable_area: [number, number][];
  road_boundaries: { left: [number, number][]; right: [number, number][] };
  risk_grid: RiskGrid;
  selected_trajectory: [number, number][];
  candidate_trajectories: { path: [number, number][]; cost: number; selected: boolean }[];
  decision: string;
  decision_reason: string;
  decision_color: string;
  pipeline_stage: string;
  pipeline_data: PipelineData;
  metrics: Metrics;
  event_log: EventLogEntry[];
  system_status: Record<string, boolean>;
  overall_risk: number;
  min_ttc: number;
  nearest_object_distance: number;
  nearest_object_id: number | null;
  replanning_count: number;
  route_completion: number;
}
