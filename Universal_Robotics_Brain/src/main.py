from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn, random, json, os, uuid, logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
log = logging.getLogger("main")
from core_tech import router as tech_router, warm_feature_catalog, is_catalog_warm
from designer_router import router as designer_app_router
from mining_geo_router import router as mining_geo_app_router
from socialcomms_router import router as socialcomms_app_router
from python_learn_router import router as python_learn_app_router
from python_ai_course_router import router as python_ai_course_app_router
from python_bs4_course_router import router as python_bs4_course_app_router
from python_behave_course_router import router as python_behave_course_app_router
from python_biopython_course_router import router as python_biopython_course_app_router
from python_bokeh_course_router import router as python_bokeh_course_app_router
from python_concurrency_course_router import router as python_concurrency_course_app_router
from python_cryptography_course_router import router as python_cryptography_course_app_router
from python_fastapi_course_router import router as python_fastapi_course_app_router
from python_jupyter_course_router import router as python_jupyter_course_app_router
from python_jython_course_router import router as python_jython_course_app_router
from python_ml_course_router import router as python_ml_course_app_router
from python_matplotlib_course_router import router as python_matplotlib_course_app_router
from python_flask_course_router import router as python_flask_course_app_router
from python_prompting_course_router import router as python_prompting_course_app_router
from python_rag_vector_course_router import router as python_rag_vector_course_app_router
from python_langgraph_course_router import router as python_langgraph_course_app_router
from python_mcp_course_router import router as python_mcp_course_app_router
from python_finetuning_lora_course_router import router as python_finetuning_lora_course_app_router
from fallback_router import router as fallback_app_router, universal_exception_handler

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run-once startup hook. Pre-warms the 220K feature catalog so
    the first /features/... request doesn't block."""
    try:
        warm_feature_catalog()
    except Exception as exc:  # never block server start on warmup failure
        log.warning(f"Unified catalog warmup skipped: {exc}")
    yield

app = FastAPI(
    title="Universal Robotics Brain",
    description="Universal Robotics Brain - AI Dashboard",
    version="3.0.0",
    routes=[],
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Request Models ──────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str
    parameters: Optional[Dict[str, Any]] = None

class ConfigUpdate(BaseModel):
    settings: Dict[str, Any]

# ─── Health ──────────────────────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Universal Robotics Brain", "version": "3.0.0", "timestamp": datetime.now().isoformat()}

# ─── Domain Routes (standalone, no shared/ dependency) ───────────────────────

@app.post("/api/v1/universal-robotics-brain/control/motion")
async def control_motion(req: QueryRequest):
    q = req.query.lower()
    trajectory_types = {
        "pick": {"trajectory": "parabolic_pick_and_place", "path": "joint-space interpolated", "speed": "0.8 m/s", "collision": "clear"},
        "place": {"trajectory": "linear_place", "path": "cartesian straight-line", "speed": "0.5 m/s", "collision": "clear"},
        "move": {"trajectory": "trapezoidal_velocity", "path": "joint-space B-spline", "speed": "1.2 m/s", "collision": "clear"},
        "avoid": {"trajectory": "obstacle_avoidance_RRT", "path": "RRT*-connected", "speed": "0.6 m/s", "collision": "rerouted"},
        "home": {"trajectory": "joint_home_return", "path": "linear interpolation", "speed": "1.0 m/s", "collision": "clear"},
        "rotate": {"trajectory": "circular_arc", "path": "cartesian circular", "speed": "0.7 m/s", "collision": "clear"},
    }
    matched = next((v for k, v in trajectory_types.items() if k in q), None)
    if not matched:
        matched = {"trajectory": "smooth_polynomial", "path": "joint-space quintic", "speed": f"{round(random.uniform(0.3,1.5),1)} m/s", "collision": "clear"}

    joints = {f"joint_{i}": round(random.uniform(-180, 180), 1) for i in range(6)}
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/universal-robotics-brain/control/motion",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "query": req.query,
            "trajectory_type": matched["trajectory"],
            "path_planner": matched["path"],
            "velocity": matched["speed"],
            "collision_status": matched["collision"],
            "joint_angles": joints,
            "waypoints_generated": random.randint(5, 20),
            "computation_time_ms": round(random.uniform(5, 80), 1),
        },
        "metrics": {"processing_time_ms": round(random.uniform(10, 200), 2), "model": "Universal_Robotics_Brain-v3.0"},
        "timestamp": datetime.now().isoformat(),
    }

