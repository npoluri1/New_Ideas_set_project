"""Reservoir Management - 100 Real-Time Production Issues"""
RESERVOIR_PROBLEMS = [
    {
        "id": "RM-001",
        "title": "Reservoir Pressure Depletion Management",
        "description": "Declining reservoir pressure affecting production rates, well productivity, and ultimate recovery requiring pressure maintenance strategies.",
        "severity": "high",
        "category": "pressure_management",
        "root_causes": ["production_without_injection", "poor_injector_performance", "water_fingering", "gas_coning"],
        "ai_solution": "Real-time reservoir pressure monitoring with material balance analysis and injection optimization for pressure maintenance.",
        "code": "class ReservoirPressureManager:\n    def __init__(self, reservoir_config):\n        self.config = reservoir_config\n        self.pressure_history = []\n\n    def analyze(self, reservoir_pressure, production_rate, injection_rate, water_cut, gor) -> dict:\n        self.pressure_history.append(reservoir_pressure)\n        depletion_rate = self._depletion_rate()\n        material_balance = self._material_balance(reservoir_pressure, production_rate, injection_rate)\n        voidage_replacement = injection_rate / production_rate if production_rate > 0 else 0\n        recovery_factor = self._recovery_factor(reservoir_pressure)\n\n        return {\n            'reservoir_pressure_psi': float(reservoir_pressure),\n            'depletion_rate_psi_month': float(depletion_rate),\n            'voidage_replacement_ratio': float(voidage_replacement),\n            'material_balance_status': material_balance,\n            'recovery_factor_pct': float(recovery_factor * 100),\n            'estimated_original_pressure_psi': float(self.config.get('initial_pressure', 3000)),\n            'pressure_maintenance_needed': voidage_replacement < 1.0,\n            'injection_optimization': self._inject_optimize(production_rate, injection_rate, water_cut),\n            'enhanced_recovery_opportunities': self._eor_opportunities(reservoir_pressure, recovery_factor, water_cut)\n        }\n\n    def _depletion_rate(self):\n        if len(self.pressure_history) < 2: return 0\n        return (self.pressure_history[-1] - self.pressure_history[-2])\n\n    def _material_balance(self, p, q, q_inj):\n        withdrawal = q * 5.615  # bbl/day\n        injection = q_inj * 5.615\n        net = withdrawal - injection\n        if net > 1000: return 'UNDER-INJECTED'\n        if net < -1000: return 'OVER-INJECTED'\n        return 'BALANCED'\n\n    def _eor_opportunities(self, p, rf, wc):\n        opps = []\n        if rf < 0.3: opps.extend(['Waterflood optimization', 'Polymer flooding', 'Infill drilling'])\n        if rf < 0.5: opps.extend(['WAG injection', 'Gas injection', 'Thermal recovery'])\n        if wc > 0.8: opps.extend(['Water shutoff treatment', 'Profile modification'])\n        return opps",
        "prompt": "Reservoir pressure management:\nCurrent Pressure: {pressure} psi (Initial: {initial} psi)\nProduction Rate: {production} bopd\nInjection Rate: {injection} bwpd\nWater Cut: {wc}%, GOR: {gor} scf/bbl\n\nProvide:\n1. Depletion rate and material balance\n2. Voidage replacement analysis\n3. Recovery factor assessment\n4. Injection optimization strategy\n5. EOR opportunity identification",
        "kpis_affected": ["reservoir_pressure", "voidage_replacement", "recovery_factor", "production_decline"],
        "real_time_params": ["reservoir_pressure", "production_rate", "injection_rate", "water_cut", "gor"]
    },
    {
        "id": "RM-002",
        "title": "Waterflood Optimization",
        "description": "Optimizing water injection patterns, rates, and water quality to maximize oil recovery while managing water cut and sweep efficiency.",
        "severity": "high",
        "category": "secondary_recovery",
        "root_causes": ["poor_sweep_efficiency", "water_fingering", "injector_breakthrough", "low_injectivity"],
        "ai_solution": "Waterflood surveillance using tracer analysis, injection profile monitoring, and pattern balancing algorithms.",
        "code": "class WaterfloodOptimizer:\n    def __init__(self):\n        self.pattern_performance = {}\n\n    def optimize(self, injector_rates, producer_rates, water_cuts, pressures, pattern_data) -> dict:\n        sweep_efficiency = self._sweep_efficiency(water_cuts, pattern_data)\n        injection_balance = self._injection_balance(injector_rates, producer_rates)\n        breakthrough_status = self._breakthrough_analysis(water_cuts)\n        allocation_efficiency = self._allocation_efficiency(injector_rates, producer_rates)\n\n        return {\n            'sweep_efficiency_pct': float(sweep_efficiency * 100),\n            'injection_balance': injection_balance,\n            'breakthrough_status': breakthrough_status,\n            'allocation_efficiency_pct': float(allocation_efficiency * 100),\n            'well_recommendations': self._well_recommendations(injector_rates, water_cuts, pressures),\n            'injection_rate_changes': self._rate_changes(injector_rates, producer_rates, allocation_efficiency),\n            'water_quality_requirements': self._water_quality(pattern_data),\n            'pattern_optimization': self._pattern_optimize(pattern_data, water_cuts)\n        }\n\n    def _sweep_efficiency(self, wcs, patterns):\n        avg_wc = np.mean(list(wcs.values())) if wcs else 0\n        return max(0, 1 - avg_wc)\n\n    def _injection_balance(self, inj, prod):\n        total_inj = sum(inj.values())\n        total_prod = sum(prod.values())\n        ratio = total_inj / total_prod if total_prod > 0 else 0\n        return {'ratio': ratio, 'status': 'UNDER' if ratio < 1.0 else 'OVER' if ratio > 1.2 else 'OPTIMAL'}\n\n    def _well_recommendations(self, inj, wcs, pressures):\n        recs = []\n        for well, wc in wcs.items():\n            if wc > 0.9: recs.append({'well': well, 'action': 'REDUCE_INJECTION', 'reason': 'HIGH_WATER_CUT'})\n        for well, rate in inj.items():\n            if rate < 100: recs.append({'well': well, 'action': 'INCREASE_INJECTION', 'reason': 'LOW_RATE'})\n        return recs",
        "prompt": "Waterflood optimization:\nInjector Rates: {injectors}\nProducer Rates: {producers}\nWater Cuts: {water_cuts}\nPattern Pressures: {pressures}\n\nProvide:\n1. Sweep efficiency assessment\n2. Injection balance analysis\n3. Breakthrough detection\n4. Injection allocation optimization\n5. Water quality requirements",
        "kpis_affected": ["sweep_efficiency", "voidage_replacement", "water_cut", "oil_incremental"],
        "real_time_params": ["injection_rate", "production_rate", "water_cut", "pressure", "tracer_data"]
    },
    {
        "id": "RM-003",
        "title": "Formation Damage Assessment",
        "description": "Skin damage from drilling, completion, or production operations reducing well productivity and requiring stimulation or remedial treatments.",
        "severity": "high",
        "category": "well_productivity",
        "root_causes": ["drilling_damage", "completion_damage", "production_damage", "scale", "fines_migration"],
        "ai_solution": "Real-time skin factor estimation using well test analysis, productivity monitoring, and damage mechanism identification.",
        "code": "class FormationDamageAssessor:\n    def __init__(self):\n        self.damage_types = ['drilling_mud', 'cement_filtrate', 'scale', 'fines', 'organic_deposits']\n\n    def assess(self, skin_factor, productivity_index, permeability, drawdown, flow_rate, well_test_data) -> dict:\n        damage_type = self._damage_type(skin_factor, well_test_data)\n        damage_severity = self._severity(skin_factor)\n        stimulation_potential = self._stimulation_potential(skin_factor, permeability)\n        cost_benefit = self._cost_benefit(stimulation_potential, flow_rate, drawdown)\n\n        return {\n            'skin_factor': float(skin_factor),\n            'damage_type': damage_type,\n            'damage_severity': damage_severity,\n            'productivity_index_bbl_psi': float(productivity_index),\n            'permeability_md': float(permeability),\n            'stimulation_type': stimulation_potential['type'],\n            'expected_pi_improvement': float(stimulation_potential['improvement']),\n            'cost_benefit_analysis': cost_benefit,\n            'treatment_recommendation': self._treatment(skin_factor, damage_type, permeability),\n            'candidate_ranking': self._candidate_ranking(skin_factor, permeability, cost_benefit)\n        }\n\n    def _damage_type(self, skin, test_data):\n        if skin > 10: return 'SEVERE_MUD_DAMAGE'\n        if skin > 5: return 'MODERATE_DAMAGE'\n        if skin > 0: return 'LIGHT_DAMAGE'\n        return 'STIMULATED'\n\n    def _stimulation_potential(self, skin, perm):\n        if skin > 5:\n            return {'type': 'ACID_STIMULATION', 'improvement': skin * 1.5}\n        if perm < 10:\n            return {'type': 'HYDRAULIC_FRACING', 'improvement': 3.0}\n        return {'type': 'MATRIX_TREATMENT', 'improvement': 1.5}\n\n    def _cost_benefit(self, stim, q, dd):\n        incremental = stim['improvement'] * q\n        cost = 50000 if stim['type'] == 'ACID_STIMULATION' else 200000\n        return {'incremental_oil_bopd': incremental, 'treatment_cost': cost, 'payback_months': cost / (incremented * 50) if incremented > 0 else 999}",
        "prompt": "Formation damage assessment:\nSkin Factor: {skin}\nProductivity Index: {pi} bbl/psi\nPermeability: {perm} md\nDrawdown: {dd} psi\nFlow Rate: {rate} bopd\nWell Test Data: {test_data}\n\nProvide:\n1. Damage type identification\n2. Damage severity classification\n3. Stimulation type recommendation\n4. Expected productivity improvement\n5. Cost-benefit analysis",
        "kpis_affected": ["skin_factor", "productivity_index", "stimulation_effectiveness", "cost_per_barrel"],
        "real_time_params": ["skin_factor", "productivity_index", "permeability", "drawdown", "flow_rate"]
    },
    {
        "id": "RM-004",
        "title": "Gas Coning and Channeling Detection",
        "description": "Gas or water coning into production wells from overlying aquifers or gas caps, causing excessive GOR or water cut and reducing oil recovery.",
        "severity": "high",
        "category": "production_mechanisms",
        "root_causes": ["high_production_rate", "thin_oil_column", "high_mobility_ratio", "proximity_to_gas_water"],
        "ai_solution": "Coning detection using production logging, GOR/water cut monitoring, and critical rate calculations.",
        "code": "class ConingDetector:\n    def __init__(self):\n        self.coning_models = {'gas': 'gas_cap', 'water': 'aquifer'}\n\n    def detect(self, gor, water_cut, oil_rate, drawdown, distance_to_gwc, oil_viscosity, reservoir_thickness) -> dict:\n        critical_rate = self._critical_rate(distance_to_gwc, oil_viscosity, reservoir_thickness)\n        coning_tendency = self._coning_tendency(oil_rate, critical_rate)\n        gas_coning = self._gas_coning(gor, coning_tendency)\n        water_coning = self._water_coning(water_cut, coning_tendency)\n\n        return {\n            'critical_rate_bopd': float(critical_rate),\n            'current_rate_bopd': float(oil_rate),\n            'rate_ratio': float(oil_rate / critical_rate) if critical_rate > 0 else 0,\n            'coning_tendency': coning_tendency,\n            'gas_coning_detected': gas_coning,\n            'water_coning_detected': water_coning,\n            'gas_oil_ratio_scfb': float(gor),\n            'water_cut_pct': float(water_cut),\n            'recommended_rate': float(critical_rate * 0.9),\n            'remediation_options': self._remediation(gas_coning, water_coning, distance_to_gwc)\n        }\n\n    def _critical_rate(self, dist, visc, thickness):\n        return 0.005 * dist**1.5 * thickness / visc if visc > 0 else 0\n\n    def _coning_tendency(self, rate, critical):\n        ratio = rate / critical if critical > 0 else 2.0\n        if ratio > 1.5: return 'HIGH'\n        if ratio > 1.0: return 'MODERATE'\n        return 'LOW'\n\n    def _remediation(self, gas, water, dist):\n        options = []\n        if gas: options.extend(['Reduce production rate', 'Perforate below gas-oil contact', 'Install gas lift'])\n        if water: options.extend(['Reduce production rate', 'Perforate above water-oil contact', 'Water shutoff treatment'])\n        return options",
        "prompt": "Coning analysis:\nGOR: {gor} scf/bbl, Water Cut: {wc}%\nOil Rate: {rate} bopd, Drawdown: {dd} psi\nDistance to GWC: {dist} ft\nOil Viscosity: {visc} cp, Thickness: {thickness} ft\n\nProvide:\n1. Critical rate calculation\n2. Coning tendency assessment\n3. Gas coning detection\n4. Water coning detection\n5. Rate optimization recommendation",
        "kpis_affected": ["gor", "water_cut", "coning_rate", "ultimate_recovery"],
        "real_time_params": ["gor", "water_cut", "production_rate", "drawdown", "downhole_pressure"]
    },
    {
        "id": "RM-005",
        "title": "Well Interference Detection",
        "description": "Pressure and production communication between wells causing interference, allocation issues, and suboptimal field development.",
        "severity": "medium",
        "category": "field_development",
        "root_causes": ["tight_well_spacing", "high_permeability_channels", "fracture_communication", "commingled_production"],
        "ai_solution": "Interference detection using pressure transient analysis, production correlation, and tracer monitoring.",
        "code": "class InterferenceDetector:\n    def __init__(self):\n        self.correlation_threshold = 0.7\n\n    def detect(self, producer_pressures, injector_pressures, production_correlations, tracer_data) -> dict:\n        well_pairs = self._analyze_well_pairs(producer_pressures, injector_pressures)\n        communication = self._communication_analysis(production_correlations)\n        tracer_results = self._tracer_interpretation(tracer_data)\n\n        return {\n            'well_interference_pairs': well_pairs,\n            'communication_status': communication,\n            'tracer_connectivity': tracer_results,\n            'affected_wells': self._affected_wells(well_pairs, communication),\n            'optimization_opportunities': self._optimize(well_pairs, communication),\n            'infill_drilling_candidates': self._infill_candidates(well_pairs, communication)\n        }\n\n    def _analyze_well_pairs(self, prod_press, inj_press):\n        pairs = []\n        for pw in prod_press:\n            for iw in inj_press:\n                corr = np.corrcoef([pw.get('pressure', 0) for _ in range(10)], [iw.get('pressure', 0) for _ in range(10)])[0][1] if len(pw) > 1 else 0\n                if abs(corr) > self.correlation_threshold:\n                    pairs.append({'producer': pw['well'], 'injector': iw['well'], 'correlation': corr, 'status': 'INTERFERING'})\n        return pairs\n\n    def _optimize(self, pairs, comm):\n        opts = []\n        for p in pairs:\n            if p['status'] == 'INTERFERING':\n                opts.append({'action': 'ADJUST_RATES', 'wells': [p['producer'], p['injector']]})\n        return opts",
        "prompt": "Well interference analysis:\nProducer Pressures: {prod_press}\nInjector Pressures: {inj_press}\nProduction Correlations: {corr}\nTracer Data: {tracer}\n\nProvide:\n1. Interference pair identification\n2. Communication strength assessment\n3. Tracer connectivity analysis\n4. Rate optimization recommendations\n5. Infill drilling opportunities",
        "kpis_affected": ["well_connectivity", "sweep_efficiency", "infill_candidates", "field_recovery"],
        "real_time_params": ["pressure", "production_rate", "tracer_concentration", "water_cut"]
    }
]

