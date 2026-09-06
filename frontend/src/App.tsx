import { useSimulation } from './hooks/useSimulation';
import { SimulationCanvas } from './components/SimulationCanvas';
import { ControlPanel } from './components/ControlPanel';
import { IntelligencePanel } from './components/IntelligencePanel';
import { PipelineView } from './components/PipelineView';
import { ExplainabilityPanel } from './components/ExplainabilityPanel';
import { EventLog } from './components/EventLog';
import './index.css';

function App() {
  const sim = useSimulation();

  return (
    <div className="app-container">
      <header className="header">
        <div className="title-area">
          <h1>TRJNX — Adaptive Autonomous Navigation</h1>
          <div className="subtitle">Collision Avoidance & Path Planning for Unstructured Indian Roads</div>
        </div>
        <div className="header-status">
          <span className="badge">SIH 2026 | PS: SIH26037</span>
          <span className={`conn-status ${sim.connected ? 'connected' : 'disconnected'}`}>
            {sim.connected ? '● CONNECTED' : '○ DISCONNECTED'}
          </span>
        </div>
      </header>

      <div className="main-content">
        <aside className="left-panel">
          <ControlPanel 
             frame={sim.frame}
             start={sim.start}
             pause={sim.pause}
             reset={sim.reset}
             setScenario={sim.setScenario}
             setSpeed={sim.setSpeed}
             spawnObject={sim.spawnObject}
             paused={sim.paused}
          />
        </aside>

        <main className="center-panel">
          <SimulationCanvas frame={sim.frame} />
        </main>

        <aside className="right-panel">
          <IntelligencePanel frame={sim.frame} />
        </aside>
      </div>

      <footer className="bottom-panel">
        <PipelineView frame={sim.frame} />
        <ExplainabilityPanel frame={sim.frame} />
        <EventLog frame={sim.frame} />
      </footer>
    </div>
  );
}

export default App;