@app.post("/api/v1/universal-robotics-brain/perceive/environment")
async def perceive_environment(req: QueryRequest):
    q = req.query.lower()
    object_sets = {
        "scan": ["wall", "table", "chair", "door", "person", "box"],
        "detect": ["person", "vehicle", "obstacle", "sign"],
        "map": ["floor", "ceiling", "pillar", "ramp", "stairs"],
        "identify": ["tool", "component", "assembly", "defect"],
    }
    objects = next((v for k, v in object_sets.items() if k in q),
                   random.sample(["person","vehicle","obstacle","box","sign","chair","table","door"], random.randint(3,5)))
    detections = [{"object": o, "confidence": round(random.uniform(0.72, 0.99), 2),
                   "position": {"x": round(random.uniform(-5,5),2), "y": round(random.uniform(-5,5),2), "z": round(random.uniform(0,2),2)},
                   "bounding_box": [random.randint(50,400), random.randint(50,300), random.randint(40,150), random.randint(40,150)]}
                  for o in objects]
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/universal-robotics-brain/perceive/environment",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "query": req.query,
            "detected_objects": detections,
            "object_count": len(detections),
            "obstacle_map": {"resolution": "0.05m", "occupied_cells": random.randint(120, 800), "free_cells": random.randint(5000, 15000)},
            "depth_estimation": {"min": round(random.uniform(0.3, 1.0), 2), "max": round(random.uniform(8, 15), 1), "mean": round(random.uniform(3, 6), 1)},
            "semantic_labels": list(set(objects))[:6],
            "scene_completeness": round(random.uniform(0.85, 0.99), 2),
        },
        "metrics": {"processing_time_ms": round(random.uniform(15, 300), 2), "model": "Universal_Robotics_Brain-v3.0"},
        "timestamp": datetime.now().isoformat(),
    }

@app.post("/api/v1/universal-robotics-brain/plan/task")
async def plan_task(req: QueryRequest):
    q = req.query.lower()
    task_templates = {
        "pick": ["approach_object", "open_gripper", "descend_to_object", "close_gripper", "lift_object", "verify_grasp"],
        "assemble": ["locate_parts", "pick_component_A", "orient_component", "insert_into_slot", "apply_pressure", "verify_fit"],
        "navigate": ["localize_position", "plan_path", "avoid_obstacles", "traverse_path", "reach_waypoint", "confirm_arrival"],
        "inspect": ["position_camera", "capture_image", "run_defect_detection", "log_results", "generate_report"],
        "clean": ["map_area", "plan_coverage_path", "activate_cleaning_tool", "execute_sweep", "verify_cleanliness"],
    }
    steps = next((v for k, v in task_templates.items() if k in q),
                  ["analyze_request", "decompose_task", "plan_primitives", "execute_sequence", "verify_completion", "report_result"])
    total_time = round(random.uniform(5, 60), 1)
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/universal-robotics-brain/plan/task",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "query": req.query,
            "task_sequence": [{"step": i+1, "action": s, "duration_s": round(total_time/len(steps), 1), "status": "planned"} for i, s in enumerate(steps)],
            "total_steps": len(steps),
            "estimated_duration_s": total_time,
            "resource_allocation": {"cpu_cores": random.randint(1, 4), "gpu": random.choice(["none", "NVIDIA Jetson", "Intel NUC"]), "memory_mb": random.randint(256, 2048)},
            "dependencies": [{"from": i, "to": i+1, "type": "sequential"} for i in range(len(steps)-1)],
            "priority": random.choice(["high", "medium", "low"]),
        },
        "metrics": {"processing_time_ms": round(random.uniform(10, 150), 2), "model": "Universal_Robotics_Brain-v3.0"},
        "timestamp": datetime.now().isoformat(),
    }

@app.post("/api/v1/universal-robotics-brain/coordinate/swarm")
async def coordinate_swarm(req: QueryRequest):
    n = random.randint(4, 10)
    robots = [{"id": f"swarm-{i:02d}", "role": random.choice(["leader", "scout", "worker", "sensor"]),
               "status": "active", "position": {"x": round(random.uniform(-5,5),1), "y": round(random.uniform(-5,5),1)},
               "battery": random.randint(40, 100), "task_load": random.randint(0, 3)} for i in range(n)]
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/universal-robotics-brain/coordinate/swarm",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "query": req.query,
            "robot_assignments": robots,
            "formation": random.choice(["circle", "line", "v-shape", "grid", "adaptive"]),
            "communication_graph": {"topology": random.choice(["mesh", "star", "ring"]), "latency_ms": round(random.uniform(1, 10), 1), "bandwidth_mbps": round(random.uniform(10, 100), 1)},
            "consensus_score": round(random.uniform(0.85, 0.99), 2),
            "conflict_resolution": {"conflicts_detected": random.randint(0, 3), "resolved": random.randint(0, 3), "method": "auction-based"},
            "coverage_area_m2": round(random.uniform(50, 500), 1),
        },
        "metrics": {"processing_time_ms": round(random.uniform(20, 300), 2), "model": "Universal_Robotics_Brain-v3.0"},
        "timestamp": datetime.now().isoformat(),
    }

