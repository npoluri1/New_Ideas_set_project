# Universal Robotics Brain

## Description
Universal Robotics platform for advanced reasoning, computation, and decision intelligence

## Architecture

The Universal Robotics Brain follows a layered microservices architecture:

1. **API Gateway Layer** - Routes requests through /api/v1/universal-robotics-brain/* endpoints with authentication, rate limiting, and request validation
2. **Orchestration Layer** - Manages workflow execution, state coordination, and inter-service communication
3. **Processing Layer** - Core intelligence engine for data analysis, pattern recognition, and decision-making
4. **Storage Layer** - Persistent storage for configuration, historical data, and generated artifacts
5. **Monitoring Layer** - Real-time telemetry collection, health checks, and performance metrics

Components communicate via asynchronous message passing with event-driven triggers for automated workflows.


## Unified Tech Stack

| Technology | Implementation | Purpose |
|-----------|---------------|---------|
| AI Agents | LangChain AgentExecutor | Autonomous task execution |
| Agentic AI | ReAct + Plan-Execute | Self-directed reasoning loops |
| MCP | MCP Tool Server | Standardized tool execution |
| LangGraph | StateGraph | Multi-step workflow orchestration |
| LangChain | Chains, Runnables | Composable LLM pipelines |
| Vector DB | Qdrant / Chroma | Semantic search |
| Long-Term Memory | Episodic + Semantic | Persistent knowledge |
| Knowledge Graphs | Neo4j / NetworkX | Entity-relationship storage |
| RAG | Retrieve → Augment → Generate | Context-aware LLM responses |
| AGI Concepts | Self-reflection, Meta-learning | Advanced reasoning |
| LLMs | GPT-4, Claude, LLaMA | Language understanding |
| Robotics | ROS 2 | Physical world interaction |
| Quantum Computing | Qiskit | Quantum optimization |
| Digital Twins | Real-time simulation | Virtual physical replicas |
| Edge AI | ONNX Runtime | On-device inference |
| IoT | MQTT | Device telemetry |
| Computer Vision | YOLO / ResNet | Object detection |
| Reinforcement Learning | PPO / DQN | Optimal policy learning |
| Multi-Agent Systems | Agent communication | Collaborative solving |

## API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/universal-robotics-brain/process | Process input data and return results |
| POST | /api/v1/universal-robotics-brain/analyze | Analyze data and generate insights |
| GET | /api/v1/universal-robotics-brain/status | Get system status and health metrics |
| PUT | /api/v1/universal-robotics-brain/configure | Update system configuration parameters |
| POST | /api/v1/universal-robotics-brain/predict | Generate predictions based on input |
| GET | /api/v1/universal-robotics-brain/report | Generate comprehensive summary report |
| POST | /api/v1/universal-robotics-brain/optimize | Optimize system resources and parameters |


## Real-Time AI Integration

This project integrates **all 19 AI/ML technologies** with real-time data capabilities:

| Capability | Implementation |
|-----------|---------------|
| **Real-Time Data** | Web search (DuckDuckGo, Wikipedia, NewsAPI) |
| **Free AI Models** | Phi-3, MiniLM, Florence-2 (via transformers) |
| **Premium Models** | GPT-4, Claude 3, Groq (via API keys) |
| **Model Config** | Set `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY` env vars |
| **Auto Fallback** | Premium → Free local → Template-based generation |

### Quick Start
```bash
# Install dependencies
pip install -r requirements.txt

# Run with free models (no API key needed)
python src/main.py

# Or with premium models
set OPENAI_API_KEY=your_key_here
python src/main.py
```

### All 19 Technologies Integrated
1. **AI Agents** — LangChain AgentExecutor with real web search + LLM
2. **Agentic AI** — ReAct (perceive→reason→act→observe→reflect→iterate)
3. **MCP** — Model Context Protocol tool server
4. **LangGraph** — StateGraph workflow orchestration with branching
5. **LangChain** — Composable pipelines (Prompt→LLM→Parse→Memory→Tool)
6. **Vector DB** — Real embeddings via sentence-transformers, cosine similarity search
7. **Long-Term Memory** — Episodic, semantic, procedural with importance consolidation
8. **Knowledge Graphs** — NetworkX DiGraph with relationship traversal
9. **RAG** — Full pipeline: retrieve → augment → generate with real context
10. **AGI Concepts** — Chain-of-thought, self-reflection, meta-learning
11. **LLMs** — Multi-model gateway (Phi-3, GPT-4, Claude, Groq)
12. **Robotics** — Simulated ROS 2 control with sensor feedback
13. **Quantum Computing** — Qiskit-style circuit simulation (QAOA, Grover, VQE)
14. **Digital Twins** — Real-time state synchronization with predictions
15. **Edge AI** — Quantized inference (INT8/FP16), NPU/GPU acceleration
16. **IoT** — MQTT/CoAP device telemetry and command
17. **Computer Vision** — YOLO/Florence-2 object detection and scene understanding
18. **Reinforcement Learning** — PPO/DQN/SAC training with reward curves
19. **Multi-Agent Systems** — Hierarchical/federated agent coordination

## Claude Opus 4.8 + AI Technology Stack (May 2026)

| Technology | Model/Version | Status |
|-----------|---------------|--------|
| **Claude Opus 4.8** | `claude-opus-4-8` | **Latest (May 28, 2026)** — 6/7 benchmark leader |
| Claude Sonnet 4.6 | `claude-sonnet-4-6` | Balanced speed/intelligence |
| Claude Haiku 4.5 | `claude-haiku-4-5` | Fastest model |
| Claude Mythos Preview | Coming weeks | Next tier above Opus — Project Glasswing |
| Effort Control | low/medium/high/xhigh/max | Per-request thinking depth |
| Dynamic Workflows | Parallel subagent orchestration | Claude Code feature |
| Adaptive Thinking | Per-turn reasoning decisions | Opus 4.8 native |
| Fast Mode | 2.5x speed | $10/$50 per MTok |
| Mid-Conversation System | In-messages array | Active learning |

### Claude Opus 4.8 Benchmarks
| Benchmark | Score |
|-----------|-------|
| SWE-bench Pro | 69.2% |
| Terminal-Bench 2.1 | 74.6% |
| GDPval-AA | 1890 Elo |
| OSWorld-Verified | 83.4% |
| Online-Mind2Web | 84% |

### Quick Start
```bash
# Free (no API key)
python src/main.py

# With Claude Opus 4.8 (latest, best quality)
set ANTHROPIC_API_KEY=sk-ant-...
python src/main.py

# With Effort Control (Opus 4.8 feature)
set ANTHROPIC_API_KEY=sk-ant-...
set CLAUDEEFFORT=max
python src/main.py

# With Fast Mode (2.5x speed)
set ANTHROPIC_API_KEY=sk-ant-...
set CLAUDE_FAST_MODE=true
python src/main.py
```

### All 19 Technologies
AI Agents · Agentic AI · MCP · LangGraph · LangChain · Vector DB · Long-Term Memory · Knowledge Graphs · RAG · AGI Concepts · LLMs · Robotics · Quantum Computing · Digital Twins · Edge AI · IoT · Computer Vision · Reinforcement Learning · Multi-Agent Systems

---

## Dashboard Frontend

Full React + TypeScript + Tailwind CSS dashboard with real-time visualizations.

### Pages
| Page | Description |
|------|-------------|
| **Command Center** | Real-time metrics, technology radar, model distribution, request volume charts |
| **Robotics Control** | Motion planning, perception, task decomposition, joint angle visualization |
| **Swarm Coordination** | 10-robot swarm simulation with formation control (circle/line/V/grid) |
| **AI Models** | Claude Opus 4.8 benchmarks, model registry, API testing, feature showcase |
| **Knowledge & Memory** | Knowledge graph canvas, vector DB search, RAG pipeline, episodic/semantic/procedural memory |
| **Digital Twin** | 3D robotic arm visualization, what-if analysis, real-time predictions |
| **Quantum Computing** | Quantum circuit renderer, QAOA/Grover/VQE simulation, measurement histograms |
| **System Health** | CPU/memory/network monitoring, dependency status, memory store stats |
| **Prompt Manager** | 38 prompts across 10 categories with search and detail view |
| **LLM Chat** | Chat with Claude Opus 4.8, Phi-3, or AI Agents with effort control |

### Quick Start (with Dashboard)
```bash
# One-command start (builds frontend if needed)
# Windows:
start.bat
# Linux/Mac:
chmod +x start.sh && ./start.sh

# Or manually:
cd frontend && npm install && npm run build && cd ..
python src/main.py
```

Dashboard: **http://localhost:9221**

### Frontend Development
```bash
cd frontend
npm install
npm run dev    # Vite dev server on port 3000 (proxies API to 9221)
```

### Frontend Tech Stack
- React 18 + TypeScript + Vite
- Tailwind CSS (cyberpunk/neon theme)
- Recharts (charts & visualizations)
- Framer Motion (animations)
- Lucide React (icons)
- Canvas 2D (swarm simulation, knowledge graph, quantum circuits, digital twin)
