import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import RoboticsControl from './pages/RoboticsControl';
import SwarmControl from './pages/SwarmControl';
import AIModels from './pages/AIModels';
import KnowledgeGraph from './pages/KnowledgeGraph';
import DigitalTwin from './pages/DigitalTwin';
import QuantumComputing from './pages/QuantumComputing';
import SystemHealth from './pages/SystemHealth';
import Prompts from './pages/Prompts';
import Chat from './pages/Chat';
import AgentOrchestration from './pages/AgentOrchestration';
import IoTEdgeAI from './pages/IoTEdgeAI';
import ComputerVision from './pages/ComputerVision';
import ReinforcementLearning from './pages/ReinforcementLearning';
import WarehouseFleet from './pages/WarehouseFleet';
import QuadrupedLocomotion from './pages/QuadrupedLocomotion';
import DroneSwarm from './pages/DroneSwarm';
import RobotFleet from './pages/RobotFleet';
import ControlInterface from './pages/ControlInterface';
import NeuralNetworkViz from './pages/NeuralNetworkViz';
import SpaceRobotics from './pages/SpaceRobotics';
import GalaxyExploration from './pages/GalaxyExploration';
import PhysicsEngine from './pages/PhysicsEngine';
import OrbitalStation from './pages/OrbitalStation';
import AsteroidMining from './pages/AsteroidMining';
import SocialHub from './pages/SocialHub';
import PythonHub from './pages/PythonHub';
import ElectronicsEngineering from './pages/ElectronicsEngineering';
import MechanicalDesign from './pages/MechanicalDesign';
import ElectricalEngineering from './pages/ElectricalEngineering';
import CivilStructural from './pages/CivilStructural';
import AutoCAD3D from './pages/AutoCAD3D';
import RealTimeAgents from './pages/RealTimeAgents';
import CyberThreatIntel from './pages/CyberThreatIntel';
import AutonomousMobility from './pages/AutonomousMobility';
import BioSimulation from './pages/BioSimulation';
import OmniFactory from './pages/OmniFactory';
import MultimodalStudio from './pages/MultimodalStudio';
import ClimateGrid from './pages/ClimateGrid';
import MissionCommand from './pages/MissionCommand';
import FinanceAlgo from './pages/FinanceAlgo';
import ERPDashboard from './pages/ERPDashboard';
import CMSStudio from './pages/CMSStudio';
import BankingAI from './pages/BankingAI';
import InsuranceAI from './pages/InsuranceAI';
import SmartTransport from './pages/SmartTransport';
import DevOpsToolgate from './pages/DevOpsToolgate';
import Mall3D from './pages/Mall3D';
import BlockchainNode from './pages/BlockchainNode';
import OilGasRig from './pages/OilGasRig';
import DataEngineering from './pages/DataEngineering';
import SaaSTenantOrbit from './pages/SaaSTenantOrbit';
import EnterpriseCRM from './pages/EnterpriseCRM';
import HRPeopleOps from './pages/HRPeopleOps';
import MiningGeoOps from './pages/MiningGeoOps';
import ProblemSolver from './pages/ProblemSolver';
import MiningProblemSolver from './pages/MiningProblemSolver';
// ─── AI Solution Architect & Designer Master Playbook v5 ───
import AIDesignerAtelier from './pages/AIDesignerAtelier';
import HealthcareClinicalAI from './pages/HealthcareClinicalAI';
import EduLearnOS from './pages/EduLearnOS';
import TelecomNOC from './pages/TelecomNOC';
import LogisticsOrchestra from './pages/LogisticsOrchestra';
import EnergyGridTwin from './pages/EnergyGridTwin';
import GovernmentCivic from './pages/GovernmentCivic';
// ─── Verticals: Hospitality, Aerospace, Biotech, Hospital, C-Suite, Engineering Suite, Skills, Governance ───
import Hospitality from './pages/Hospitality';
import Aerospace from './pages/Aerospace';
import Biotech from './pages/Biotech';
import Hospital from './pages/Hospital';
import CSuite from './pages/CSuite';
import Engineering from './pages/Engineering';
import SkillsRegistry from './pages/SkillsRegistry';
import Governance from './pages/Governance';
import MasterCatalog from './pages/MasterCatalog';
import AIHub from './pages/AIHub';

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/robotics" element={<RoboticsControl />} />
          <Route path="/swarm" element={<SwarmControl />} />
          <Route path="/ai-models" element={<AIModels />} />
          <Route path="/knowledge" element={<KnowledgeGraph />} />
          <Route path="/digital-twin" element={<DigitalTwin />} />
          <Route path="/quantum" element={<QuantumComputing />} />
          <Route path="/system" element={<SystemHealth />} />
          <Route path="/prompts" element={<Prompts />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/agents" element={<AgentOrchestration />} />
          <Route path="/iot-edge" element={<IoTEdgeAI />} />
          <Route path="/vision" element={<ComputerVision />} />
          <Route path="/rl" element={<ReinforcementLearning />} />
          <Route path="/warehouse" element={<WarehouseFleet />} />
          <Route path="/quadruped" element={<QuadrupedLocomotion />} />
          <Route path="/drones" element={<DroneSwarm />} />
          <Route path="/fleet" element={<RobotFleet />} />
          <Route path="/control" element={<ControlInterface />} />
          <Route path="/neural-net" element={<NeuralNetworkViz />} />
          <Route path="/space" element={<SpaceRobotics />} />
          <Route path="/galaxy" element={<GalaxyExploration />} />
          <Route path="/physics" element={<PhysicsEngine />} />
          <Route path="/station" element={<OrbitalStation />} />
          <Route path="/mining" element={<AsteroidMining />} />
          <Route path="/social" element={<SocialHub />} />
          <Route path="/python" element={<PythonHub />} />
          <Route path="/electronics" element={<ElectronicsEngineering />} />
          <Route path="/mechanical" element={<MechanicalDesign />} />
          <Route path="/electrical" element={<ElectricalEngineering />} />
          <Route path="/civil" element={<CivilStructural />} />
          <Route path="/cad-3d" element={<AutoCAD3D />} />
          <Route path="/realtime-agents" element={<RealTimeAgents />} />
          <Route path="/cyber-threats" element={<CyberThreatIntel />} />
          <Route path="/mobility" element={<AutonomousMobility />} />
          <Route path="/bio" element={<BioSimulation />} />
          <Route path="/factory" element={<OmniFactory />} />
          <Route path="/multimodal" element={<MultimodalStudio />} />
          <Route path="/climate" element={<ClimateGrid />} />
          <Route path="/mission" element={<MissionCommand />} />
          <Route path="/finance" element={<FinanceAlgo />} />
          <Route path="/erp" element={<ERPDashboard />} />
          <Route path="/cms" element={<CMSStudio />} />
          <Route path="/banking" element={<BankingAI />} />
          <Route path="/insurance" element={<InsuranceAI />} />
          <Route path="/transport" element={<SmartTransport />} />
          <Route path="/devops" element={<DevOpsToolgate />} />
          <Route path="/mall" element={<Mall3D />} />
          <Route path="/blockchain" element={<BlockchainNode />} />
          <Route path="/oilgas" element={<OilGasRig />} />
          <Route path="/dataeng" element={<DataEngineering />} />
          <Route path="/saasportal" element={<SaaSTenantOrbit />} />
          <Route path="/crm" element={<EnterpriseCRM />} />
          <Route path="/hr" element={<HRPeopleOps />} />
          <Route path="/mining-geo" element={<MiningGeoOps />} />
          <Route path="/problems" element={<ProblemSolver />} />
          <Route path="/mining-problems" element={<MiningProblemSolver />} />
          {/* ─── AI Solution Architect & Designer Master Playbook v5 ─── */}
          <Route path="/designer" element={<AIDesignerAtelier />} />
          <Route path="/healthcare" element={<HealthcareClinicalAI />} />
          <Route path="/education" element={<EduLearnOS />} />
          <Route path="/telecom" element={<TelecomNOC />} />
          <Route path="/logistics" element={<LogisticsOrchestra />} />
          <Route path="/energy-grid" element={<EnergyGridTwin />} />
          <Route path="/gov-civic" element={<GovernmentCivic />} />
          {/* ─── Verticals: Hospitality · Aerospace · Biotech · Hospital · C-Suite · Engineering Suite · Skills · Governance ─── */}
          <Route path="/hospitality" element={<Hospitality />} />
          <Route path="/aerospace" element={<Aerospace />} />
          <Route path="/biotech" element={<Biotech />} />
          <Route path="/hospital" element={<Hospital />} />
          <Route path="/csuite" element={<CSuite />} />
          <Route path="/eng-cockpit" element={<Engineering />} />
          <Route path="/skills" element={<SkillsRegistry />} />
          <Route path="/governance" element={<Governance />} />
          <Route path="/features-catalog" element={<MasterCatalog />} />
          <Route path="/ai-hub" element={<AIHub />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
