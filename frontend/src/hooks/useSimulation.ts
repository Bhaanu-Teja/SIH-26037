import { useState, useEffect, useRef, useCallback } from 'react';
import type { SimFrame } from '../types/simulation';

export function useSimulation() {
  const [frame, setFrame] = useState<SimFrame | null>(null);
  const [connected, setConnected] = useState(false);
  const [paused, setPaused] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  
  const connect = useCallback(() => {
    const ws = new WebSocket('ws://localhost:8000/ws');
    ws.onopen = () => setConnected(true);
    ws.onclose = () => {
      setConnected(false);
      setTimeout(connect, 2000);  // reconnect
    };
    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data) as SimFrame;
        setFrame(data);
      } catch (err) {
        console.error("Failed to parse websocket message", err);
      }
    };
    wsRef.current = ws;
  }, []);
  
  useEffect(() => { connect(); return () => wsRef.current?.close(); }, [connect]);
  
  const sendCommand = useCallback((cmd: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(cmd));
    }
  }, []);
  
  const start = () => { setPaused(false); sendCommand({type:'START'}); };
  const pause = () => { setPaused(true); sendCommand({type:'PAUSE'}); };
  const reset = () => sendCommand({type:'RESET'});
  const setScenario = (name: string) => sendCommand({type:'SCENARIO', name});
  const setSpeed = (m: number) => sendCommand({type:'SPEED', multiplier: m});
  const spawnObject = (cls: string, x: number, y: number) => sendCommand({type:'SPAWN', obj_class: cls, x, y});
  
  return { frame, connected, paused, start, pause, reset, setScenario, setSpeed, spawnObject };
}
