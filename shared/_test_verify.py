"""Quick verification script for the extended platform."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shared'))

from shared.orchestrator import engine, ProjectCategory, ProjectSpec, ModelTier
from shared.dashboard import get_dashboard_home, get_projects_list, get_project_detail, get_models_info, generate_html_dashboard
from shared.backend.platform_routes import router
from shared.domain_templates import get_project_spec_for_directory, match_domain

print("ProjectEngine stats:", engine.get_stats())
print(f"Platform routes: {len(router.routes)} routes")

spec = get_project_spec_for_directory('AI_Medical_Diagnosis_Engine')
print(f"Med spec: {spec['name']} -> {spec['category']}, {len(spec['agents'])} agents, {len(spec['mcp_tools'])} tools")

spec2 = get_project_spec_for_directory('Quantum_Chip_Design_Platform')
print(f"Quantum spec: {spec2['name']} -> {spec2['category']}, quantum={spec2['use_quantum']}")

spec3 = get_project_spec_for_directory('AI_Robotic_Surgery_System')
print(f"Robotics spec: {spec3['name']} -> {spec3['category']}, robotics={spec3['use_robotics']}")

ps = ProjectSpec(**spec)
engine.register_project(ps)
print(f"Total registered: {len(engine._projects)}")

home = get_dashboard_home()
print(f"Dashboard: {home['total_projects']} projects")

html = generate_html_dashboard()
print(f"HTML dashboard: {len(html)} chars")

print("\n=== ALL VERIFICATION PASSED ===")
