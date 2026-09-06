import React from 'react';
import type { SimFrame } from '../types/simulation';

export const IntelligencePanel: React.FC<{ frame: SimFrame | null }> = ({ frame }) => {
  if (!frame) return <div className="panel">Waiting...</div>;

  const decisionBadgeStyle = {
    backgroundColor: frame.decision_color || '#333',
    color: '#fff',
    padding: '10px',
    textAlign: 'center' as const,
    fontWeight: 'bold',
    borderRadius: '4px',
    marginBottom: '10px'
  };

  const systems = [
    { key: 'perception', label: 'Perception' },
    { key: 'tracking', label: 'Tracking' },
    { key: 'prediction', label: 'Prediction' },
    { key: 'uncertainty', label: 'Uncertainty' },
    { key: 'risk_engine', label: 'Risk Engine' },
    { key: 'planner', label: 'Planner' },
    { key: 'controller', label: 'Controller' },
    { key: 'replanning', label: 'Replanning' },
  ];

  return (
    <div className="panel int-panel">
      <h2>Intelligence Status</h2>
      
      <div className="decision-badge" style={decisionBadgeStyle}>
        {frame.decision || 'UNKNOWN'}
      </div>

      <div className="section sys-status">
        <h3>System Status</h3>
        <div className="status-grid">
          {systems.map(s => {
             const ok = frame.system_status ? frame.system_status[s.key] : true;
             return (
               <div key={s.key} className="status-item">
                 <span className={`dot ${ok ? 'ok' : 'fail'}`}></span>
                 {s.label}
               </div>
             );
          })}
        </div>
      </div>

      <div className="section telemetry">
        <h3>Telemetry</h3>
        <div className="stat"><span>Ego Speed:</span> <span>{frame.ego.speed.toFixed(1)} m/s</span></div>
        <div className="stat"><span>Target Speed:</span> <span>{frame.ego.target_speed.toFixed(1)} m/s</span></div>
        <div className="stat"><span>Overall Risk:</span> 
          <div className="progress-bar"><div style={{width: `${frame.overall_risk*100}%`, background: frame.overall_risk > 0.7 ? '#FF0000' : '#00FF88'}} /></div>
        </div>
        <div className="stat"><span>Min TTC:</span> <span>{frame.min_ttc.toFixed(1)}s</span></div>
        <div className="stat"><span>Nearest:</span> <span>{frame.nearest_object_id !== null ? `#${frame.nearest_object_id} at ${frame.nearest_object_distance.toFixed(1)}m` : 'None'}</span></div>
      </div>

      <div className="section object-table-container">
        <h3>Tracked Objects</h3>
        <table className="object-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Type</th>
              <th>Dist</th>
              <th>TTC</th>
              <th>Risk</th>
            </tr>
          </thead>
          <tbody>
            {(frame.objects || []).slice(0, 8).map(o => (
               <tr key={o.id} style={{ color: o.risk > 0.7 ? '#FF4500' : (o.risk > 0.4 ? '#FFD700' : '#E0E0E0') }}>
                 <td>{o.id}</td>
                 <td>{o.class}</td>
                 <td>{o.distance.toFixed(1)}</td>
                 <td>{o.ttc.toFixed(1)}</td>
                 <td>{o.risk.toFixed(2)}</td>
               </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
