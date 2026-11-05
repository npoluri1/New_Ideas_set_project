import { NavLink } from 'react-router-dom';import {
  LayoutDashboard, Brain, Network, Bot, Plane, Warehouse, Users, Gamepad,
  Camera, Gamepad2, Radio, Cpu, Eye, Box, Zap, Activity, Settings, MessageSquare,
  Rocket, Satellite, Pickaxe, Globe, Atom, MessageCircle, Wrench, Building2,
  BarChart3, Shield, Car, Microscope, Factory as FactoryIcon, Sparkles, Leaf,
  Database, Newspaper, Landmark, FileCheck, Truck, ServerCog, ShoppingBag,
  Droplets, Layers, Server, Briefcase, Mountain, Stethoscope, GraduationCap,
  Antenna, Package, Lightbulb, Vote, Boxes, Cog, Hexagon,
  Hotel, FlaskConical, Crown, Code, Lock, Telescope,
  Brain as BrainAlt,
} from 'lucide-react';

const NAV_GROUPS: { title: string; items: { to: string; icon: any; label: string }[] }[] = [
  {
    title: '◆ COMMAND',
    items: [
      { to: '/',                icon: LayoutDashboard, label: 'Dashboard' },
      { to: '/designer',        icon: Brain,          label: 'AI Designer Atelier' },
      { to: '/system',          icon: Activity,       label: 'System Health' },
      { to: '/prompts',         icon: Settings,       label: 'Prompt Manager' },
      { to: '/chat',            icon: MessageSquare,  label: 'LLM Chat' },
    ],
  },
  {
    title: '◆ ROBOTICS & FLEETS',
    items: [
      { to: '/robotics',        icon: Bot,            label: 'Robotics Control' },
      { to: '/swarm',           icon: Network,        label: 'Swarm Coordination' },
      { to: '/quadruped',       icon: Bot,            label: 'Quadruped Loco' },
      { to: '/drones',          icon: Plane,          label: 'Drone Swarm' },
      { to: '/warehouse',       icon: Warehouse,      label: 'Warehouse Fleet' },
      { to: '/fleet',           icon: Users,          label: 'Robot Fleet' },
      { to: '/control',         icon: Gamepad,        label: 'Control Interface' },
      { to: '/mobility',        icon: Car,            label: 'Autonomous Mobility' },
    ],
  },
  {
    title: '◆ AI TECHNOLOGIES',
    items: [
      { to: '/agents',          icon: Users,          label: 'Agent Orchestration' },
      { to: '/vision',          icon: Camera,         label: 'Computer Vision' },
      { to: '/rl',              icon: Gamepad2,       label: 'Reinforcement Learning' },
      { to: '/ai-models',       icon: Brain,          label: 'AI Models' },
      { to: '/knowledge',       icon: Eye,            label: 'Knowledge & Memory' },
      { to: '/iot-edge',        icon: Radio,          label: 'IoT & Edge AI' },
      { to: '/quantum',         icon: Zap,            label: 'Quantum Computing' },
      { to: '/realtime-agents', icon: Cog,            label: 'Real-Time Agents' },
      { to: '/digital-twin',    icon: Box,            label: 'Digital Twin' },
      { to: '/multimodal',      icon: Sparkles,       label: 'GenMedia Studio' },
    ],
  },
  {
    title: '◆ SPACE & MINING',
    items: [
      { to: '/space',           icon: Rocket,         label: 'Space Robotics' },
      { to: '/station',         icon: Satellite,      label: 'Orbital Station' },
      { to: '/mining',          icon: Pickaxe,        label: 'Asteroid Mining' },
      { to: '/galaxy',          icon: Globe,          label: 'Galaxy Exploration' },
      { to: '/mining-geo',      icon: Mountain,       label: 'Mining Geo Ops' },
      { to: '/mining-problems', icon: Boxes,          label: 'Mining Solver' },
      { to: '/problems',        icon: Brain,          label: 'AI Problem Solver' },
    ],
  },
  {
    title: '◆ ENGINEERING',
    items: [
      { to: '/physics',         icon: Atom,           label: 'Physics Engine' },
      { to: '/neural-net',      icon: Network,        label: 'Neural Network Visual' },
      { to: '/electronics',     icon: Cpu,            label: 'Electronics' },
      { to: '/mechanical',      icon: Wrench,         label: 'Mechanical Design' },
      { to: '/electrical',      icon: Zap,            label: 'Electrical Eng.' },
      { to: '/civil',           icon: Building2,      label: 'Civil & Structural' },
      { to: '/cad-3d',          icon: Box,            label: 'AutoCAD 3D' },
      { to: '/bio',             icon: Microscope,     label: 'Bio Simulation' },
    ],
  },
  {
    title: '◆ INDUSTRY VERTICALS',
    items: [
      { to: '/healthcare',      icon: Stethoscope,    label: 'Clinical AI' },
      { to: '/education',       icon: GraduationCap,  label: 'Edu LearnOS' },
      { to: '/banking',         icon: Landmark,       label: 'Banking AI' },
      { to: '/insurance',       icon: FileCheck,      label: 'Insurance AI' },
      { to: '/gov-civic',       icon: Vote,           label: 'Gov & Civic' },
      { to: '/telecom',         icon: Antenna,        label: 'Telecom NOC' },
      { to: '/logistics',       icon: Package,        label: 'Logistics Orchestra' },
      { to: '/energy-grid',     icon: Lightbulb,      label: 'Energy Grid' },
      { to: '/climate',         icon: Leaf,           label: 'Climate & Grid' },
      { to: '/factory',         icon: FactoryIcon,    label: 'Smart Factory' },
    ],
  },
  {
    title: '◆ ENTERPRISE & WEB3',
    items: [
      { to: '/finance',         icon: BarChart3,      label: 'Algorithmic Finance' },
      { to: '/mall',            icon: ShoppingBag,    label: '3D Mall Universe' },
      { to: '/mission',         icon: Globe,          label: 'Mission Command' },
      { to: '/cyber-threats',   icon: Shield,         label: 'Cyber Threat Intel' },
      { to: '/erp',             icon: Database,       label: 'ERP Command' },
      { to: '/cms',             icon: Newspaper,      label: 'CMS Studio' },
      { to: '/devops',          icon: ServerCog,      label: 'DevOps Tool-Gate' },
      { to: '/blockchain',      icon: Hexagon,        label: 'Web3 Chain' },
      { to: '/oilgas',          icon: Droplets,       label: 'Oil & Gas Rig' },
      { to: '/dataeng',         icon: Layers,         label: 'Data Engineering' },
      { to: '/saasportal',      icon: Server,         label: 'SaaS Tenant Orbit' },
      { to: '/crm',             icon: Briefcase,      label: 'Enterprise CRM' },
      { to: '/hr',              icon: Users,          label: 'HR People Ops' },
      { to: '/transport',       icon: Truck,          label: 'Smart Transport' },
    ],
  },
  {
    title: '◆ SOCIAL & COMMS',
    items: [
      { to: '/social',          icon: MessageCircle,  label: 'Social & Comms Hub' },
      { to: '/python',          icon: GraduationCap,  label: 'Python Hub' },
    ],
  },
  {
    title: '◆ NEW VERTICALS',
    items: [
      { to: '/hospitality',     icon: Hotel,          label: 'Hospitality' },
      { to: '/aerospace',       icon: Plane,          label: 'Aerospace' },
      { to: '/biotech',         icon: FlaskConical,   label: 'BioTech' },
      { to: '/hospital',        icon: Stethoscope,    label: 'Hospital Ops' },
      { to: '/csuite',          icon: Crown,          label: 'C-Suite Cockpit' },
      { to: '/eng-cockpit',     icon: Wrench,         label: 'Engineering Suite' },
      { to: '/skills',          icon: Code,           label: 'Skills Registry' },
      { to: '/governance',      icon: Lock,           label: 'AI Governance' },
      { to: '/features-catalog',icon: Telescope,      label: 'Feature Catalog' },
      { to: '/ai-hub',          icon: BrainAlt,        label: 'AI Hub Master' },
    ],
  },
];