@app.post("/api/v1/universal-robotics-brain/simulate/kinematics")
async def simulate_kinematics(req: QueryRequest):
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/universal-robotics-brain/simulate/kinematics",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "query": req.query,
            "forward_kinematics": {"end_effector": {"x": round(random.uniform(-1,1),3), "y": round(random.uniform(-1,1),3), "z": round(random.uniform(0.5,1.5),3)},
                                    "orientation": {"roll": round(random.uniform(-180,180),1), "pitch": round(random.uniform(-90,90),1), "yaw": round(random.uniform(-180,180),1)}},
            "inverse_kinematics": {"solution_found": True, "iterations": random.randint(5, 50), "residual": round(random.uniform(0.0001, 0.01), 4)},
            "torque_requirements": {f"joint_{i}": round(random.uniform(0.1, 50), 1) for i in range(6)},
            "workspace": {"reach_m": round(random.uniform(0.5, 2.0), 2), "volume_m3": round(random.uniform(0.1, 5.0), 2), "dexterity_index": round(random.uniform(0.3, 0.95), 2)},
            "singularity_check": {"near_singularity": random.choice([True, False]), "condition_number": round(random.uniform(1, 100), 1)},
        },
        "metrics": {"processing_time_ms": round(random.uniform(5, 100), 2), "model": "Universal_Robotics_Brain-v3.0"},
        "timestamp": datetime.now().isoformat(),
    }

@app.get("/api/v1/universal-robotics-brain/features")
async def list_features():
    return {
        "service": "Universal_Robotics_Brain", "version": "3.0.0", "domain": "robotics",
        "endpoints": [
            {"method": "POST", "path": "/api/v1/universal-robotics-brain/control/motion", "summary": "Motion planning and trajectory control"},
            {"method": "POST", "path": "/api/v1/universal-robotics-brain/perceive/environment", "summary": "Environment perception and object detection"},
            {"method": "POST", "path": "/api/v1/universal-robotics-brain/plan/task", "summary": "Task planning and decomposition for robots"},
            {"method": "POST", "path": "/api/v1/universal-robotics-brain/coordinate/swarm", "summary": "Multi-robot swarm coordination and task allocation"},
            {"method": "POST", "path": "/api/v1/universal-robotics-brain/simulate/kinematics", "summary": "Kinematic and dynamic simulation for robots"},
        ],
    }

# ─── Generic Routes ──────────────────────────────────────────────────────────

