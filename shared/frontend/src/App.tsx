import { Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import EnterpriseDashboard from './pages/EnterpriseDashboard';
import Dashboard from './pages/Dashboard';
import DeepLearning from './pages/DeepLearning';
import LLMProviders from './pages/LLMProviders';
import VectorStores from './pages/VectorStores';
import AgentFrameworks from './pages/AgentFrameworks';
import MLOps from './pages/MLOps';
import Monitoring from './pages/Monitoring';
import Inference from './pages/Inference';
import Pipelines from './pages/Pipelines';
import PipelineList from './pages/Pipelines';
import PlatformDashboard from './pages/PlatformDashboard';
import ProjectDetail from './pages/ProjectDetail';
import Analytics from './pages/Analytics';
import AuditLog from './pages/AuditLog';
import Alerts from './pages/Alerts';
import Deployments from './pages/Deployments';
import Tenants from './pages/Tenants';
import SystemLogs from './pages/SystemLogs';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<EnterpriseDashboard />} />
        <Route path="/legacy-dashboard" element={<Dashboard />} />
        <Route path="/platform" element={<PlatformDashboard />} />
        <Route path="/platform/project/:name" element={<ProjectDetail />} />
        <Route path="/deep-learning" element={<DeepLearning />} />
        <Route path="/llm" element={<LLMProviders />} />
        <Route path="/vector-stores" element={<VectorStores />} />
        <Route path="/agents" element={<AgentFrameworks />} />
        <Route path="/mlops" element={<MLOps />} />
        <Route path="/monitoring" element={<Monitoring />} />
        <Route path="/inference" element={<Inference />} />
        <Route path="/pipelines" element={<PipelineList />} />
        <Route path="/analytics" element={<Analytics />} />
        <Route path="/audit" element={<AuditLog />} />
        <Route path="/alerts" element={<Alerts />} />
        <Route path="/deployments" element={<Deployments />} />
        <Route path="/tenants" element={<Tenants />} />
        <Route path="/logs" element={<SystemLogs />} />
      </Route>
    </Routes>
  );
}