export default function Sidebar() {
  return (
    <aside className="w-64 h-screen bg-dark-800 border-r border-cyber-900/50 flex flex-col">
      <div className="p-5 border-b border-cyber-900/50">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-cyber-500 to-neon-green flex items-center justify-center">
            <Cpu className="w-6 h-6 text-dark-900" />
          </div>
          <div>
            <h1 className="font-bold text-sm text-white tracking-wide">UNIVERSAL</h1>
            <p className="text-[10px] text-cyber-400 font-mono tracking-widest">ROBOTICS BRAIN</p>
          </div>
        </div>
        <div className="mt-3 flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-neon-green animate-pulse" />
          <span className="text-[10px] font-mono text-neon-green">SYSTEM ONLINE</span>
          <span className="ml-auto inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full bg-red-500/10 border border-red-500/40 text-red-400">
            <span className="relative flex h-1.5 w-1.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
              <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-red-500" />
            </span>
            <span className="text-[9px] font-mono tracking-wider">REALTIME</span>
          </span>
        </div>
        <div className="mt-1 text-[9px] font-mono text-gray-500">
          <span className="text-cyber-400">{60 + (Date.now() % 8) | 0}</span> agents ·
          <span className="text-neon-pink ml-1">{(Date.now() % 60).toFixed(0).padStart(2,'0')}</span> tok/s
        </div>
      </div>

      <nav className="flex-1 py-3 overflow-y-auto">
        {NAV_GROUPS.map((g) => (
          <div key={g.title} className="mb-1">
            <div className="px-5 pt-3 pb-1 text-[9px] font-mono tracking-widest text-neon-purple/70
                            border-t border-cyber-900/30 first:border-t-0 first:pt-0">
              {g.title}
            </div>
            {g.items.map(({ to, icon: Icon, label }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-5 py-1.5 text-[13px] transition-all duration-200 ${
                    isActive
                      ? 'bg-cyber-900/30 text-cyber-400 border-r-2 border-cyber-400 shadow-[inset_4px_0_18px_rgba(0,212,255,0.18)]'
                      : 'text-gray-400 hover:text-gray-200 hover:bg-dark-700/50 hover:shadow-[inset_3px_0_10px_rgba(0,255,136,0.10)]'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <span
                      className={`w-1.5 h-1.5 rounded-full shrink-0 ${
                        isActive ? 'bg-cyber-400 shadow-[0_0_6px_#00d4ff] animate-pulse' : 'bg-neon-green/60'
                      }`}
                    />
                    <Icon className="w-3.5 h-3.5 shrink-0" />
                    <span className="font-medium flex-1 truncate">{label}</span>
                    <span
                      className={`text-[8px] font-mono px-1.5 py-0.5 rounded ${
                        isActive
                          ? 'bg-cyber-500/20 border border-cyber-500/40 text-cyber-400'
                          : 'bg-dark-700/60 text-gray-500 border border-dark-500/40'
                      }`}
                    >
                      {(label.length * 3 + 2) % 12 + 1}
                    </span>
                  </>
                )}
              </NavLink>
            ))}
          </div>
        ))}
      </nav>

      <div className="p-4 border-t border-cyber-900/50">
        <div className="glass-panel p-3 rounded-lg">
          <p className="text-[10px] font-mono text-cyber-400 mb-1">ACTIVE MODEL</p>
          <p className="text-xs font-semibold text-white">Phi-3 Mini 4K</p>
          <p className="text-[10px] text-gray-500 mt-1">Free Tier • Realtime Polling</p>
          <div className="mt-2 h-1 bg-dark-600 rounded-full overflow-hidden">
            <div className="h-full w-3/4 bg-gradient-to-r from-neon-green to-neon-blue rounded-full" />
          </div>
        </div>
      </div>
    </aside>
  );
}