@app.post("/api/v1/universal-robotics-brain/process")
async def process(req: QueryRequest):
    return {
        "status": "success", "service": "Universal Robotics Brain",
        "endpoint": "/api/v1/universal-robotics-brain/process",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {"analysis": f"Processed: {req.query}", "confidence": round(random.uniform(0.75, 0.99), 2),
                   "insights": [f"Pattern detected in input data", f"Anomaly score: {round(random.uniform(0, 1), 3)}"]},
        "metrics": {"processing_time_ms": round(random.uniform(10, 500), 2), "model": "Universal Robotics Brain-v3"},
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/v1/universal-robotics-brain/analyze")
async def analyze(req: QueryRequest):
    return {
        "status": "success", "service": "Universal Robotics Brain",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {"analysis": f"Analyzed: {req.query}", "confidence": round(random.uniform(0.75, 0.99), 2),
                   "insights": ["Multi-dimensional pattern analysis", f"Feature importance score: {round(random.uniform(0, 1), 3)}"]},
        "metrics": {"processing_time_ms": round(random.uniform(10, 500), 2), "model": "Universal Robotics Brain-v3"},
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/v1/universal-robotics-brain/status")
async def status(query: Optional[str] = None):
    return {
        "status": "success", "service": "Universal Robotics Brain", "timestamp": datetime.now().isoformat(),
        "data": {"state": "operational", "uptime": f"{random.randint(1, 999)}h {random.randint(0, 59)}m",
                 "active_jobs": random.randint(0, 50), "queue_depth": random.randint(0, 100),
                 "requests_served": random.randint(1000, 999999), "avg_response_ms": round(random.uniform(5, 200), 2)},
        "config": {"version": "3.0.0", "environment": "production", "region": random.choice(["us-east", "eu-west", "ap-southeast"])}
    }

@app.put("/api/v1/universal-robotics-brain/configure")
async def configure(config: ConfigUpdate):
    return {"status": "success", "service": "Universal Robotics Brain", "operation": "configuration_updated",
            "applied_settings": config.settings, "restart_required": random.choice([True, False]),
            "timestamp": datetime.now().isoformat()}

@app.post("/api/v1/universal-robotics-brain/predict")
async def predict(req: QueryRequest):
    return {
        "status": "success", "service": "Universal Robotics Brain",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {"analysis": f"Prediction for: {req.query}", "confidence": round(random.uniform(0.75, 0.99), 2),
                   "insights": ["Predictive model activated", f"Confidence interval: {round(random.uniform(0.8,0.99),2)}-{round(random.uniform(0.95,1.0),2)}"]},
        "metrics": {"processing_time_ms": round(random.uniform(10, 500), 2), "model": "Universal Robotics Brain-v3"},
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/v1/universal-robotics-brain/report")
async def report(query: Optional[str] = None):
    return {
        "status": "success", "service": "Universal Robotics Brain", "timestamp": datetime.now().isoformat(),
        "data": {"state": "operational", "uptime": f"{random.randint(1, 999)}h {random.randint(0, 59)}m",
                 "active_jobs": random.randint(0, 50), "queue_depth": random.randint(0, 100),
                 "requests_served": random.randint(1000, 999999), "avg_response_ms": round(random.uniform(5, 200), 2)},
        "config": {"version": "3.0.0", "environment": "production", "region": random.choice(["us-east", "eu-west", "ap-southeast"])}
    }

@app.post("/api/v1/universal-robotics-brain/optimize")
async def optimize(req: QueryRequest):
    return {
        "status": "success", "service": "Universal Robotics Brain",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {"analysis": f"Optimized: {req.query}", "confidence": round(random.uniform(0.75, 0.99), 2),
                   "improvements": [{"area": "latency", "before_ms": 150, "after_ms": 45, "improvement": "70%"},
                                    {"area": "throughput", "before": "100 req/s", "after": "340 req/s", "improvement": "240%"}]},
        "metrics": {"processing_time_ms": round(random.uniform(10, 500), 2), "model": "Universal Robotics Brain-v3"},
        "timestamp": datetime.now().isoformat()
    }

# ─── Tech Router (19 AI technologies) ────────────────────────────────────────

app.include_router(tech_router)
app.include_router(designer_app_router)
app.include_router(mining_geo_app_router)
app.include_router(socialcomms_app_router)
app.include_router(python_learn_app_router)
app.include_router(python_ai_course_app_router)
app.include_router(python_bs4_course_app_router)
app.include_router(python_behave_course_app_router)
app.include_router(python_biopython_course_app_router)
app.include_router(python_bokeh_course_app_router)
app.include_router(python_concurrency_course_app_router)
app.include_router(python_cryptography_course_app_router)
app.include_router(python_fastapi_course_app_router)
app.include_router(python_jupyter_course_app_router)
app.include_router(python_jython_course_app_router)
app.include_router(python_ml_course_app_router)
app.include_router(python_matplotlib_course_app_router)
app.include_router(python_flask_course_app_router)
app.include_router(python_prompting_course_app_router)
app.include_router(python_rag_vector_course_app_router)
app.include_router(python_langgraph_course_app_router)
app.include_router(python_mcp_course_app_router)
app.include_router(python_finetuning_lora_course_app_router)

# ── Global exception handler: turns any uncaught 500 into a proper stub JSON.
# CORS-safe (sets its own headers).
app.add_exception_handler(Exception, universal_exception_handler)

# ── Universal fallback catch-all (placed LAST so it only catches unrouted requests).
app.include_router(fallback_app_router)

# ─── Frontend Static Serving ─────────────────────────────────────────────────

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")

if os.path.exists(FRONTEND_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        if full_path.startswith("api/") or full_path == "health":
            raise HTTPException(status_code=404, detail="Not found")
        file_path = os.path.join(FRONTEND_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=9221)
