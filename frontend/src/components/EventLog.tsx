import React, { useEffect, useRef } from 'react';
import type { SimFrame } from '../types/simulation';

export const EventLog: React.FC<{ frame: SimFrame | null }> = ({ frame }) => {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = 0; // assuming newest is at top
    }
  }, [frame?.event_log]);

  if (!frame) return <div className="panel event-log">Event Log...</div>;

  return (
    <div className="panel event-log">
      <div className="header-flex">
        <h3>Event Log</h3>
      </div>
      <div className="log-container" ref={scrollRef}>
        {(frame.event_log || []).slice().reverse().map((log, i) => {
           let color = '#ccc';
           if (log.severity === 'WARNING') color = '#FFD700';
           if (log.severity === 'CRITICAL') color = '#FF0000';
           if (log.severity === 'SUCCESS') color = '#00FF88';

           return (
             <div key={i} className="log-entry" style={{ color }}>
               <span className="log-time">[{log.time}]</span>
               <span className="log-type">[{log.type}]</span>
               <span className="log-msg">{log.message}</span>
             </div>
           );
        })}
      </div>
    </div>
  );
};
