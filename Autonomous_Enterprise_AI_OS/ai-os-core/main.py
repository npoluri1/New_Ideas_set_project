import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from kernel.scheduler import AgentScheduler
from kernel.message_bus import MessageBus
from kernel.memory_manager import MemoryManager
from kernel.plugin_system import PluginSystem
from kernel.mcp_bridge import MCPBridge
from kernel.config import settings
from api.routes import router
from dashboard_plugin import mount_dashboard


class AIOSKernel:
    def __init__(self):
        self.message_bus = MessageBus()
        self.memory = MemoryManager()
        self.scheduler = AgentScheduler(self.message_bus)
        self.plugins = PluginSystem()
        self.mcp = MCPBridge()
        self._running = False

    async def boot(self):
        await self.message_bus.start()
        await self.memory.initialize()
        await self.plugins.load_all()
        await self.mcp.initialize()
        self._running = True

    async def shutdown(self):
        self._running = False
        await self.scheduler.shutdown_all()
        await self.mcp.shutdown()
        await self.plugins.unload_all()
        await self.memory.close()
        await self.message_bus.stop()


kernel = AIOSKernel()


@asynccontextmanager
async def lifespan(app: FastAPI):
    resource = Resource(attributes={"service.name": "ai-os-kernel"})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=settings.otel_endpoint)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)
    await kernel.boot()
    yield
    await kernel.shutdown()


app = FastAPI(title="Autonomous Enterprise AI OS", lifespan=lifespan)
app.include_router(router, prefix="/api/v1/os")



mount_dashboard(app, "Autonomous Enterprise AI OS", "Autonomous operating system for enterprises")
@app.get("/health")
async def health():
    return {
        "status": "active" if kernel._running else "booting",
        "kernel": "ai-os",
        "version": "1.0.0",
        "agents_active": len(kernel.scheduler.active_agents),
        "plugins_loaded": len(kernel.plugins.loaded),
    }


@app.get("/kernel/status")
async def kernel_status():
    return {
        "scheduler": {
            "active_agents": list(kernel.scheduler.active_agents.keys()),
            "task_queue_size": kernel.scheduler.queue_size(),
        },
        "memory": {
            "tiers": list(kernel.memory.tiers.keys()),
            "usage": await kernel.memory.get_usage(),
        },
        "plugins": [p.metadata for p in kernel.plugins.loaded.values()],
        "mcp": {"tools_count": len(kernel.mcp.tools)},
        "message_bus": {
            "topics": list(kernel.message_bus.topics.keys()),
            "messages_processed": kernel.message_bus.metrics["processed"],
        },
    }
