import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Settings, FileText, Tag, ChevronDown, ChevronRight } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import { PromptCatalog, PromptEntry } from '../types';

const categoryColors: Record<string, string> = {
  system: 'text-cyber-400',
  agent: 'text-neon-green',
  task: 'text-neon-purple',
  reasoning: 'text-neon-orange',
  tool_use: 'text-neon-blue',
  rag: 'text-neon-pink',
  safety: 'text-yellow-400',
  domain: 'text-neon-green',
  refinement: 'text-cyber-400',
  evaluation: 'text-neon-purple',
  realtime: 'text-neon-orange',
  swarm: 'text-neon-blue',
  locomotion: 'text-neon-green',
  digital_twin: 'text-neon-purple',
};

export default function Prompts() {
  const [catalog, setCatalog] = useState<PromptCatalog | null>(null);
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const [selectedPrompt, setSelectedPrompt] = useState<PromptEntry | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetch('/prompts/prompt-catalog.json')
      .then(r => r.json())
      .then(setCatalog)
      .catch(() => {
        // Fallback: try loading from the project root
        setCatalog({
          system: [
            { id: 'sys_identity', category: 'system', type: 'identity', description: 'Core System Identity', variables: ['project_name'], tags: ['system', 'identity'], version: '1.0', priority: -10, file: 'system-identity.md' },
            { id: 'sys_instruction', category: 'system', type: 'instruction', description: 'Operating Instructions', variables: ['domain'], tags: ['system', 'instruction'], version: '1.0', priority: 0, file: 'system-instruction.md' },
            { id: 'sys_constraint', category: 'system', type: 'constraint', description: 'Safety & Domain Constraints', variables: ['domain'], tags: ['system', 'constraint', 'safety'], version: '1.0', priority: 5, file: 'system-constraint.md' },
            { id: 'sys_format', category: 'system', type: 'format', description: 'Output Format Standards', variables: [], tags: ['system', 'format'], version: '1.0', priority: 3, file: 'system-format.md' },
          ],
          agent: [
            { id: 'agt_motion', category: 'agent', type: 'identity', description: 'Motion Agent Profile', variables: ['agent_name'], tags: ['agent', 'motion'], version: '1.0', priority: -8, file: 'agent-motion.md' },
            { id: 'agt_environment', category: 'agent', type: 'identity', description: 'Environment Agent Profile', variables: ['agent_name'], tags: ['agent', 'environment'], version: '1.0', priority: -8, file: 'agent-environment.md' },
            { id: 'agt_task', category: 'agent', type: 'identity', description: 'Task Agent Profile', variables: ['agent_name'], tags: ['agent', 'task'], version: '1.0', priority: -8, file: 'agent-task.md' },
          ],
          task: [
            { id: 'task_motion', category: 'task', type: 'template', description: 'Motion trajectory generation with collision avoidance', variables: [], tags: ['task', 'motion'], version: '1.0', priority: 0, file: 'task-motion.md' },
            { id: 'task_environment', category: 'task', type: 'template', description: 'Sensor data processing for environment understanding', variables: [], tags: ['task', 'environment'], version: '1.0', priority: 0, file: 'task-environment.md' },
            { id: 'task_task', category: 'task', type: 'template', description: 'Task decomposition into robot primitives', variables: [], tags: ['task', 'planning'], version: '1.0', priority: 0, file: 'task-task.md' },
          ],
          reasoning: [{ id: 'rsn_chain', category: 'reasoning', type: 'chain', description: 'Chain-of-Thought Reasoning', variables: [], tags: ['reasoning', 'chain'], version: '1.0', priority: -5, file: 'reasoning-chain.md' }],
          tool_use: [{ id: 'tool_use', category: 'tool_use', type: 'instruction', description: 'MCP Tool Usage', variables: [], tags: ['tool_use', 'mcp'], version: '1.0', priority: -3, file: 'tool-use.md' }],
          rag: [{ id: 'rag_query', category: 'rag', type: 'instruction', description: 'RAG Knowledge Retrieval', variables: [], tags: ['rag', 'knowledge'], version: '1.0', priority: -3, file: 'rag-query.md' }],
          safety: [{ id: 'safe_guardrail', category: 'safety', type: 'guardrail', description: 'Mandatory Safety Guardrails', variables: [], tags: ['safety', 'guardrail'], version: '1.0', priority: 10, file: 'safety-guardrail.md' }],
          domain: [{ id: 'dom_expertise', category: 'domain', type: 'expertise', description: 'Robotics Domain Expertise', variables: [], tags: ['domain', 'expertise'], version: '1.0', priority: -6, file: 'domain-expertise.md' }],
          refinement: [{ id: 'ref_quality', category: 'refinement', type: 'instruction', description: 'Quality Refinement', variables: [], tags: ['refinement', 'quality'], version: '1.0', priority: 2, file: 'refinement.md' }],
          evaluation: [{ id: 'eval_scoring', category: 'evaluation', type: 'template', description: 'Response Self-Evaluation', variables: [], tags: ['evaluation', 'scoring'], version: '1.0', priority: 0, file: 'evaluation.md' }],
          realtime: [
            { id: 'rt_swarm_diag', category: 'realtime', type: 'template', description: 'Swarm Diagnosis', variables: ['n', 'c', 'formation'], tags: ['realtime', 'swarm', 'diagnosis'], version: '1.0', priority: 0, file: 'realtime-swarm-diag.md' },
            { id: 'rt_gait_analysis', category: 'realtime', type: 'template', description: 'Gait Analysis', variables: ['id', 'torque_data', 'contact_pattern'], tags: ['realtime', 'locomotion', 'gait'], version: '1.0', priority: 0, file: 'realtime-gait-analysis.md' },
            { id: 'rt_twin_drift', category: 'realtime', type: 'template', description: 'Digital Twin Drift Check', variables: ['sim_pose', 'real_pose', 'id', 'threshold'], tags: ['realtime', 'digital-twin', 'drift'], version: '1.0', priority: 0, file: 'realtime-twin-drift.md' },
            { id: 'rt_task_alloc', category: 'realtime', type: 'template', description: 'Task Allocation', variables: ['n', 'battery_list', 'tasks'], tags: ['realtime', 'swarm', 'allocation'], version: '1.0', priority: 0, file: 'realtime-task-alloc.md' },
            { id: 'rt_anomaly', category: 'realtime', type: 'template', description: 'Anomaly Explanation', variables: ['sensor_type', 'id', 't'], tags: ['realtime', 'anomaly', 'diagnosis'], version: '1.0', priority: 0, file: 'realtime-anomaly.md' },
            { id: 'rt_nl_command', category: 'realtime', type: 'template', description: 'Natural Language Command', variables: ['operator_text'], tags: ['realtime', 'nlp', 'command'], version: '1.0', priority: 0, file: 'realtime-nl-command.md' },
          ],
          swarm: [
            { id: 'swarm_formation', category: 'swarm', type: 'template', description: 'Formation Transition Logic', variables: ['current', 'target', 'obstacles'], tags: ['swarm', 'formation', 'transition'], version: '1.0', priority: 0, file: 'swarm-formation.md' },
            { id: 'swarm_consensus', category: 'swarm', type: 'template', description: 'Consensus Voting Protocol', variables: ['proposals', 'votes'], tags: ['swarm', 'consensus', 'voting'], version: '1.0', priority: 0, file: 'swarm-consensus.md' },
            { id: 'swarm_failure', category: 'swarm', type: 'template', description: 'Failure Recovery Protocol', variables: ['failed_robot', 'remaining'], tags: ['swarm', 'failure', 'recovery'], version: '1.0', priority: 0, file: 'swarm-failure.md' },
          ],
          locomotion: [
            { id: 'loco_gait_trans', category: 'locomotion', type: 'template', description: 'Gait Transition Control', variables: ['from_gait', 'to_gait', 'terrain'], tags: ['locomotion', 'gait', 'transition'], version: '1.0', priority: 0, file: 'loco-gait-trans.md' },
            { id: 'loco_recovery', category: 'locomotion', type: 'template', description: 'Stumble Recovery Behavior', variables: ['severity', 'joint_data'], tags: ['locomotion', 'recovery', 'stumble'], version: '1.0', priority: 0, file: 'loco-recovery.md' },
            { id: 'loco_tail_balance', category: 'locomotion', type: 'template', description: 'Tail-Assisted Balance Control', variables: ['body_pitch', 'tail_angle'], tags: ['locomotion', 'tail', 'balance'], version: '1.0', priority: 0, file: 'loco-tail-balance.md' },
          ],
          digital_twin: [
            { id: 'dt_drift_detect', category: 'digital_twin', type: 'template', description: 'Sim-to-Real Drift Detection', variables: ['sim_state', 'real_state'], tags: ['digital-twin', 'drift', 'detection'], version: '1.0', priority: 0, file: 'dt-drift-detect.md' },
            { id: 'dt_whatif', category: 'digital_twin', type: 'template', description: 'What-If Fast-Forward Simulation', variables: ['scenario', 'duration'], tags: ['digital-twin', 'simulation', 'whatif'], version: '1.0', priority: 0, file: 'dt-whatif.md' },
            { id: 'dt_replay', category: 'digital_twin', type: 'template', description: 'Incident Replay in Sim', variables: ['incident_id', 'time_range'], tags: ['digital-twin', 'replay', 'incident'], version: '1.0', priority: 0, file: 'dt-replay.md' },
          ],
        } as PromptCatalog);
      });
  }, []);

  const toggleCategory = (cat: string) => {
    setExpanded(prev => ({ ...prev, [cat]: !prev[cat] }));
  };

  const categories = catalog ? Object.entries(catalog) : [];
  const totalPrompts = categories.reduce((acc, [, prompts]) => acc + prompts.length, 0);

  const filteredCategories = searchQuery
    ? categories.map(([cat, prompts]) => [
        cat,
        prompts.filter((p: PromptEntry) =>
          p.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
          p.tags.some((t: string) => t.toLowerCase().includes(searchQuery.toLowerCase()))
        )
      ] as [string, PromptEntry[]])
    : categories;

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Prompt Manager</h1>
        <p className="text-sm text-gray-500 mt-1">{totalPrompts} prompts across {categories.length} categories</p>
      </motion.div>

      <div className="flex gap-3">
        <input value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} placeholder="Search prompts by name or tag..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-4 py-2.5 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-1 glass-panel p-5 max-h-[600px] overflow-y-auto">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <FileText className="w-4 h-4 text-neon-blue" /> Categories
          </h3>
          <div className="space-y-1">
            {filteredCategories.map(([cat, prompts]) => (
              <div key={cat}>
                <button onClick={() => toggleCategory(cat)} className="w-full flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-dark-700 text-left transition-colors">
                  {expanded[cat] ? <ChevronDown className="w-3 h-3 text-gray-500" /> : <ChevronRight className="w-3 h-3 text-gray-500" />}
                  <span className={`text-sm font-medium ${categoryColors[cat] || 'text-gray-400'}`}>{cat}</span>
                  <span className="ml-auto text-[10px] text-gray-500 font-mono">{prompts.length}</span>
                </button>
                {expanded[cat] && (
                  <div className="ml-5 space-y-1">
                    {prompts.map((p: PromptEntry) => (
                      <button key={p.id} onClick={() => setSelectedPrompt(p)} className={`w-full text-left px-3 py-1.5 rounded text-xs transition-colors ${selectedPrompt?.id === p.id ? 'bg-cyber-600/20 text-cyber-400' : 'text-gray-400 hover:text-white hover:bg-dark-700'}`}>
                        {p.description}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 glass-panel p-5">
          {selectedPrompt ? (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              <div className="flex items-start justify-between mb-4">
                <div>
                  <h3 className="text-lg font-semibold text-white">{selectedPrompt.description}</h3>
                  <p className="text-xs text-gray-500 font-mono mt-1">ID: {selectedPrompt.id}</p>
                </div>
                <div className="flex gap-2">
                  <StatusBadge status={selectedPrompt.category} size="md" />
                  <StatusBadge status={selectedPrompt.type} size="md" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4 mb-4">
                <div className="p-3 bg-dark-700 rounded-lg">
                  <p className="text-[10px] text-gray-500 font-mono mb-1">VERSION</p>
                  <p className="text-sm text-white">{selectedPrompt.version}</p>
                </div>
                <div className="p-3 bg-dark-700 rounded-lg">
                  <p className="text-[10px] text-gray-500 font-mono mb-1">PRIORITY</p>
                  <p className="text-sm text-white">{selectedPrompt.priority}</p>
                </div>
                <div className="p-3 bg-dark-700 rounded-lg">
                  <p className="text-[10px] text-gray-500 font-mono mb-1">FILE</p>
                  <p className="text-sm text-cyber-400 font-mono">{selectedPrompt.file}</p>
                </div>
                <div className="p-3 bg-dark-700 rounded-lg">
                  <p className="text-[10px] text-gray-500 font-mono mb-1">VARIABLES</p>
                  <p className="text-sm text-white">{selectedPrompt.variables.length > 0 ? selectedPrompt.variables.join(', ') : 'None'}</p>
                </div>
              </div>

              <div className="mb-4">
                <p className="text-[10px] text-gray-500 font-mono mb-2">TAGS</p>
                <div className="flex flex-wrap gap-1.5">
                  {selectedPrompt.tags.map((tag) => (
                    <span key={tag} className="inline-flex items-center gap-1 px-2 py-0.5 bg-dark-700 rounded-full text-[10px] text-gray-400 border border-dark-500">
                      <Tag className="w-2.5 h-2.5" />{tag}
                    </span>
                  ))}
                </div>
              </div>
            </motion.div>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-500">
              <div className="text-center">
                <Settings className="w-8 h-8 mx-auto mb-2 opacity-50" />
                <p className="text-sm">Select a prompt to view details</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
