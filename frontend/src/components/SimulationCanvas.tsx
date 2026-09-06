import React, { useRef, useEffect } from 'react';
import type { SimFrame } from '../types/simulation';

interface SimulationCanvasProps {
  frame: SimFrame | null;
}

export const SimulationCanvas: React.FC<SimulationCanvasProps> = ({ frame }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const render = () => {
      // Setup scaling/sizing
      const width = canvas.width;
      const height = canvas.height;
      
      // Clear background
      ctx.fillStyle = '#0A0E1A';
      ctx.fillRect(0, 0, width, height);
      
      if (!frame) {
        ctx.fillStyle = '#E0E0E0';
        ctx.font = '20px monospace';
        ctx.textAlign = 'center';
        ctx.fillText('Waiting for telemetry...', width / 2, height / 2);
        return;
      }
      
      ctx.save();
      
      // Create a coordinate system where (0,0) is center, and Y goes up.
      // Scaling assuming 800x900 canvas handles ~100m view.
      const scale = 8; // pixels per meter
      ctx.translate(width / 2, height / 2);
      // We want Ego to be slightly lower than center if it's moving forward, but let's just keep ego at (0,0)
      const egoX = frame.ego.x;
      const egoY = frame.ego.y;
      
      ctx.translate(0, height / 4); // offset so we see more ahead
      
      ctx.scale(1, -1); // flip Y so positive is up
      ctx.rotate(-frame.ego.heading); // rotate to ego heading
      ctx.translate(-egoX * scale, -egoY * scale);

      // --- Draw Risk Grid ---
      if (frame.risk_grid && frame.risk_grid.data) {
        const { width: rw, height: rh, cell_size, data } = frame.risk_grid;
        // risk grid is usually centered around some point, assume ego
        // Without exact coordinates from backend, let's draw it relative to ego (or global if it's global)
        // Assume risk grid (0,0) is at some offset, or just centered at ego
        const startX = egoX - (rw * cell_size) / 2;
        const startY = egoY - (rh * cell_size) / 2;
        
        ctx.save();
        for (let i = 0; i < rh; i++) {
          for (let j = 0; j < rw; j++) {
            const risk = data[i * rw + j];
            if (risk >= 0.3) {
              if (risk >= 0.85) ctx.fillStyle = 'rgba(255,0,0,0.5)';
              else if (risk >= 0.7) ctx.fillStyle = 'rgba(255,80,0,0.4)';
              else if (risk >= 0.5) ctx.fillStyle = 'rgba(255,140,0,0.3)';
              else ctx.fillStyle = 'rgba(255,215,0,0.2)';
              
              ctx.fillRect((startX + j * cell_size) * scale, (startY + i * cell_size) * scale, cell_size * scale, cell_size * scale);
            }
          }
        }
        ctx.restore();
      }

      // --- Draw Drivable Area ---
      if (frame.drivable_area && frame.drivable_area.length > 0) {
        ctx.fillStyle = 'rgba(30, 80, 30, 0.3)';
        ctx.beginPath();
        ctx.moveTo(frame.drivable_area[0][0] * scale, frame.drivable_area[0][1] * scale);
        for (let i = 1; i < frame.drivable_area.length; i++) {
          ctx.lineTo(frame.drivable_area[i][0] * scale, frame.drivable_area[i][1] * scale);
        }
        ctx.fill();
      }

      // --- Draw Road Boundaries ---
      if (frame.road_boundaries) {
        ctx.strokeStyle = 'rgba(255,200,50,0.8)';
        ctx.lineWidth = 2;
        ctx.setLineDash([10, 10]);
        
        if (frame.road_boundaries.left && frame.road_boundaries.left.length > 0) {
          ctx.beginPath();
          ctx.moveTo(frame.road_boundaries.left[0][0] * scale, frame.road_boundaries.left[0][1] * scale);
          for (let i = 1; i < frame.road_boundaries.left.length; i++) {
            ctx.lineTo(frame.road_boundaries.left[i][0] * scale, frame.road_boundaries.left[i][1] * scale);
          }
          ctx.stroke();
        }
        if (frame.road_boundaries.right && frame.road_boundaries.right.length > 0) {
          ctx.beginPath();
          ctx.moveTo(frame.road_boundaries.right[0][0] * scale, frame.road_boundaries.right[0][1] * scale);
          for (let i = 1; i < frame.road_boundaries.right.length; i++) {
            ctx.lineTo(frame.road_boundaries.right[i][0] * scale, frame.road_boundaries.right[i][1] * scale);
          }
          ctx.stroke();
        }
        ctx.setLineDash([]);
      }

      // --- Draw Candidate Trajectories ---
      if (frame.candidate_trajectories) {
        frame.candidate_trajectories.forEach(traj => {
          if (!traj.selected) {
            ctx.strokeStyle = 'rgba(255, 140, 0, 0.4)'; // thin semi-transparent orange
            ctx.lineWidth = 1;
            ctx.beginPath();
            if (traj.path.length > 0) {
              ctx.moveTo(traj.path[0][0] * scale, traj.path[0][1] * scale);
              for (let i = 1; i < traj.path.length; i++) {
                ctx.lineTo(traj.path[i][0] * scale, traj.path[i][1] * scale);
              }
              ctx.stroke();
            }
          }
        });
      }

      // --- Draw Selected Trajectory ---
      if (frame.selected_trajectory && frame.selected_trajectory.length > 0) {
        ctx.strokeStyle = '#00D9FF';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(frame.selected_trajectory[0][0] * scale, frame.selected_trajectory[0][1] * scale);
        for (let i = 1; i < frame.selected_trajectory.length; i++) {
          ctx.lineTo(frame.selected_trajectory[i][0] * scale, frame.selected_trajectory[i][1] * scale);
        }
        ctx.stroke();
      }

      // --- Draw Objects ---
      if (frame.objects) {
        frame.objects.forEach(obj => {
          let riskColor = '#00FF88';
          if (obj.risk > 0.85) riskColor = '#FF0000';
          else if (obj.risk > 0.7) riskColor = '#FF4500';
          else if (obj.risk > 0.5) riskColor = '#FF8C00';
          else if (obj.risk > 0.3) riskColor = '#FFD700';
          
          const ox = obj.x * scale;
          const oy = obj.y * scale;

          ctx.save();
          ctx.translate(ox, oy);
          ctx.rotate(obj.heading);
          
          // Draw object body
          ctx.fillStyle = riskColor;
          const w = (obj.bbox[2] - obj.bbox[0]) * scale || 10;
          const h = (obj.bbox[3] - obj.bbox[1]) * scale || 20;
          
          if (obj.class === 'pedestrian') {
             ctx.beginPath();
             ctx.arc(0, 0, 5, 0, 2*Math.PI);
             ctx.fill();
          } else {
             ctx.fillRect(-w/2, -h/2, w, h);
          }
          
          // Speed vector
          ctx.strokeStyle = '#fff';
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(0,0);
          ctx.lineTo(0, (obj.speed || 0) * scale * 0.5);
          ctx.stroke();

          ctx.restore();

          // Predicted path
          if (obj.predicted_path && obj.predicted_path.length > 0) {
             ctx.strokeStyle = riskColor;
             ctx.lineWidth = 2;
             ctx.setLineDash([5,5]);
             ctx.beginPath();
             ctx.moveTo(ox, oy);
             for(const pt of obj.predicted_path) {
                ctx.lineTo(pt[0]*scale, pt[1]*scale);
             }
             ctx.stroke();
             ctx.setLineDash([]);
          }
          
          // ID Label (drawn unrotated)
          ctx.save();
          ctx.translate(ox, oy);
          ctx.scale(1, -1); // flip text upright
          ctx.fillStyle = '#FFF';
          ctx.font = '12px sans-serif';
          ctx.fillText(`ID:${obj.id}`, -10, -15);
          ctx.restore();
        });
      }

      // --- Draw Ego Vehicle ---
      ctx.save();
      ctx.translate(egoX * scale, egoY * scale);
      ctx.rotate(frame.ego.heading);
      ctx.fillStyle = '#0055FF'; // Blue
      ctx.fillRect(-10, -15, 20, 30); // 20x30 roughly
      // heading indicator
      ctx.fillStyle = '#00D9FF';
      ctx.beginPath();
      ctx.moveTo(0, 15);
      ctx.lineTo(-5, 5);
      ctx.lineTo(5, 5);
      ctx.fill();
      ctx.restore();

      ctx.restore(); // Restore to screen coordinates

      // --- Draw Overlays ---
      ctx.fillStyle = '#00D9FF';
      ctx.font = '14px monospace';
      ctx.textAlign = 'left';
      ctx.fillText(`FRAME: ${frame.frame} | REPLAN#: ${frame.replanning_count}`, 10, 20);
      
      // Legend
      ctx.font = '12px monospace';
      const yLegend = height - 80;
      ctx.fillStyle = '#00FF88'; ctx.fillText('■ Risk < 0.3', 10, yLegend);
      ctx.fillStyle = '#FFD700'; ctx.fillText('■ Risk 0.3-0.5', 10, yLegend + 15);
      ctx.fillStyle = '#FF8C00'; ctx.fillText('■ Risk 0.5-0.7', 10, yLegend + 30);
      ctx.fillStyle = '#FF4500'; ctx.fillText('■ Risk 0.7-0.85', 10, yLegend + 45);
      ctx.fillStyle = '#FF0000'; ctx.fillText('■ Risk > 0.85', 10, yLegend + 60);

      // Pipeline stage
      ctx.textAlign = 'right';
      ctx.fillStyle = '#00FF88';
      ctx.fillText(`STAGE: ${frame.pipeline_stage}`, width - 10, 20);
      
      // Global Path / Dest marker logic was requested but we don't have dest coordinates in SimFrame
      // We'll draw a dummy destination marker if needed or skip.
    };

    render();
    
    // We only re-render when frame changes, since it's driven by websocket updates.
    // We could use requestAnimationFrame if we were doing interpolation.
  }, [frame]);

  useEffect(() => {
     const resize = () => {
         if (containerRef.current && canvasRef.current) {
             canvasRef.current.width = containerRef.current.clientWidth;
             canvasRef.current.height = containerRef.current.clientHeight;
             // force a re-render by slightly mutating state or just letting next frame handle it
         }
     };
     window.addEventListener('resize', resize);
     resize();
     return () => window.removeEventListener('resize', resize);
  }, []);

  return (
    <div ref={containerRef} className="canvas-container" style={{ width: '100%', height: '100%', position: 'relative' }}>
      <canvas ref={canvasRef} style={{ display: 'block', width: '100%', height: '100%' }} />
    </div>
  );
};
