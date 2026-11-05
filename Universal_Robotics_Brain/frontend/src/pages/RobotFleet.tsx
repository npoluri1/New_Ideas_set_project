import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Bot, Plane, Wrench, Truck, Activity, Battery, Wifi, WifiOff,
  AlertTriangle, CheckCircle, Clock, MapPin, Settings, Play, Pause,
  RefreshCw, Grid, List, Search, Filter, ChevronDown, ChevronRight,
  ArrowRight, Zap, Eye, EyeOff, Power, RotateCcw
} from 'lucide-react';
import StatusBadge from '../components/StatusBadge';

type RobotType = 'quadruped' | 'humanoid' | 'drone' | 'arm' | 'rover';

interface Robot {
  id: string;
  name: string;
  type: RobotType;
  status: 'active' | 'idle' | 'maintenance' | 'error' | 'charging';
  battery: number;
  location: { x: number; y: number; z: number };
  task: string;
  signal: number;
  temperature: number;
  uptime: number;
  tasksCompleted: number;
  lastUpdate: string;
  ip: string;
  firmware: string;
}

const ROBOT_ICONS: Record<RobotType, any> = {
  quadruped: Bot,
  humanoid: Bot,
  drone: Plane,
  arm: Wrench,
  rover: Truck,
};

const STATUS_COLORS: Record<string, string> = {
  active: 'text-neon-green',
  idle: 'text-gray-400',
  maintenance: 'text-yellow-400',
  error: 'text-red-400',
  charging: 'text-neon-blue',
};

