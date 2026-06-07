import { Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import Dashboard from './pages/Dashboard';
import DeepLearning from './pages/DeepLearning';
import LLMProviders from './pages/LLMProviders';
import VectorStores from './pages/VectorStores';
import AgentFrameworks from './pages/AgentFrameworks';
import MLOps from './pages/MLOps';
import Monitoring from './pages/Monitoring';
import Inference from './pages/Inference';
import Pipelines from './pages/Pipelines';
import PlatformDashboard from './pages/PlatformDashboard';
import ProjectDetail from './pages/ProjectDetail';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/platform" element={<PlatformDashboard />} />
        <Route path="/platform/project/:name" element={<ProjectDetail />} />
        <Route path="/deep-learning" element={<DeepLearning />} />
        <Route path="/llm" element={<LLMProviders />} />
        <Route path="/vector-stores" element={<VectorStores />} />
        <Route path="/agents" element={<AgentFrameworks />} />
        <Route path="/mlops" element={<MLOps />} />
        <Route path="/monitoring" element={<Monitoring />} />
        <Route path="/inference" element={<Inference />} />
        <Route path="/pipelines" element={<Pipelines />} />
      </Route>
    </Routes>
  );
}
