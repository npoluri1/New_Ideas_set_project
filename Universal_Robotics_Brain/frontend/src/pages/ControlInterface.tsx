import { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Gamepad2, ArrowUp, ArrowDown, ArrowLeft, ArrowRight, Power, RotateCcw,
  Play, Pause, Trash2, Plus, ChevronUp, ChevronDown, AlertTriangle,
  CheckCircle, Clock, Send, Volume2, VolumeX, Mic, MicOff, Target, Zap
} from 'lucide-react';
import StatusBadge from '../components/StatusBadge';

interface JoystickState {
  x: number;
  y: number;
  active: boolean;
}

interface Task {
  id: string;
  type: 'waypoint' | 'patrol' | 'inspect' | 'return' | 'custom';
  label: string;
  position?: { x: number; y: number; z: number };
  status: 'pending' | 'active' | 'completed' | 'failed';
  priority: 'low' | 'medium' | 'high';
  createdAt: string;
}

interface CommandLog {
  id: string;
  command: string;
  timestamp: string;
  status: 'success' | 'error' | 'pending';
  response?: string;
}

export default function ControlInterface() {
  const [selectedRobot, setSelectedRobot] = useState('robot-0');
  const [joystick, setJoystick] = useState<JoystickState>({ x: 0, y: 0, active: false });
  const [tasks, setTasks] = useState<Task[]>([
    { id: 'task-1', type: 'waypoint', label: 'Patrol Zone A', position: { x: 10, y: 0, z: 10 }, status: 'completed', priority: 'high', createdAt: new Date(Date.now() - 300000).toISOString() },
    { id: 'task-2', type: 'patrol', label: 'Perimeter Check', status: 'active', priority: 'medium', createdAt: new Date(Date.now() - 120000).toISOString() },
    { id: 'task-3', type: 'inspect', label: 'Dock Inspection', position: { x: -5, y: 0, z: 5 }, status: 'pending', priority: 'low', createdAt: new Date(Date.now() - 60000).toISOString() },
  ]);
  const [commandLog, setCommandLog] = useState<CommandLog[]>([]);
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [audioEnabled, setAudioEnabled] = useState(true);
  const [customCommand, setCustomCommand] = useState('');
  const [emergencyStop, setEmergencyStop] = useState(false);
  const joystickRef = useRef<HTMLDivElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const robots = [
    { id: 'robot-0', name: 'Quadruped Alpha', type: 'quadruped', status: 'active' },
    { id: 'robot-1', name: 'Drone Bravo', type: 'drone', status: 'active' },
    { id: 'robot-2', name: 'Arm Charlie', type: 'arm', status: 'idle' },
    { id: 'robot-3', name: 'Rover Delta', type: 'rover', status: 'charging' },
  ];

  const handleJoystickMove = useCallback((clientX: number, clientY: number) => {
    if (!joystickRef.current) return;
    const rect = joystickRef.current.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;
    const x = Math.max(-1, Math.min(1, (clientX - centerX) / (rect.width / 2)));
    const y = Math.max(-1, Math.min(1, (clientY - centerY) / (rect.height / 2)));
    setJoystick({ x, y, active: true });
  }, []);

  const handleJoystickStart = useCallback((e: React.MouseEvent | React.TouchEvent) => {
    setIsDragging(true);
    setJoystick(prev => ({ ...prev, active: true }));
    const clientX = 'touches' in e ? e.touches[0].clientX : e.clientX;
    const clientY = 'touches' in e ? e.touches[0].clientY : e.clientY;
    handleJoystickMove(clientX, clientY);
  }, [handleJoystickMove]);

  const handleJoystickMoveEvent = useCallback((e: MouseEvent | TouchEvent) => {
    if (!isDragging) return;
    const clientX = 'touches' in e ? e.touches[0].clientX : e.clientX;
    const clientY = 'touches' in e ? e.touches[0].clientY : e.clientY;
    handleJoystickMove(clientX, clientY);
  }, [isDragging, handleJoystickMove]);

  const handleJoystickEnd = useCallback(() => {
    setIsDragging(false);
    setJoystick({ x: 0, y: 0, active: false });
  }, []);

  useEffect(() => {
    if (isDragging) {
      window.addEventListener('mousemove', handleJoystickMoveEvent);
      window.addEventListener('mouseup', handleJoystickEnd);
      window.addEventListener('touchmove', handleJoystickMoveEvent);
      window.addEventListener('touchend', handleJoystickEnd);
    }
    return () => {
      window.removeEventListener('mousemove', handleJoystickMoveEvent);
      window.removeEventListener('mouseup', handleJoystickEnd);
      window.removeEventListener('touchmove', handleJoystickMoveEvent);
      window.removeEventListener('touchend', handleJoystickEnd);
    };
  }, [isDragging, handleJoystickMoveEvent, handleJoystickEnd]);

  const sendCommand = (command: string) => {
    const newLog: CommandLog = {
      id: `cmd-${Date.now()}`,
      command,
      timestamp: new Date().toISOString(),
      status: 'pending',
    };
    setCommandLog(prev => [newLog, ...prev.slice(0, 19)]);

    // Simulate response
    setTimeout(() => {
      setCommandLog(prev =>
        prev.map(log =>
          log.id === newLog.id
            ? { ...log, status: Math.random() > 0.1 ? 'success' : 'error', response: 'Command executed' }
            : log
        )
      );
    }, 500);
  };

  const addTask = (type: Task['type'], label: string) => {
    const newTask: Task = {
      id: `task-${Date.now()}`,
      type,
      label,
      position: { x: (Math.random() - 0.5) * 20, y: 0, z: (Math.random() - 0.5) * 20 },
      status: 'pending',
      priority: 'medium',
      createdAt: new Date().toISOString(),
    };
    setTasks(prev => [...prev, newTask]);
    sendCommand(`ADD_TASK: ${label}`);
  };

  const removeTask = (taskId: string) => {
    setTasks(prev => prev.filter(t => t.id !== taskId));
    sendCommand(`REMOVE_TASK: ${taskId}`);
  };

  const moveTaskUp = (taskId: string) => {
    setTasks(prev => {
      const idx = prev.findIndex(t => t.id === taskId);
      if (idx <= 0) return prev;
      const newTasks = [...prev];
      [newTasks[idx - 1], newTasks[idx]] = [newTasks[idx], newTasks[idx - 1]];
      return newTasks;
    });
  };

  const moveTaskDown = (taskId: string) => {
    setTasks(prev => {
      const idx = prev.findIndex(t => t.id === taskId);
      if (idx >= prev.length - 1) return prev;
      const newTasks = [...prev];
      [newTasks[idx], newTasks[idx + 1]] = [newTasks[idx + 1], newTasks[idx]];
      return newTasks;
    });
  };

  useEffect(() => {
    if (joystick.active && !emergencyStop) {
      const speed = Math.hypot(joystick.x, joystick.y) * 0.5;
      const direction = Math.atan2(joystick.y, joystick.x);
      sendCommand(`MOVE: speed=${speed.toFixed(2)}, direction=${(direction * 180 / Math.PI).toFixed(1)}°`);
    }
  }, [joystick, emergencyStop]);

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Control Interface</h1>
        <p className="text-sm text-gray-500 mt-1">Teleoperation, task management, and command console</p>
      </motion.div>

      {/* Emergency Stop */}
      {emergencyStop && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-red-500/20 border border-red-500/50 rounded-lg p-4 flex items-center gap-4"
        >
          <AlertTriangle className="w-6 h-6 text-red-400" />
          <div className="flex-1">
            <p className="text-lg font-bold text-red-400">EMERGENCY STOP ACTIVE</p>
            <p className="text-sm text-gray-400">All robot movements are halted. Click the button to resume.</p>
          </div>
          <button
            onClick={() => { setEmergencyStop(false); sendCommand('EMERGENCY_STOP: OFF'); }}
            className="px-4 py-2 bg-red-500 hover:bg-red-600 rounded-lg text-white font-semibold"
          >
            Resume
          </button>
        </motion.div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Joystick & Controls */}
        <div className="space-y-4">
          {/* Robot Selector */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3">Select Robot</h3>
            <select
              value={selectedRobot}
              onChange={(e) => setSelectedRobot(e.target.value)}
              className="w-full bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white"
            >
              {robots.map(robot => (
                <option key={robot.id} value={robot.id}>{robot.name} ({robot.status})</option>
              ))}
            </select>
          </div>

          {/* Joystick */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Gamepad2 className="w-4 h-4 text-neon-blue" /> Teleoperation
            </h3>
            <div
              ref={joystickRef}
              onMouseDown={handleJoystickStart}
              onTouchStart={handleJoystickStart}
              className="relative w-48 h-48 mx-auto bg-dark-900 rounded-full border-2 border-dark-500 cursor-crosshair"
            >
              {/* Crosshair */}
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-full h-px bg-dark-600" />
              </div>
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="h-full w-px bg-dark-600" />
              </div>

              {/* Joystick knob */}
              <div
                className="absolute w-12 h-12 bg-cyber-600 rounded-full border-2 border-cyber-400 shadow-lg shadow-cyber-500/50 transform -translate-x-1/2 -translate-y-1/2 transition-transform"
                style={{
                  left: `calc(50% + ${joystick.x * 50}%)`,
                  top: `calc(50% + ${joystick.y * 50}%)`,
                }}
              />

              {/* Direction labels */}
              <div className="absolute top-2 left-1/2 -translate-x-1/2 text-[10px] text-gray-500">FWD</div>
              <div className="absolute bottom-2 left-1/2 -translate-x-1/2 text-[10px] text-gray-500">BWD</div>
              <div className="absolute left-2 top-1/2 -translate-y-1/2 text-[10px] text-gray-500">L</div>
              <div className="absolute right-2 top-1/2 -translate-y-1/2 text-[10px] text-gray-500">R</div>
            </div>

            {/* Joystick Values */}
            <div className="mt-3 grid grid-cols-2 gap-2 text-center">
              <div className="p-2 bg-dark-700 rounded">
                <p className="text-[10px] text-gray-500">X-Axis</p>
                <p className="text-sm font-mono text-white">{joystick.x.toFixed(2)}</p>
              </div>
              <div className="p-2 bg-dark-700 rounded">
                <p className="text-[10px] text-gray-500">Y-Axis</p>
                <p className="text-sm font-mono text-white">{joystick.y.toFixed(2)}</p>
              </div>
            </div>
          </div>

          {/* Quick Controls */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3">Quick Controls</h3>
            <div className="grid grid-cols-3 gap-2">
              <button onClick={() => sendCommand('FORWARD')} className="p-3 bg-dark-700 hover:bg-dark-600 rounded-lg text-white">
                <ArrowUp className="w-5 h-5 mx-auto" />
              </button>
              <button onClick={() => sendCommand('STOP')} className="p-3 bg-red-500/20 hover:bg-red-500/30 rounded-lg text-red-400">
                <Power className="w-5 h-5 mx-auto" />
              </button>
              <button onClick={() => sendCommand('BACKWARD')} className="p-3 bg-dark-700 hover:bg-dark-600 rounded-lg text-white">
                <ArrowDown className="w-5 h-5 mx-auto" />
              </button>
              <button onClick={() => sendCommand('LEFT')} className="p-3 bg-dark-700 hover:bg-dark-600 rounded-lg text-white">
                <ArrowLeft className="w-5 h-5 mx-auto" />
              </button>
              <button
                onClick={() => { setEmergencyStop(true); sendCommand('EMERGENCY_STOP: ON'); }}
                className="p-3 bg-red-500 hover:bg-red-600 rounded-lg text-white font-bold"
              >
                E-STOP
              </button>
              <button onClick={() => sendCommand('RIGHT')} className="p-3 bg-dark-700 hover:bg-dark-600 rounded-lg text-white">
                <ArrowRight className="w-5 h-5 mx-auto" />
              </button>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2">
              <button onClick={() => sendCommand('RETURN_HOME')} className="p-2 bg-dark-700 hover:bg-dark-600 rounded-lg text-xs text-white flex items-center justify-center gap-2">
                <RotateCcw className="w-4 h-4" /> Return Home
              </button>
              <button onClick={() => sendCommand('TAKEOFF')} className="p-2 bg-dark-700 hover:bg-dark-600 rounded-lg text-xs text-white flex items-center justify-center gap-2">
                <ChevronUp className="w-4 h-4" /> Takeoff
              </button>
            </div>
          </div>

          {/* Voice & Audio */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3">Voice & Audio</h3>
            <div className="flex gap-2">
              <button
                onClick={() => setVoiceEnabled(!voiceEnabled)}
                className={`flex-1 p-2 rounded-lg flex items-center justify-center gap-2 text-xs ${
                  voiceEnabled ? 'bg-neon-green/20 text-neon-green' : 'bg-dark-700 text-gray-400'
                }`}
              >
                {voiceEnabled ? <Mic className="w-4 h-4" /> : <MicOff className="w-4 h-4" />}
                Voice {voiceEnabled ? 'On' : 'Off'}
              </button>
              <button
                onClick={() => setAudioEnabled(!audioEnabled)}
                className={`flex-1 p-2 rounded-lg flex items-center justify-center gap-2 text-xs ${
                  audioEnabled ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'
                }`}
              >
                {audioEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
                Audio {audioEnabled ? 'On' : 'Off'}
              </button>
            </div>
          </div>
        </div>

        {/* Center Column - Task Queue */}
        <div className="space-y-4">
          <div className="glass-panel p-4 rounded-lg">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Target className="w-4 h-4 text-neon-purple" /> Task Queue
              </h3>
              <div className="flex gap-2">
                <button onClick={() => addTask('waypoint', 'New Waypoint')} className="p-1.5 bg-dark-700 hover:bg-dark-600 rounded text-xs text-white">
                  <Plus className="w-3 h-3" />
                </button>
              </div>
            </div>

            <div className="space-y-2 max-h-96 overflow-y-auto">
              {tasks.map((task, i) => (
                <div
                  key={task.id}
                  className={`p-3 rounded-lg border ${
                    task.status === 'active' ? 'bg-neon-green/10 border-neon-green/30' :
                      task.status === 'completed' ? 'bg-dark-700 border-dark-500' :
                        task.status === 'failed' ? 'bg-red-500/10 border-red-500/30' :
                          'bg-dark-700 border-dark-500'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] font-mono text-gray-500">#{i + 1}</span>
                      <div>
                        <p className="text-xs font-semibold text-white">{task.label}</p>
                        <p className="text-[10px] text-gray-500">{task.type} • {task.priority}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-1">
                      <button onClick={() => moveTaskUp(task.id)} className="p-1 text-gray-500 hover:text-white">
                        <ChevronUp className="w-3 h-3" />
                      </button>
                      <button onClick={() => moveTaskDown(task.id)} className="p-1 text-gray-500 hover:text-white">
                        <ChevronDown className="w-3 h-3" />
                      </button>
                      <button onClick={() => removeTask(task.id)} className="p-1 text-gray-500 hover:text-red-400">
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                  {task.position && (
                    <div className="mt-2 text-[10px] font-mono text-gray-500">
                      Pos: ({task.position.x.toFixed(1)}, {task.position.y.toFixed(1)}, {task.position.z.toFixed(1)})
                    </div>
                  )}
                </div>
              ))}
            </div>

            <div className="mt-3 flex gap-2">
              <button
                onClick={() => sendCommand('START_QUEUE')}
                className="flex-1 p-2 bg-neon-green/20 hover:bg-neon-green/30 rounded-lg text-xs text-neon-green flex items-center justify-center gap-2"
              >
                <Play className="w-4 h-4" /> Start Queue
              </button>
              <button
                onClick={() => sendCommand('PAUSE_QUEUE')}
                className="flex-1 p-2 bg-dark-700 hover:bg-dark-600 rounded-lg text-xs text-white flex items-center justify-center gap-2"
              >
                <Pause className="w-4 h-4" /> Pause
              </button>
              <button
                onClick={() => { setTasks([]); sendCommand('CLEAR_QUEUE'); }}
                className="p-2 bg-dark-700 hover:bg-dark-600 rounded-lg text-xs text-white"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Custom Command */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3">Custom Command</h3>
            <div className="flex gap-2">
              <input
                value={customCommand}
                onChange={(e) => setCustomCommand(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && customCommand.trim()) {
                    sendCommand(customCommand);
                    setCustomCommand('');
                  }
                }}
                placeholder="Enter command..."
                className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none"
              />
              <button
                onClick={() => {
                  if (customCommand.trim()) {
                    sendCommand(customCommand);
                    setCustomCommand('');
                  }
                }}
                className="px-4 py-2 bg-cyber-600 hover:bg-cyber-500 rounded-lg text-sm text-white"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>

        {/* Right Column - Command Log */}
        <div className="glass-panel p-4 rounded-lg">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <Zap className="w-4 h-4 text-neon-orange" /> Command Log
          </h3>
          <div className="space-y-2 max-h-[600px] overflow-y-auto">
            {commandLog.length === 0 ? (
              <p className="text-xs text-gray-500 text-center py-4">No commands sent yet</p>
            ) : (
              commandLog.map((log) => (
                <div
                  key={log.id}
                  className={`p-2 rounded text-xs font-mono ${
                    log.status === 'success' ? 'bg-neon-green/10 text-neon-green' :
                      log.status === 'error' ? 'bg-red-500/10 text-red-400' :
                        'bg-dark-700 text-gray-400'
                  }`}
                >
                  <div className="flex justify-between">
                    <span className="truncate">{log.command}</span>
                    <span className="text-[10px]">
                      {log.status === 'success' ? '✓' : log.status === 'error' ? '✗' : '...'}
                    </span>
                  </div>
                  <div className="text-[10px] text-gray-500 mt-1">
                    {new Date(log.timestamp).toLocaleTimeString()}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