export default function RobotFleet() {
  const [robots, setRobots] = useState<Robot[]>([]);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [selectedRobot, setSelectedRobot] = useState<Robot | null>(null);
  const [filterType, setFilterType] = useState<RobotType | 'all'>('all');
  const [filterStatus, setFilterStatus] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<'name' | 'battery' | 'status'>('name');
  const [isRunning, setIsRunning] = useState(true);

  useEffect(() => {
    const robotTypes: RobotType[] = ['quadruped', 'humanoid', 'drone', 'arm', 'rover'];
    const tasks = ['Patrol', 'Inspect', 'Deliver', 'Survey', 'Build', 'Monitor', 'Clean', 'Transport'];
    const statuses: Robot['status'][] = ['active', 'idle', 'maintenance', 'error', 'charging'];

    const initialRobots: Robot[] = Array.from({ length: 20 }, (_, i) => ({
      id: `robot-${i}`,
      name: `${robotTypes[i % robotTypes.length].charAt(0).toUpperCase()}${i}`,
      type: robotTypes[i % robotTypes.length],
      status: statuses[Math.floor(Math.random() * statuses.length)],
      battery: 20 + Math.random() * 80,
      location: {
        x: (Math.random() - 0.5) * 100,
        y: 0,
        z: (Math.random() - 0.5) * 100,
      },
      task: tasks[Math.floor(Math.random() * tasks.length)],
      signal: 50 + Math.random() * 50,
      temperature: 25 + Math.random() * 30,
      uptime: Math.floor(Math.random() * 72),
      tasksCompleted: Math.floor(Math.random() * 100),
      lastUpdate: new Date(Date.now() - Math.random() * 60000).toISOString(),
      ip: `192.168.1.${100 + i}`,
      firmware: `v${2 + Math.floor(Math.random() * 3)}.${Math.floor(Math.random() * 10)}`,
    }));

    setRobots(initialRobots);
  }, []);

  useEffect(() => {
    if (!isRunning) return;

    const interval = setInterval(() => {
      setRobots(prev => prev.map(robot => ({
        ...robot,
        battery: Math.max(0, Math.min(100, robot.battery + (robot.status === 'charging' ? 0.5 : -0.1))),
        temperature: 25 + Math.random() * 30,
        signal: Math.max(0, Math.min(100, robot.signal + (Math.random() - 0.5) * 5)),
        lastUpdate: new Date().toISOString(),
      })));
    }, 2000);

    return () => clearInterval(interval);
  }, [isRunning]);

  const filteredRobots = robots
    .filter(robot => filterType === 'all' || robot.type === filterType)
    .filter(robot => filterStatus === 'all' || robot.status === filterStatus)
    .filter(robot =>
      robot.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      robot.id.toLowerCase().includes(searchQuery.toLowerCase())
    )
    .sort((a, b) => {
      if (sortBy === 'battery') return b.battery - a.battery;
      if (sortBy === 'status') return a.status.localeCompare(b.status);
      return a.name.localeCompare(b.name);
    });

  const stats = {
    total: robots.length,
    active: robots.filter(r => r.status === 'active').length,
    idle: robots.filter(r => r.status === 'idle').length,
    maintenance: robots.filter(r => r.status === 'maintenance').length,
    error: robots.filter(r => r.status === 'error').length,
    charging: robots.filter(r => r.status === 'charging').length,
    avgBattery: robots.reduce((s, r) => s + r.battery, 0) / robots.length,
    avgSignal: robots.reduce((s, r) => s + r.signal, 0) / robots.length,
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Robot Fleet Overview</h1>
        <p className="text-sm text-gray-500 mt-1">Real-time monitoring and management of all robots</p>
      </motion.div>

      {/* Stats Bar */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }}>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3">
          {[
            { label: 'Total', value: stats.total, color: 'text-neon-blue' },
            { label: 'Active', value: stats.active, color: 'text-neon-green' },
            { label: 'Idle', value: stats.idle, color: 'text-gray-400' },
            { label: 'Maintenance', value: stats.maintenance, color: 'text-yellow-400' },
            { label: 'Error', value: stats.error, color: 'text-red-400' },
            { label: 'Charging', value: stats.charging, color: 'text-neon-blue' },
            { label: 'Avg Battery', value: `${stats.avgBattery.toFixed(1)}%`, color: 'text-neon-green' },
            { label: 'Avg Signal', value: `${stats.avgSignal.toFixed(1)}%`, color: 'text-neon-purple' },
          ].map((stat) => (
            <div key={stat.label} className="glass-panel p-3 rounded-lg">
              <p className="text-[10px] text-gray-500 font-mono">{stat.label}</p>
              <p className={`text-lg font-bold font-mono ${stat.color}`}>{stat.value}</p>
            </div>
          ))}
        </div>
      </motion.div>

      {/* Controls */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setIsRunning(!isRunning)}
            className={`p-2 rounded-lg ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}
          >
            {isRunning ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
          </button>
          <button onClick={() => setViewMode(viewMode === 'grid' ? 'list' : 'grid')} className="p-2 rounded-lg bg-dark-700 text-gray-400 hover:text-white">
            {viewMode === 'grid' ? <List className="w-4 h-4" /> : <Grid className="w-4 h-4" />}
          </button>
        </div>

        <div className="flex-1 min-w-[200px]">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search robots..."
              className="w-full bg-dark-700 border border-dark-500 rounded-lg pl-10 pr-4 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none"
            />
          </div>
        </div>

        <select
          value={filterType}
          onChange={(e) => setFilterType(e.target.value as RobotType | 'all')}
          className="bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white"
        >
          <option value="all">All Types</option>
          <option value="quadruped">Quadruped</option>
          <option value="humanoid">Humanoid</option>
          <option value="drone">Drone</option>
          <option value="arm">Arm</option>
          <option value="rover">Rover</option>
        </select>

        <select
          value={filterStatus}
          onChange={(e) => setFilterStatus(e.target.value)}
          className="bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white"
        >
          <option value="all">All Status</option>
          <option value="active">Active</option>
          <option value="idle">Idle</option>
          <option value="maintenance">Maintenance</option>
          <option value="error">Error</option>
          <option value="charging">Charging</option>
        </select>

        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as 'name' | 'battery' | 'status')}
          className="bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white"
        >
          <option value="name">Sort by Name</option>
          <option value="battery">Sort by Battery</option>
          <option value="status">Sort by Status</option>
        </select>
      </div>

      {/* Robot Grid/List */}
      <div className={viewMode === 'grid' ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4' : 'space-y-2'}>
        {filteredRobots.map((robot) => {
          const RobotIcon = ROBOT_ICONS[robot.type];
          return (
            <motion.div
              key={robot.id}
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className={`glass-panel p-4 rounded-lg cursor-pointer transition-all hover:border-cyber-500 ${
                selectedRobot?.id === robot.id ? 'border-cyber-500 bg-dark-700' : ''
              }`}
              onClick={() => setSelectedRobot(robot)}
            >
              {viewMode === 'grid' ? (
                <>
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <div className={`w-10 h-10 rounded-lg bg-dark-600 flex items-center justify-center ${STATUS_COLORS[robot.status]}`}>
                        <RobotIcon className="w-5 h-5" />
                      </div>
                      <div>
                        <p className="text-sm font-semibold text-white">{robot.name}</p>
                        <p className="text-[10px] text-gray-500 font-mono">{robot.id}</p>
                      </div>
                    </div>
                    <StatusBadge status={robot.status} size="sm" />
                  </div>

                  <div className="space-y-2">
                    <div className="flex justify-between text-xs">
                      <span className="text-gray-500">Battery</span>
                      <span className={robot.battery < 20 ? 'text-red-400' : 'text-neon-green'}>{robot.battery.toFixed(1)}%</span>
                    </div>
                    <div className="h-1 bg-dark-600 rounded-full">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${robot.battery}%`,
                          backgroundColor: robot.battery < 20 ? '#ff0000' : robot.battery < 50 ? '#ff8800' : '#00ff88',
                        }}
                      />
                    </div>

                    <div className="flex justify-between text-xs">
                      <span className="text-gray-500">Signal</span>
                      <span className={robot.signal < 30 ? 'text-red-400' : 'text-neon-blue'}>{robot.signal.toFixed(1)}%</span>
                    </div>
                    <div className="h-1 bg-dark-600 rounded-full">
                      <div
                        className="h-full rounded-full bg-neon-blue"
                        style={{ width: `${robot.signal}%` }}
                      />
                    </div>

                    <div className="flex justify-between text-xs">
                      <span className="text-gray-500">Task</span>
                      <span className="text-white">{robot.task}</span>
                    </div>
                    <div className="flex justify-between text-xs">
                      <span className="text-gray-500">Temp</span>
                      <span className={robot.temperature > 50 ? 'text-red-400' : 'text-white'}>{robot.temperature.toFixed(1)}°C</span>
                    </div>
                  </div>
                </>
              ) : (
                <div className="flex items-center gap-4">
                  <div className={`w-8 h-8 rounded bg-dark-600 flex items-center justify-center ${STATUS_COLORS[robot.status]}`}>
                    <RobotIcon className="w-4 h-4" />
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-semibold text-white">{robot.name}</p>
                    <p className="text-[10px] text-gray-500">{robot.type} • {robot.id}</p>
                  </div>
                  <StatusBadge status={robot.status} size="sm" />
                  <div className="text-right">
                    <p className="text-xs text-white">{robot.battery.toFixed(1)}%</p>
                    <p className="text-[10px] text-gray-500">{robot.task}</p>
                  </div>
                </div>
              )}
            </motion.div>
          );
        })}
      </div>

      {/* Selected Robot Detail Panel */}
      <AnimatePresence>
        {selectedRobot && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            className="glass-panel p-6 rounded-lg"
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-white">{selectedRobot.name} Details</h3>
              <button onClick={() => setSelectedRobot(null)} className="text-gray-500 hover:text-white">
                ✕
              </button>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="space-y-2">
                <p className="text-[10px] text-gray-500 font-mono">BASIC INFO</p>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between"><span className="text-gray-500">ID</span><span className="text-white">{selectedRobot.id}</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Type</span><span className="text-white">{selectedRobot.type}</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Status</span><span className={STATUS_COLORS[selectedRobot.status]}>{selectedRobot.status}</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Firmware</span><span className="text-white">{selectedRobot.firmware}</span></div>
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-[10px] text-gray-500 font-mono">TELEMETRY</p>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between"><span className="text-gray-500">Battery</span><span className="text-white">{selectedRobot.battery.toFixed(1)}%</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Signal</span><span className="text-white">{selectedRobot.signal.toFixed(1)}%</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Temp</span><span className="text-white">{selectedRobot.temperature.toFixed(1)}°C</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Uptime</span><span className="text-white">{selectedRobot.uptime}h</span></div>
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-[10px] text-gray-500 font-mono">LOCATION</p>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between"><span className="text-gray-500">X</span><span className="text-white">{selectedRobot.location.x.toFixed(2)}</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Y</span><span className="text-white">{selectedRobot.location.y.toFixed(2)}</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Z</span><span className="text-white">{selectedRobot.location.z.toFixed(2)}</span></div>
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-[10px] text-gray-500 font-mono">NETWORK</p>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between"><span className="text-gray-500">IP</span><span className="text-white">{selectedRobot.ip}</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Tasks Done</span><span className="text-white">{selectedRobot.tasksCompleted}</span></div>
                  <div className="flex justify-between"><span className="text-gray-500">Current Task</span><span className="text-white">{selectedRobot.task}</span></div>
                </div>
              </div>
            </div>

            <div className="mt-4 flex gap-2">
              <button className="px-4 py-2 bg-cyber-600 hover:bg-cyber-500 rounded-lg text-sm text-white flex items-center gap-2">
                <Play className="w-4 h-4" /> Start Task
              </button>
              <button className="px-4 py-2 bg-dark-700 hover:bg-dark-600 rounded-lg text-sm text-white flex items-center gap-2">
                <Power className="w-4 h-4" /> Shutdown
              </button>
              <button className="px-4 py-2 bg-dark-700 hover:bg-dark-600 rounded-lg text-sm text-white flex items-center gap-2">
                <RotateCcw className="w-4 h-4" /> Restart
              </button>
              <button className="px-4 py-2 bg-dark-700 hover:bg-dark-600 rounded-lg text-sm text-white flex items-center gap-2">
                <Settings className="w-4 h-4" /> Configure
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
