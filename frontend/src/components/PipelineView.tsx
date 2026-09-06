import React from 'react';
import type { SimFrame } from '../types/simulation';

export const PipelineView: React.FC<{ frame: SimFrame | null }> = ({ frame }) => {
  const stages = [
    { key: 'perception', label: 'PERCEPTION' },
    { key: 'tracking', label: 'TRACKING' },
    { key: 'prediction', label: 'PREDICTION' },
    { key: 'uncertainty', label: 'UNCERTAINTY' },
    { key: 'risk_field', label: 'RISK FIELD' },
    { key: 'global_planning', label: 'GLOBAL PLAN' },
    { key: 'local_planning', label: 'LOCAL PLAN' },
    { key: 'decision', label: 'DECISION' },
    { key: 'control', label: 'CONTROL' }
  ];

  if (!frame || !frame.pipeline_data) return <div className="pipeline-view panel">Loading pipeline...</div>;

  return (
    <div className="panel pipeline-view">
      <h3>PIPELINE</h3>
      <div className="pipeline-flow">
        {stages.map((s, i) => {
           // @ts-ignore
           const data = frame.pipeline_data[s.key] || {};
           const isActive = data.active;
           
           return (
             <React.Fragment key={s.key}>
               <div className={`pipeline-stage ${isActive ? 'active' : ''}`}>
                 <div className="stage-name">{s.label}</div>
                 <div className="stage-metric">
                   {data.object_count !== undefined && `${data.object_count} obj`}
                   {data.decision && data.decision}
                   {data.speed !== undefined && `${data.speed.toFixed(1)} m/s`}
                 </div>
               </div>
               {i < stages.length - 1 && <div className="arrow">→</div>}
             </React.Fragment>
           );
        })}
      </div>
    </div>
  );
};