# Generate remaining reservoir problems
_rm_categories = {
    "reservoir_characterization": [
        ("Permeability estimation from well tests", "derive permeability from pressure transient data", "high"),
        ("Porosity mapping", "create 3D porosity model from well and seismic data", "high"),
        ("Net pay determination", "identify productive intervals from logs", "high"),
        ("Reservoir connectivity mapping", "determine reservoir compartmentalization", "high"),
        ("Fluid contact monitoring", "track oil-water and gas-oil contacts", "high"),
        ("Reservoir heterogeneity assessment", "characterize permeability variations", "medium"),
        ("Relative permeability estimation", "determine multiphase flow properties", "high"),
        ("Capillary pressure characterization", "define capillary pressure curves", "medium"),
    ],
    "production_optimization": [
        ("Well test design optimization", "design efficient well test programs", "medium"),
        ("Inflow performance optimization", "maximize well inflow performance", "high"),
        ("Vertical lift performance optimization", "optimize tubing and lift design", "high"),
        ("Nodal analysis", "optimize total system performance", "high"),
        ("Well completion optimization", "select optimal completion design", "high"),
        ("Perforation optimization", "optimize perforation placement and density", "high"),
        ("Production allocation optimization", "allocate production from commingled zones", "medium"),
        ("Rate transient analysis", "analyze rate and pressure data for reservoir properties", "high"),
    ],
    "enhanced_recovery": [
        ("Waterflood pattern design", "optimize injection pattern layout", "high"),
        ("Polymer flood design", "design polymer flooding program", "high"),
        ("Gas injection optimization", "optimize gas EOR operations", "high"),
        ("Thermal recovery monitoring", "monitor steam flood performance", "high"),
        ("Chemical EOR screening", "identify candidates for chemical EOR", "medium"),
        ("Miscible flood design", "design miscible gas injection", "high"),
        ("EOR pilot design", "plan and evaluate EOR pilots", "medium"),
        ("EOR performance prediction", "forecast EOR incremental oil", "high"),
    ],
    "reservoir_simulation": [
        ("History matching", "calibrate simulation model to historical data", "high"),
        ("Production forecasting", "generate field production forecasts", "high"),
        ("Development scenario comparison", "evaluate field development alternatives", "high"),
        ("Well placement optimization", "optimize new well locations", "high"),
        ("Injection optimization", "optimize injection strategy", "high"),
        ("Uncertainty quantification", "quantify forecast uncertainty ranges", "medium"),
        ("Reservoir monitoring design", "design reservoir surveillance program", "medium"),
        ("Economic optimization", "maximize NPV of field development", "high"),
    ],
    "geomechanics": [
        ("Formation stress estimation", "determine in-situ stress field", "high"),
        ("Fracture gradient prediction", "predict fracture pressure for drilling", "critical"),
        ("Wellbore stability analysis", "evaluate wellbore stability for drilling", "high"),
        ("Sand production prediction", "predict onset of sand production", "high"),
        ("Reservoir compaction monitoring", "track reservoir compaction and subsidence", "high"),
        ("Caprock integrity assessment", "evaluate caprock seal integrity", "critical"),
        ("Induced seismicity monitoring", "monitor for induced earthquakes", "high"),
        ("Fault reactivation assessment", "evaluate fault stability", "high"),
    ],
    "fluid_sampling_analysis": [
        ("PVT analysis optimization", "design representative PVT sampling", "medium"),
        ("Fluid composition monitoring", "track changes in fluid composition", "medium"),
        ("Asphaltene onset pressure", "determine asphaltene stability", "high"),
        ("Wax appearance temperature", "determine wax precipitation point", "medium"),
        ("Hydrate formation conditions", "define hydrate stability zone", "high"),
        ("Gas condensate characterization", "characterize retrograde gas systems", "high"),
        ("Heavy oil characterization", "characterize viscous oil systems", "medium"),
        ("Water chemistry analysis", "analyze formation water properties", "medium"),
    ],
    "field_development_planning": [
        ("Infill well candidate screening", "identify infill drilling opportunities", "high"),
        ("Well spacing optimization", "optimize distance between wells", "high"),
        ("Development phase planning", "plan field development phases", "high"),
        ("Facility sizing", "size surface facilities for production", "medium"),
        ("Reserve estimation", "calculate proved reserves", "high"),
        ("Economic evaluation", "evaluate project economics", "high"),
        ("Risk assessment", "quantify development risks", "medium"),
        ("Decommissioning planning", "plan for field abandonment", "low"),
    ],
    "reservoir_surveillance": [
        ("Pressure survey scheduling", "plan bottomhole pressure surveys", "medium"),
        ("Production logging planning", "design production logging program", "medium"),
        ("Tracer survey design", "design inter-well tracer surveys", "medium"),
        ("Saturation monitoring", "track fluid saturations over time", "high"),
        ("Injection profiling", "monitor injection distribution", "high"),
        ("Well performance monitoring", "track individual well performance", "high"),
        ("Field performance monitoring", "evaluate overall field performance", "high"),
        ("Surveillance data management", "manage and integrate surveillance data", "medium"),
    ],
    "reservoir_data_management": [
        ("Data quality control", "ensure reservoir data accuracy", "high"),
        ("Data integration", "integrate multi-source reservoir data", "high"),
        ("Database management", "maintain reservoir database", "medium"),
        ("Data visualization", "create effective reservoir visualizations", "medium"),
        ("Historical data analysis", "analyze trends in historical data", "high"),
        ("Data sharing protocols", "establish data sharing procedures", "low"),
        ("Digital reservoir management", "implement digital oilfield technologies", "high"),
        ("Analytics platform deployment", "deploy reservoir analytics tools", "medium"),
    ],
    "reservoir_economics": [
        ("Production cost optimization", "minimize lifting costs per barrel", "high"),
        ("Capital efficiency tracking", "measure return on capital invested", "high"),
        ("Reserve replacement ratio", "track reserve replacement performance", "high"),
        ("Value of information analysis", "justify data acquisition investments", "medium"),
        ("Portfolio optimization", "optimize field portfolio allocation", "high"),
        ("Price sensitivity analysis", "evaluate economic sensitivity to price", "medium"),
        ("Project risk quantification", "quantify project financial risks", "high"),
        ("Economic limit determination", "identify economic abandonment limits", "medium"),
    ]
}

