"""Master Problems Database - Aggregates all 1000+ Oil & Gas problems"""
from typing import List, Dict, Optional
from .drilling_problems import DRILLING_PROBLEMS
from .production_problems import PRODUCTION_PROBLEMS
from .well_integrity_problems import WELL_INTEGRITY_PROBLEMS
from .hse_problems import HSE_PROBLEMS
from .equipment_problems import EQUIPMENT_PROBLEMS
from .reservoir_problems import RESERVOIR_PROBLEMS
from .pipeline_problems import PIPELINE_PROBLEMS
from .refinery_problems import REFINERY_PROBLEMS
from .offshore_problems import OFFSHORE_PROBLEMS
from .digital_problems import DIGITAL_PROBLEMS


SECTIONS = {
    "drilling": {
        "name": "Drilling Operations",
        "icon": "derrill",
        "description": "Drilling processes, wellbore stability, BHA management, and directional drilling",
        "problems": DRILLING_PROBLEMS
    },
    "production": {
        "name": "Production Operations",
        "icon": "oil_well",
        "description": "Artificial lift, well testing, flow assurance, and production optimization",
        "problems": PRODUCTION_PROBLEMS
    },
    "well_integrity": {
        "name": "Well Integrity",
        "icon": "shield",
        "description": "Casing, tubing, cementing, barriers, and well control equipment",
        "problems": WELL_INTEGRITY_PROBLEMS
    },
    "hse": {
        "name": "Health, Safety & Environment",
        "icon": "safety",
        "description": "Personnel safety, process safety, environmental compliance, and emergency response",
        "problems": HSE_PROBLEMS
    },
    "equipment": {
        "name": "Equipment & Machinery",
        "icon": "gear",
        "description": "Rotating equipment, static equipment, instruments, and predictive maintenance",
        "problems": EQUIPMENT_PROBLEMS
    },
    "reservoir": {
        "name": "Reservoir Management",
        "icon": "reservoir",
        "description": "Reservoir pressure, waterflood, formation damage, and enhanced recovery",
        "problems": RESERVOIR_PROBLEMS
    },
    "pipeline": {
        "name": "Pipeline & Transportation",
        "icon": "pipeline",
        "description": "Leak detection, integrity, flow optimization, and product quality",
        "problems": PIPELINE_PROBLEMS
    },
    "refinery": {
        "name": "Refinery Operations",
        "icon": "refinery",
        "description": "Conversion units, separation, treating, product quality, and utilities",
        "problems": REFINERY_PROBLEMS
    },
    "offshore": {
        "name": "Offshore Operations",
        "icon": "platform",
        "description": "Subsea systems, risers, DP, FPSO, and structural integrity",
        "problems": OFFSHORE_PROBLEMS
    },
    "digital": {
        "name": "Digital Transformation",
        "icon": "digital",
        "description": "Cybersecurity, IoT, digital twins, AI/ML, and cloud infrastructure",
        "problems": DIGITAL_PROBLEMS
    }
}


def get_all_problems() -> List[Dict]:
    """Get all problems across all sections."""
    all_problems = []
    for section_key, section in SECTIONS.items():
        for problem in section["problems"]:
            problem["section"] = section_key
            problem["section_name"] = section["name"]
            all_problems.append(problem)
    return all_problems


def get_problems_by_section(section: str) -> List[Dict]:
    """Get problems for a specific section."""
    if section not in SECTIONS:
        return []
    return SECTIONS[section]["problems"]


def get_problem_by_id(problem_id: str) -> Optional[Dict]:
    """Get a specific problem by its ID."""
    all_problems = get_all_problems()
    for p in all_problems:
        if p["id"] == problem_id:
            return p
    return None


def search_problems(query: str) -> List[Dict]:
    """Search problems by title, description, or category."""
    query_lower = query.lower()
    return [
        p for p in get_all_problems()
        if query_lower in p["title"].lower()
        or query_lower in p["description"].lower()
        or query_lower in p.get("category", "").lower()
    ]


def get_problems_by_severity(severity: str) -> List[Dict]:
    """Get problems filtered by severity."""
    return [p for p in get_all_problems() if p["severity"] == severity]


def get_statistics() -> Dict:
    """Get statistics about the problems database."""
    all_problems = get_all_problems()
    sections_stats = {}
    for section_key, section in SECTIONS.items():
        problems = section["problems"]
        sections_stats[section_key] = {
            "name": section["name"],
            "count": len(problems),
            "critical": sum(1 for p in problems if p["severity"] == "critical"),
            "high": sum(1 for p in problems if p["severity"] == "high"),
            "medium": sum(1 for p in problems if p["severity"] == "medium"),
            "low": sum(1 for p in problems if p["severity"] == "low"),
            "categories": list(set(p.get("category", "general") for p in problems))
        }

    return {
        "total_problems": len(all_problems),
        "sections": sections_stats,
        "severity_distribution": {
            "critical": sum(1 for p in all_problems if p["severity"] == "critical"),
            "high": sum(1 for p in all_problems if p["severity"] == "high"),
            "medium": sum(1 for p in all_problems if p["severity"] == "medium"),
            "low": sum(1 for p in all_problems if p["severity"] == "low")
        },
        "total_sections": len(SECTIONS),
        "total_categories": len(set(p.get("category", "general") for p in all_problems))
    }
