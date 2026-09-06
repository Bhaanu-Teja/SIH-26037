import React from 'react';
import type { SimFrame } from '../types/simulation';

export const ExplainabilityPanel: React.FC<{ frame: SimFrame | null }> = ({ frame }) => {
  if (!frame) return <div className="panel">Explainability...</div>;

  return (
    <div className="panel explain-panel">
      <h3>🧠 WHY DID THE VEHICLE DO THIS?</h3>
      <div className="decision-lg" style={{ color: frame.decision_color || '#FFF' }}>
        {frame.decision}
      </div>
      <p className="reason-text">{frame.decision_reason || 'Cruising safely.'}</p>
      
      <div className="factors">
        <div><strong>Overall Risk:</strong> {(frame.overall_risk * 100).toFixed(0)}%</div>
        <div><strong>Min TTC:</strong> {frame.min_ttc.toFixed(1)}s</div>
        <div><strong>Replanning count:</strong> {frame.replanning_count}</div>
      </div>
    </div>
  );
};