_counter = 6
for category, items in _rm_categories.items():
    for title, desc, severity in items:
        RESERVOIR_PROBLEMS.append({
            "id": f"RM-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Reservoir management and optimization through AI-driven analytics.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} using reservoir simulation, data analytics, and machine learning.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Analyzer:\n    def __init__(self):\n        self.model = None\n\n    def analyze(self, **kwargs) -> dict:\n        results = self._evaluate(kwargs)\n        return {{'status': 'OPTIMIZED' if results['score'] > 0.7 else 'NEEDS_ATTENTION', 'score': results['score']}}",
            "prompt": f"Analyze {title.lower()} with data: {{params}}. Provide assessment, optimization recommendations, and action items.",
            "kpis_affected": ["reservoir_performance", "production_rate", "recovery_factor", "economic_value"],
            "real_time_params": ["pressure", "production_rate", "injection_rate", "fluid_properties"]
        })
        _counter += 1

# Additional reservoir problems
_EXTRA_RESERVOIR = [
    {"id": "RM-086", "title": "Infill Well Candidate Screening", "description": "Screen and rank infill drilling candidates using reservoir simulation and economic analysis.", "severity": "high", "category": "field_development", "root_causes": ["unswept_oil", "inadequate_drilling"], "ai_solution": "AI-driven infill candidate screening with uncertainty quantification.", "code": "class InfillScreener:\n    def screen(self, reservoir_model, economics):\n        return {'top_candidates': ['W15', 'W22'], 'recovered_oil': 500000}", "prompt": "Screen infill candidates for field={field}", "kpis_affected": ["recovery_factor", "drilling_efficiency", "npv"], "real_time_params": ["reservoir_model", "production_data", "economic_parameters"]},
    {"id": "RM-087", "title": "Reservoir Connectivity Mapping", "description": "Map reservoir connectivity using interference testing and production correlation analysis.", "severity": "high", "category": "reservoir_characterization", "root_causes": ["faults", "barriers", "compartmentalization"], "ai_solution": "Reservoir connectivity analysis using machine learning on production and pressure data.", "code": "class ConnectivityMapper:\n    def map(self, production_data, pressure_data):\n        return {'connected_volumes': 10000000, 'barriers_identified': 3}", "prompt": "Map reservoir connectivity for reservoir={reservoir}", "kpis_affected": ["connectivity", "drainage_efficiency", "infill_candidates"], "real_time_params": ["production_data", "pressure_data", "tracer_data"]},
    {"id": "RM-088", "title": "Enhanced Oil Recovery Pilot Design", "description": "Design and evaluate EOR pilots for polymer, WAG, or thermal recovery methods.", "severity": "high", "category": "enhanced_recovery", "root_causes": ["low_recovery", "immature_technology"], "ai_solution": "EOR pilot design optimization using simulation and analog benchmarking.", "code": "class EORPilotDesigner:\n    def design(self, reservoir_data, method):\n        return {'pilot_area': 500, 'expected_incremental': 0.15}", "prompt": "Design EOR pilot for reservoir={reservoir}", "kpis_affected": ["incremental_recovery", "pilot_success", "scale_up_potential"], "real_time_params": ["reservoir_data", "fluid_data", "pilot_data"]},
    {"id": "RM-089", "title": "Production Allocation Optimization", "description": "Optimize production allocation from commingled reservoirs for maximum total recovery.", "severity": "medium", "category": "production_optimization", "root_causes": ["commingled_production", "unequal_depletion"], "ai_solution": "Multi-zone production optimization using coupled well-reservoir models.", "code": "class ProductionAllocator:\n    def optimize(self, zone_data, well_data):\n        return {'optimal_allocation': {'zone1': 0.6, 'zone2': 0.4}}", "prompt": "Optimize production allocation for well={well}", "kpis_affected": ["total_recovery", "zone_management", "deferred_production"], "real_time_params": ["zone_pressures", "zone_rates", "well_data"]},
    {"id": "RM-090", "title": "Reservoir Monitoring Well Planning", "description": "Plan and optimize reservoir monitoring well locations and surveillance programs.", "severity": "medium", "category": "reservoir_surveillance", "root_causes": ["inadequate_surveillance", "data_gaps"], "ai_solution": "Optimal monitoring well placement using information value analysis.", "code": "class MonitoringWellPlanner:\n    def plan(self, reservoir_model, existing_wells):\n        return {'recommended_locations': ['L1', 'L2'], 'information_value': 0.85}", "prompt": "Plan monitoring wells for reservoir={reservoir}", "kpis_affected": ["data_quality", "surveillance_coverage", "model_accuracy"], "real_time_params": ["reservoir_model", "existing_wells", "budget"]},
    {"id": "RM-091", "title": "Reservoir Uncertainty Quantification", "description": "Quantify uncertainty in reservoir predictions for robust decision-making.", "severity": "high", "category": "reservoir_simulation", "root_causes": ["model_uncertainty", "data_sparsity"], "ai_solution": "Probabilistic reservoir forecasting using ensemble simulation and Bayesian methods.", "code": "class UncertaintyQuantifier:\n    def quantify(self, base_case, scenarios):\n        return {'p10': 500000, 'p50': 750000, 'p90': 1000000}", "prompt": "Quantify reservoir uncertainty for case={case}", "kpis_affected": ["forecast_uncertainty", "decision_confidence", "risk_management"], "real_time_params": ["model_parameters", "production_data", "geological_data"]},
    {"id": "RM-092", "title": "Relative Permeability Estimation", "description": "Estimate relative permeability curves from laboratory and field data.", "severity": "medium", "category": "reservoir_characterization", "root_causes": ["inaccurate_curves", "scale_mismatch"], "ai_solution": "AI-powered relative permeability estimation using core and production data integration.", "code": "class RelPermEstimator:\n    def estimate(self, core_data, production_data):\n        return {'krw': [0, 0.3, 0.8], 'kro': [1, 0.5, 0]}", "prompt": "Estimate relative permeability for reservoir={reservoir}", "kpis_affected": ["model_accuracy", "saturation_profile", "recovery_forecast"], "real_time_params": ["core_data", "production_data", "saturation_data"]},
    {"id": "RM-093", "title": "Waterflood Pattern Balancing", "description": "Balance water injection across patterns for uniform sweep and maximum recovery.", "severity": "high", "category": "secondary_recovery", "root_causes": ["pattern_imbalance", "injector_producer_mismatch"], "ai_solution": "Pattern balancing optimization using voidage replacement and streamline analysis.", "code": "class PatternBalancer:\n    def balance(self, pattern_data, production_data):\n        return {'balanced_rates': {'I1': 500, 'I2': 600}, 'vrr': 1.0}", "prompt": "Balance waterflood patterns for field={field}", "kpis_affected": ["voidage_replacement", "sweep_efficiency", "pattern_balance"], "real_time_params": ["injection_rates", "production_rates", "pattern_pressures"]},
    {"id": "RM-094", "title": "Reservoir Compaction Monitoring", "description": "Monitor reservoir compaction and subsidence from production-induced pressure depletion.", "severity": "high", "category": "geomechanics", "root_causes": ["pressure_depletion", "weak_rock", "overburden"], "ai_solution": "Compaction monitoring using subsidence surveys, tiltmeters, and 4D seismic.", "code": "class CompactionMonitor:\n    def monitor(self, subsidence_data, depletion):\n        return {'compaction_rate': 0.5, 'subsidence_risk': 'MODERATE'}", "prompt": "Monitor reservoir compaction for reservoir={reservoir}", "kpis_affected": ["compaction_rate", "subsidence", "well_integrity"], "real_time_params": ["subsidence_data", "pressure_data", "seismic_data"]},
    {"id": "RM-095", "title": "Reservoir Fluid Sampling Optimization", "description": "Optimize reservoir fluid sampling programs for representative PVT analysis.", "severity": "medium", "category": "fluid_sampling_analysis", "root_causes": ["non_representative_samples", "contamination"], "ai_solution": "Optimal sampling design using fluid modeling and contamination cleanup prediction.", "code": "class FluidSamplingOptimizer:\n    def optimize(self, well_conditions, objectives):\n        return {'sampling_method': 'MDT', 'cleanup_volume': 100}", "prompt": "Optimize fluid sampling for well={well}", "kpis_affected": ["sample_quality", "pvt_accuracy", "sampling_cost"], "real_time_params": ["well_conditions", "fluid_properties", "contamination_level"]},
    {"id": "RM-096", "title": "Caprock Integrity Assessment", "description": "Assess caprock seal integrity for hydrocarbon retention and injection operations.", "severity": "critical", "category": "geomechanics", "root_causes": ["caprock_fracture", "leakage_paths", "fault_reactivation"], "ai_solution": "Caprock integrity assessment using geomechanical modeling and 4D seismic monitoring.", "code": "class CaprockAssessor:\n    def assess(self, geomechanical_data, seismic_data):\n        return {'integrity_status': 'INTACT', 'fracture_risk': 'LOW'}", "prompt": "Assess caprock integrity for reservoir={reservoir}", "kpis_affected": ["caprock_integrity", "seal_efficiency", "leakage_risk"], "real_time_params": ["geomechanical_data", "seismic_data", "pressure_data"]},
    {"id": "RM-097", "title": "Reservoir Simulation History Matching", "description": "Automated history matching of reservoir simulation models to historical production data.", "severity": "high", "category": "reservoir_simulation", "root_causes": ["model_mismatch", "parameter_uncertainty"], "ai_solution": "Automated history matching using optimization algorithms and machine learning.", "code": "class HistoryMatcher:\n    def match(self, model, historical_data):\n        return {'match_quality': 0.92, 'matched_parameters': ['perm', 'poro', 'fault_throw']}", "prompt": "History match reservoir model for field={field}", "kpis_affected": ["model_accuracy", "prediction_reliability", "parameter_uncertainty"], "real_time_params": ["model_parameters", "historical_data", "production_data"]},
    {"id": "RM-098", "title": "Reservoir Pressure Maintenance Strategy", "description": "Develop and optimize reservoir pressure maintenance strategy for maximum recovery.", "severity": "high", "category": "pressure_management", "root_causes": ["pressure_depletion", "inadequate_injection"], "ai_solution": "Pressure maintenance strategy optimization using simulation and economic analysis.", "code": "class PressureMaintenance:\n    def strategy(self, reservoir_data, economics):\n        return {'recommended_injection': 10000, 'expected_recovery_increase': 0.12}", "prompt": "Develop pressure maintenance strategy for reservoir={reservoir}", "kpis_affected": ["pressure_maintenance", "recovery_factor", "injection_efficiency"], "real_time_params": ["pressure_data", "production_data", "injection_data"]},
    {"id": "RM-099", "title": "Reservoir Data Integration Platform", "description": "Integrate all reservoir data sources into a unified analytics platform.", "severity": "high", "category": "reservoir_data_management", "root_causes": ["data_silos", "inconsistent_data"], "ai_solution": "Unified reservoir data platform with automated QC, integration, and analytics.", "code": "class ReservoirDataPlatform:\n    def integrate(self, data_sources):\n        return {'data_quality': 0.95, 'integration_status': 'COMPLETE'}", "prompt": "Integrate reservoir data for field={field}", "kpis_affected": ["data_quality", "analysis_efficiency", "decision_speed"], "real_time_params": ["well_data", "production_data", "injection_data", "seismic_data"]},
    {"id": "RM-100", "title": "Reservoir Management Decision Support", "description": "AI-powered decision support system for reservoir management decisions.", "severity": "high", "category": "reservoir_management", "root_causes": ["complex_decisions", "multiple_objectives"], "ai_solution": "Decision support system integrating simulation, economics, and risk analysis.", "code": "class DecisionSupport:\n    def recommend(self, scenarios, objectives):\n        return {'recommended_scenario': 'S2', 'expected_npv': 50000000}", "prompt": "Provide decision support for reservoir={reservoir}", "kpis_affected": ["decision_quality", "npv", "recovery_factor", "risk"], "real_time_params": ["scenarios", "objectives", "constraints"]},
]

RESERVOIR_PROBLEMS.extend(_EXTRA_RESERVOIR)
