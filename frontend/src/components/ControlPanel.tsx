import React from 'react';
import type { SimFrame } from '../types/simulation';

interface ControlPanelProps {
  frame: SimFrame | null;
  start: () => void;
  pause: () => void;
  reset: () => void;
  setScenario: (name: string) => void;
  setSpeed: (m: number) => void;
  spawnObject: (cls: string, x: number, y: number) => void;
  paused: boolean;
}

export const ControlPanel: React.FC<ControlPanelProps> = ({
  frame, start, pause, reset, setScenario, setSpeed, spawnObject, paused
}) => {
  const scenarios = [
    { id: 'normal_traffic', name: 'Normal Unstructured Traffic' },
    { id: 'pedestrian_crossing', name: 'Sudden Pedestrian Crossing' },
    { id: 'cattle_road', name: 'Cattle Entering Road' },
    { id: 'vehicle_merging', name: 'Vehicle Suddenly Merging' },
    { id: 'sudden_obstacle', name: 'Unexpected Obstacle' },
    { id: 'dense_traffic', name: 'Dense Mixed Traffic' },
    { id: 'multiple_hazards', name: 'Multiple Simultaneous Hazards' },
    { id: 'changing_conditions', name: 'Changing Traffic Conditions' },
    { id: 'random', name: '🎲 Random Scenario' }
  ];

  const handleSpawn = (cls: string) => {
    // Spawns randomly somewhat ahead of the ego
    const spawnX = frame ? frame.ego.x + (Math.random() * 20 - 10) : 0;
    const spawnY = frame ? frame.ego.y + 20 + Math.random() * 30 : 50;
    spawnObject(cls, spawnX, spawnY);
  };

  return (
    <div className="panel control-panel">
      <h2>Controls</h2>
      
      <div className="section">
        <h3>Simulation</h3>
        <div className="button-group">
          {paused ? (
             <button className="btn-primary" onClick={start}>▶ Start</button>
          ) : (
             <button className="btn-warning" onClick={pause}>⏸ Pause</button>
          )}
          <button className="btn-danger" onClick={reset}>⏹ Reset</button>
        </div>
      </div>

      <div className="section">
        <h3>Speed</h3>
        <div className="button-group">
          <button onClick={() => setSpeed(0.5)}>0.5x</button>
          <button onClick={() => setSpeed(1)}>1x</button>
          <button onClick={() => setSpeed(2)}>2x</button>
          <button onClick={() => setSpeed(5)}>5x</button>
        </div>
      </div>

      <div className="section">
        <h3>Scenario</h3>
        <select onChange={(e) => setScenario(e.target.value)} defaultValue="normal_traffic">
          {scenarios.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
      </div>

      <div className="section">
        <h3>Manual Spawn</h3>
        <div className="button-grid">
          <button onClick={() => handleSpawn('pedestrian')}>🚶 Pedestrian</button>
          <button onClick={() => handleSpawn('vehicle')}>🚗 Vehicle</button>
          <button onClick={() => handleSpawn('cattle')}>🐄 Cattle</button>
          <button onClick={() => handleSpawn('obstacle')}>📦 Obstacle</button>
        </div>
      </div>

      <div className="section metrics-mini">
        <h3>Metrics</h3>
        <div className="stat"><span>Collisions:</span> <span>{frame?.metrics.collision_count || 0}</span></div>
        <div className="stat"><span>Avoidances:</span> <span>{frame?.metrics.successful_avoidances || 0}</span></div>
        <div className="stat"><span>Route:</span> <span>{(frame?.route_completion || 0).toFixed(1)}%</span></div>
      </div>
    </div>
  );
};
