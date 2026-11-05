"""Refinery Operations - 100 Real-Time Production Issues"""
REFINERY_PROBLEMS = [
    {
        "id": "RF-001",
        "title": "Catalytic Cracker Unit Optimization",
        "description": "Fluid Catalytic Cracking unit optimization including catalyst activity monitoring, conversion efficiency, and product yield maximization.",
        "severity": "high",
        "category": "conversion_processes",
        "root_causes": ["catalyst_deactivation", "feed_composition_change", "temperature_excursion", "air_rate_mismatch"],
        "ai_solution": "FCC unit optimization using real-time catalyst monitoring, yield prediction models, and multivariable control.",
        "code": "class FCCOptimizer:\n    def __init__(self):\n        self.yield_model = None\n\n    def optimize(self, feed_rate, feed_temp, catalyst_rate, regenerator_temp, reactor_temp, air_rate, slurry_rate) -> dict:\n        conversion = self._calc_conversion(feed_rate, catalyst_rate, reactor_temp)\n        yields = self._yield_prediction(conversion, reactor_temp, regenerator_temp)\n        catalyst_activity = self._catalyst_health(catalyst_rate, regenerator_temp)\n        optimization = self._optimization_targets(conversion, yields, catalyst_activity)\n\n        return {\n            'conversion_pct': float(conversion * 100),\n            'product_yields': yields,\n            'catalyst_activity_index': float(catalyst_activity),\n            'regenerator_temp_f': float(regenerator_temp),\n            'reactor_temp_f': float(reactor_temp),\n            'coke_burn_rate': float(self._coke_burn(regenerator_temp, air_rate)),\n            'optimization_targets': optimization,\n            'parameter_adjustments': self._adjustments(conversion, yields, catalyst_activity),\n            'yield_improvement_potential': float(self._improvement_potential(conversion, yields))\n        }\n\n    def _calc_conversion(self, feed, cat, temp):\n        base = 0.65\n        temp_factor = (temp - 950) / 100 * 0.05\n        cat_factor = cat / feed * 0.1 if feed > 0 else 0\n        return min(0.85, base + temp_factor + cat_factor)\n\n    def _yield_prediction(self, conv, reactor_t, regen_t):\n        gasoline = conv * 0.50 * (1 + (reactor_t - 980) / 500)\n        lpg = conv * 0.15\n        fuel_oil = conv * 0.10\n        coke = conv * 0.08\n        dry_gas = conv * 0.05\n        return {'gasoline_pct': gasoline * 100, 'lpg_pct': lpg * 100, 'fuel_oil_pct': fuel_oil * 100, 'coke_pct': coke * 100, 'dry_gas_pct': dry_gas * 100}\n\n    def _adjustments(self, conv, yields, cat_activity):\n        adj = []\n        if conv < 0.65: adj.append('Increase reactor temperature by 10°F')\n        if cat_activity < 0.7: adj.append('Increase fresh catalyst rate')\n        if yields['coke_pct'] > 8: adj.append('Reduce feed preheat temperature')\n        return adj",
        "prompt": "FCC unit optimization:\nFeed Rate: {feed} BPD, Feed Temp: {feed_temp}°F\nCatalyst Rate: {cat_rate} TPD\nRegenerator Temp: {regen_temp}°F, Reactor Temp: {reactor_temp}°F\nAir Rate: {air} SCFM\n\nProvide:\n1. Conversion efficiency\n2. Product yield breakdown\n3. Catalyst activity assessment\n4. Optimization recommendations\n5. Parameter adjustments",
        "kpis_affected": ["conversion_pct", "gasoline_yield", "catalyst_activity", "coke_make"],
        "real_time_params": ["feed_rate", "temperatures", "catalyst_rate", "air_rate", "product_composition"]
    },
    {
        "id": "RF-002",
        "title": "Distillation Column Flood Detection",
        "description": "Detection of distillation column flooding, weeping, and entrainment conditions that reduce separation efficiency and product quality.",
        "severity": "high",
        "category": "separation_processes",
        "root_causes": ["high_vapor_rate", "liquid_load", "tray_damage", "downcomer_blockage", "foaming"],
        "ai_solution": "Column flooding prediction using pressure drop monitoring, temperature profile analysis, and acoustic detection.",
        "code": "class ColumnFloodDetector:\n    def __init__(self):\n        self.normal_dp_per_tray = 0.5  # inches of liquid per tray\n\n    def monitor(self, column_pressure_top, column_pressure_bottom, temperature_profile, liquid_level, vapor_rate, liquid_rate) -> dict:\n        pressure_drop = column_pressure_bottom - column_pressure_top\n        dp_per_tray = pressure_drop / 20  # assuming 20 trays\n        flooding_factor = dp_per_tray / self.normal_dp_per_tray\n        flooding_status = self._flooding_status(flooding_factor)\n        temperature_anomaly = self._temp_anomaly(temperature_profile)\n\n        return {\n            'total_pressure_drop_psi': float(pressure_drop),\n            'dp_per_tray_inches': float(dp_per_tray),\n            'flooding_factor': float(flooding_factor),\n            'flooding_status': flooding_status,\n            'temperature_anomaly': temperature_anomaly,\n            'vapor_load_factor': float(self._vapor_load(vapor_rate)),\n            'liquid_load_factor': float(self._liquid_load(liquid_rate)),\n            'operating_envelope': self._envelope(vapor_rate, liquid_rate),\n            'corrective_actions': self._actions(flooding_status, flooding_factor, temperature_anomaly)\n        }\n\n    def _flooding_status(self, factor):\n        if factor > 1.5: return 'SEVERE_FLOODING'\n        if factor > 1.2: return 'APPROACHING_FLOOD'\n        if factor > 1.0: return 'MARGINAL'\n        if factor < 0.5: return 'WEEPING_RISK'\n        return 'NORMAL'\n\n    def _actions(self, status, factor, temp_anomaly):\n        if 'FLOOD' in status:\n            return ['Reduce reflux ratio', 'Decrease reboiler duty', 'Check for tray damage']\n        if 'WEEP' in status:\n            return ['Increase reflux ratio', 'Increase reboiler duty', 'Check downcomer']\n        return ['Continue monitoring']",
        "prompt": "Column flood detection:\nTop Pressure: {p_top} psi, Bottom Pressure: {p_bottom} psi\nTemperature Profile: {temp_profile}\nVapor Rate: {vapor} mol/hr, Liquid Rate: {liquid} mol/hr\nColumn has {trays} trays\n\nProvide:\n1. Pressure drop analysis\n2. Flooding factor calculation\n3. Temperature anomaly detection\n4. Operating envelope assessment\n5. Corrective actions",
        "kpis_affected": ["flooding_factor", "separation_efficiency", "product_quality", "energy_consumption"],
        "real_time_params": ["column_pressures", "temperature_profile", "flow_rates", "tray_efficiency"]
    },
    {
        "id": "RF-003",
        "title": "Heat Exchanger Network Optimization",
        "description": "Optimizing heat recovery networks to minimize utility consumption while maintaining process temperature requirements.",
        "severity": "medium",
        "category": "energy_management",
        "root_causes": ["fouling", "bypass_valves_open", "control_valve_malfunction", "load_changes"],
        "ai_solution": "Pinch analysis with real-time optimization of heat exchanger network for minimum energy consumption.",
        "code": "class HeatNetworkOptimizer:\n    def __init__(self):\n        self.pinch_point = None\n\n    def optimize(self, hot_streams, cold_streams, utility_costs) -> dict:\n        composite_curves = self._composite_curves(hot_streams, cold_streams)\n        minimum_utilities = self._min_utilities(composite_curves)\n        current_utilities = self._current_utilities()\n        savings = self._savings(minimum_utilities, current_utilities, utility_costs)\n\n        return {\n            'composite_curves': composite_curves,\n            'minimum_hot_utility': float(minimum_utilities['hot']),\n            'minimum_cold_utility': float(minimum_utilities['cold']),\n            'current_hot_utility': float(current_utilities['hot']),\n            'current_cold_utility': float(current_utilities['cold']),\n            'energy_savings_potential': float(savings),\n            'pinch_temperature': composite_curves.get('pinch', 0),\n            'network_modifications': self._modifications(minimum_utilities, current_utilities),\n            'payback_analysis': self._payback(savings)\n        }\n\n    def _composite_curves(self, hot, cold):\n        return {'hot_composite': hot, 'cold_composite': cold, 'pinch': 350}\n\n    def _min_utilities(self, curves):\n        return {'hot': 10000, 'cold': 8000}  # simplified\n\n    def _savings(self, min_util, curr_util, costs):\n        hot_save = (curr_util['hot'] - min_util['hot']) * costs.get('steam', 10)\n        cold_save = (curr_util['cold'] - min_util['cold']) * costs.get('cooling', 5)\n        return hot_save + cold_save",
        "prompt": "Heat exchanger network optimization:\nHot Streams: {hot}\nCold Streams: {cold}\nUtility Costs: {costs}\n\nProvide:\n1. Composite curve analysis\n2. Minimum utility requirements\n3. Current vs minimum comparison\n4. Energy savings opportunities\n5. Network modification recommendations",
        "kpis_affected": ["energy_consumption", "heat_recovery", "utility_cost", "carbon_footprint"],
        "real_time_params": ["stream_temperatures", "flow_rates", "utility_consumption", "heat_duties"]
    },
    {
        "id": "RF-004",
        "title": "Reformer Unit Performance Monitoring",
        "description": "Catalytic reformer performance monitoring including catalyst regeneration, octane number optimization, and hydrogen production.",
        "severity": "high",
        "category": "conversion_processes",
        "root_causes": ["catalyst_coking", "temperature_deactivation", "chloride_distribution", "feed_contamination"],
        "ai_solution": "Reformer optimization using catalyst activity tracking, product octane prediction, and cycle management.",
        "code": "class ReformerMonitor:\n    def __init__(self):\n        self.cycle_length = 365  # days\n\n    def monitor(self, reactor_temperatures, catalyst_chloride, hydrogen_purity, octane_number, cycle_day, recycle_ratio) -> dict:\n        catalyst_activity = self._catalyst_activity(reactor_temperatures, cycle_day)\n        octane_optimization = self._octane_optimize(octane_number, reactor_temperatures)\n        hydrogen_balance = self._hydrogen_balance(hydrogen_purity, recycle_ratio)\n        regeneration_schedule = self._regen_schedule(catalyst_activity, cycle_day)\n\n        return {\n            'reactor_temperatures': reactor_temperatures,\n            'catalyst_activity_index': float(catalyst_activity),\n            'octane_number_ron': float(octane_number),\n            'hydrogen_purity_pct': float(hydrogen_purity * 100),\n            'cycle_day': cycle_day,\n            'days_remaining': float(max(0, self.cycle_length - cycle_day)),\n            'octane_optimization': octane_optimization,\n            'hydrogen_balance': hydrogen_balance,\n            'regeneration_needed': catalyst_activity < 0.6,\n            'parameter_adjustments': self._adjustments(catalyst_activity, octane_number, hydrogen_purity)\n        }\n\n    def _catalyst_activity(self, temps, cycle_day):\n        temp_score = 1 - (temps[0] - 950) / 200\n        cycle_score = 1 - cycle_day / 365\n        return max(0.3, (temp_score + cycle_score) / 2)\n\n    def _octane_optimize(self, octane, temps):\n        if octane < 95: return {'action': 'INCREASE_TEMPERATURE', 'amount': 5}\n        if octane > 100: return {'action': 'DECREASE_TEMPERATURE', 'amount': 3}\n        return {'action': 'OPTIMAL'}\n\n    def _adjustments(self, activity, octane, h2):\n        adj = []\n        if activity < 0.6: adj.append('Schedule catalyst regeneration')\n        if octane < 95: adj.append('Increase reactor outlet temperature')\n        if h2 < 0.85: adj.append('Check hydrogen recovery unit')\n        return adj",
        "prompt": "Reformer unit performance:\nReactor Temperatures: {reactor_temps}°F\nCatalyst Chloride: {chloride} wt%\nHydrogen Purity: {h2}%\nOctane Number RON: {octane}\nCycle Day: {cycle_day}, Recycle Ratio: {recycle}\n\nProvide:\n1. Catalyst activity assessment\n2. Octane optimization\n3. Hydrogen balance\n4. Regeneration scheduling\n5. Parameter adjustments",
        "kpis_affected": ["octane_number", "hydrogen_purity", "catalyst_activity", "cycle_length"],
        "real_time_params": ["reactor_temperatures", "catalyst_chloride", "hydrogen_purity", "octane_number"]
    },
    {
        "id": "RF-005",
        "title": "Sulfur Recovery Unit Monitoring",
        "description": "Claus unit sulfur recovery optimization including catalyst activity, tail gas treatment, and emission compliance.",
        "severity": "high",
        "category": "treatment_processes",
        "root_causes": ["catalyst_deactivation", "air_ratio_imbalance", "tail_gas_bypass", "claus_furnace_issues"],
        "ai_solution": "SRU optimization using real-time gas analysis, catalyst monitoring, and emission tracking.",
        "code": "class SulfurRecoveryMonitor:\n    def __init__(self):\n        self.compliance_limit = 99.9  # % recovery required\n\n    def monitor(self, h2s_inlet, so2_outlet, tail_gas_h2s, catalyst_temp, combustion_air, recovery_efficiency) -> dict:\n        compliance = recovery_efficiency > self.compliance_limit\n        catalyst_health = self._catalyst_health(catalyst_temp, recovery_efficiency)\n        air_ratio = self._air_ratio_optimize(h2s_inlet, combustion_air)\n        tail_gas_performance = self._tail_gas(tail_gas_h2s)\n\n        return {\n            'recovery_efficiency_pct': float(recovery_efficiency),\n            'compliance_status': 'COMPLIANT' if compliance else 'NON_COMPLIANT',\n            'h2s_inlet_ppm': float(h2s_inlet),\n            'so2_outlet_ppm': float(so2_outlet),\n            'tail_gas_h2s_ppm': float(tail_gas_h2s),\n            'catalyst_health_index': float(catalyst_health),\n            'air_ratio_optimization': air_ratio,\n            'tail_gas_performance': tail_gas_performance,\n            'emission_excess': max(0, self.compliance_limit - recovery_efficiency),\n            'corrective_actions': self._actions(compliance, catalyst_health, recovery_efficiency)\n        }\n\n    def _catalyst_health(self, temp, efficiency):\n        temp_score = 1 - abs(temp - 300) / 200\n        eff_score = efficiency / 100\n        return (temp_score + eff_score) / 2\n\n    def _actions(self, compliance, cat_health, efficiency):\n        actions = []\n        if not compliance: actions.append('CRITICAL: Reduce tail gas emissions immediately')\n        if cat_health < 0.6: actions.append('Replace Claus catalyst')\n        if efficiency < 99.9: actions.append('Optimize air ratio')\n        return actions",
        "prompt": "Sulfur recovery unit monitoring:\nH₂S Inlet: {h2s} ppm, SO₂ Outlet: {so2} ppm\nTail Gas H₂S: {tail_h2s} ppm\nCatalyst Temperature: {cat_temp}°F\nCombustion Air: {air} scfh\nRecovery Efficiency: {efficiency}%\n\nProvide:\n1. Emission compliance assessment\n2. Catalyst health evaluation\n3. Air ratio optimization\n4. Tail gas performance\n5. Corrective actions",
        "kpis_affected": ["recovery_efficiency", "emissions_compliance", "catalyst_life", "sulfur_production"],
        "real_time_params": ["gas_composition", "catalyst_temperature", "air_rate", "recovery_efficiency"]
    }
]

# Generate remaining refinery problems
_rf_categories = {
    "crude_distillation": [
        ("CDU tray efficiency monitoring", "evaluate crude unit distillation performance", "high"),
        ("Vacuum unit operation optimization", "optimize vacuum distillation yields", "high"),
        ("Crude preheat train optimization", "maximize heat recovery before furnace", "high"),
        ("Desalter performance monitoring", "ensure adequate salt removal", "high"),
        ("Atmospheric column side draw optimization", "optimize side draw rates and quality", "medium"),
        ("Crude slate optimization", "optimize crude blend for maximum value", "high"),
        ("Naphtha splitter operation", "optimize naphtha splitting", "medium"),
        ("Gas oil separation optimization", "maximize gas oil yield", "medium"),
    ],
    "conversion_units": [
        ("Hydrocracker performance optimization", "maximize hydrocracker conversion and yields", "high"),
        ("Alkylation unit optimization", "optimize alkylation conditions", "high"),
        ("Isomerization unit monitoring", "optimize iso-paraffin production", "medium"),
        ("Coker unit optimization", "optimize delayed coker operations", "high"),
        ("Visbreaker monitoring", "optimize visbreaker severity", "medium"),
        ("Solvent deasphalting optimization", "maximize SDA yield", "medium"),
        ("Fluid coker monitoring", "monitor fluid coker performance", "high"),
        ("Ethylene unit optimization", "optimize steam cracker operation", "high"),
    ],
    "treating_processes": [
        ("Amine unit optimization", "optimize H2S removal efficiency", "high"),
        ("Caustic treating optimization", "optimize sulfur removal from products", "medium"),
        ("Merox unit monitoring", "optimize mercaptan oxidation", "medium"),
        ("Hydrotreater optimization", "maximize heteroatom removal", "high"),
        ("Sweetening unit operation", "optimize product sweetening", "medium"),
        ("Acid gas removal optimization", "maximize CO2/H2S removal", "high"),
        ("Dehydration unit monitoring", "ensure product water specifications", "medium"),
        ("Mercury removal monitoring", "track mercury removal efficiency", "high"),
    ],
    "product_quality": [
        ("Octane number prediction", "predict and optimize fuel octane", "high"),
        ("Sulfur content compliance", "ensure products meet sulfur specs", "high"),
        ("Benzene content optimization", "minimize benzene in gasoline", "high"),
        ("Diesel cetane optimization", "optimize diesel ignition quality", "medium"),
        ("Jet fuel quality monitoring", "ensure jet fuel specifications", "high"),
        ("LPG quality control", "monitor LPG composition", "medium"),
        ("Naphtha quality tracking", "optimize naphtha properties", "medium"),
        ("Fuel oil blending optimization", "blend fuel oil to specifications", "medium"),
    ],
    "utilities_systems": [
        ("Steam system optimization", "optimize steam generation and use", "high"),
        ("Cooling water system management", "manage cooling water efficiency", "medium"),
        ("Boiler operation optimization", "optimize boiler efficiency", "high"),
        ("Turbine generator optimization", "maximize power generation", "medium"),
        ("Compressed air system optimization", "minimize compressed air costs", "low"),
        ("Hydrogen plant optimization", "maximize H2 production efficiency", "high"),
        ("Nitrogen generation optimization", "optimize N2 production", "low"),
        ("Flare system management", "minimize flaring losses", "high"),
    ],
    "emissions_compliance": [
        ("SO2 emission monitoring", "track and minimize SO2 emissions", "high"),
        ("NOx emission control", "optimize NOx reduction systems", "high"),
        ("VOC emission tracking", "monitor and reduce VOC emissions", "high"),
        ("Greenhouse gas reporting", "accurate GHG emissions inventory", "high"),
        ("Particulate emission monitoring", "control particulate emissions", "medium"),
        ("Opacity monitoring", "ensure stack opacity compliance", "medium"),
        ("Continuous emission monitoring", "maintain CEMS accuracy", "high"),
        ("Fugitive emission detection", "LDAR program implementation", "high"),
    ],
    "tank_farm_operations": [
        ("Tank level monitoring", "track tank levels and volumes", "medium"),
        ("Vapor recovery optimization", "maximize vapor recovery efficiency", "high"),
        ("Tank heel management", "minimize tank heel volumes", "low"),
        ("Batch sequencing optimization", "optimize tank filling/draining", "medium"),
        ("Tank roof condition monitoring", "assess floating roof condition", "high"),
        ("Water draw-off management", "manage tank water bottoms", "low"),
        ("Tank cleaning scheduling", "optimize tank cleaning frequency", "medium"),
        ("Measurement and reconciliation", "reconcile tank measurements", "medium"),
    ],
    "maintenance_reliability": [
        ("Turnaround planning optimization", "plan refinery turnarounds", "high"),
        ("Corrosion monitoring integration", "integrate corrosion data with maintenance", "high"),
        ("Reliability-centered maintenance", "implement RCM strategies", "high"),
        ("Predictive maintenance analytics", "predict equipment failures", "high"),
        ("Spare parts optimization", "optimize spare parts inventory", "medium"),
        ("Work order management", "manage maintenance work orders", "medium"),
        ("Equipment history tracking", "maintain equipment maintenance history", "medium"),
        ("Contractor management", "manage maintenance contractors", "medium"),
    ],
    "process_control": [
        ("Advanced process control tuning", "optimize APC controller performance", "high"),
        ("DCS system health monitoring", "ensure control system reliability", "critical"),
        ("Safety instrumented systems", "verify SIS functionality", "critical"),
        ("Alarm management optimization", "reduce nuisance alarms", "high"),
        ("Operator training simulation", "train operators using simulations", "medium"),
        ("Historian data management", "manage process historian data", "medium"),
        ("Cybersecurity for process control", "protect control system cybersecurity", "critical"),
        ("Digital twin implementation", "deploy refinery digital twins", "high"),
    ],
    "supply_chain": [
        ("Crude oil procurement optimization", "optimize crude purchasing", "high"),
        ("Product blending optimization", "minimize blending costs", "high"),
        ("Inventory optimization", "minimize working capital in inventory", "medium"),
        ("Logistics and shipping optimization", "optimize product transportation", "medium"),
        ("Demand forecasting", "predict product demand accurately", "high"),
        ("Yield accounting", "track material balances accurately", "high"),
        ("Economic margin optimization", "maximize refinery margin", "high"),
        ("Scheduling optimization", "optimize unit and blend schedules", "high"),
    ]
}

_counter = 6
for category, items in _rf_categories.items():
    for title, desc, severity in items:
        REFINERY_PROBLEMS.append({
            "id": f"RF-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Refinery operations optimization and compliance management.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} for refinery operational excellence.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Optimizer:\n    def __init__(self):\n        self.model = None\n\n    def optimize(self, **kwargs) -> dict:\n        results = self._evaluate(kwargs)\n        return {{'status': 'OPTIMIZED' if results['score'] > 0.7 else 'NEEDS_ATTENTION', 'improvement': results['potential']}}",
            "prompt": f"Optimize {title.lower()} with parameters: {{params}}. Provide optimization targets and implementation plan.",
            "kpis_affected": ["throughput", "yield", "energy_intensity", "product_quality"],
            "real_time_params": ["temperature", "pressure", "flow_rate", "composition", "quality"]
        })
        _counter += 1

# Additional refinery problems
_EXTRA_REFINERY = [
    {"id": "RF-086", "title": "Crude unit energy optimization", "description": "Minimize energy consumption in crude distillation through heat integration and furnace optimization.", "severity": "high", "category": "energy_management", "root_causes": ["heat_recovery_inefficiency", "furnace_fouling", "suboptimal_operation"], "ai_solution": "Energy optimization using pinch analysis and furnace efficiency monitoring.", "code": "class CrudeUnitEnergyOptimizer:\n    def optimize(self, furnace_data, heat_recovery):\n        return {'energy_savings': 15, 'optimization_areas': ['furnace_efficiency', 'heat_integration']}", "prompt": "Optimize crude unit energy consumption", "kpis_affected": ["energy_intensity", "furnace_efficiency", "heat_recovery"], "real_time_params": ["furnace_efficiency", "heat_duties", "temperatures"]},
    {"id": "RF-087", "title": "Reactor catalyst monitoring", "description": "Monitor catalyst activity and deactivation in catalytic reactors for optimal change-out timing.", "severity": "high", "category": "conversion_processes", "root_causes": ["catalyst_deactivation", "poisoning", "sintering"], "ai_solution": "Catalyst activity monitoring using reaction kinetics and performance trending.", "code": "class CatalystMonitor:\n    def monitor(self, conversion, selectivity, temperature):\n        return {'catalyst_activity': 0.75, 'remaining_life_days': 60}", "prompt": "Monitor catalyst activity for reactor={reactor}", "kpis_affected": ["catalyst_activity", "conversion", "selectivity"], "real_time_params": ["temperature", "pressure", "conversion", "selectivity"]},
    {"id": "RF-088", "title": "FCC catalyst circulation optimization", "description": "Optimize catalyst circulation rate and condition in fluid catalytic cracker.", "severity": "high", "category": "conversion_processes", "root_causes": ["circulation_instability", "catalyst_loss", "air_rate_mismatch"], "ai_solution": "FCC catalyst circulation optimization using real-time monitoring and predictive control.", "code": "class FCCCatalystOptimizer:\n    def optimize(self, catalyst_rate, air_rate, regenerator):\n        return {'optimal_circulation': 30, 'catalyst_loss_minimized': True}", "prompt": "Optimize FCC catalyst circulation", "kpis_affected": ["catalyst_circulation", "conversion", "catalyst_loss"], "real_time_params": ["catalyst_rate", "air_rate", "regenerator_temp"]},
    {"id": "RF-089", "title": "Hydrotreater catalyst aging model", "description": "Predict hydrotreater catalyst aging and optimal regeneration/change-out timing.", "severity": "medium", "category": "treating_processes", "root_causes": ["coking", "metal_deposition", "sintering"], "ai_solution": "Catalyst aging model using feed quality, temperature history, and activity data.", "code": "class HydrotreaterCatalystModel:\n    def predict(self, temperature_history, feed_quality):\n        return {'remaining_life_days': 180, 'optimal_temp_increase': 5}", "prompt": "Predict hydrotreater catalyst aging", "kpis_affected": ["catalyst_life", "hydrogen_consumption", "product_quality"], "real_time_params": ["temperature", "pressure", "feed_quality", "product_quality"]},
    {"id": "RF-090", "title": "Sulfur recovery tail gas optimization", "description": "Optimize tail gas treating unit for maximum sulfur recovery and minimum emissions.", "severity": "high", "category": "treatment_processes", "root_causes": ["suboptimal_operation", "catalyst_degradation", "air_ratio_imbalance"], "ai_solution": "Tail gas optimization using real-time emission monitoring and process modeling.", "code": "class TailGasOptimizer:\n    def optimize(self, emission_data, process_data):\n        return {'recovery_improvement': 0.5, 'emission_reduction': 10}", "prompt": "Optimize tail gas treating unit", "kpis_affected": ["sulfur_recovery", "emissions", "compliance"], "real_time_params": ["emission_data", "process_data", "catalyst_data"]},
    {"id": "RF-091", "title": "Distillation column tray efficiency optimization", "description": "Optimize distillation column performance through tray efficiency analysis and optimization.", "severity": "medium", "category": "separation_processes", "root_causes": ["fouling", "damage", "flow_maldistribution"], "ai_solution": "Tray efficiency optimization using temperature profiling and composition analysis.", "code": "class TrayEfficiencyOptimizer:\n    def optimize(self, temperature_profile, composition):\n        return {'efficiency_improvement': 5, 'tray_condition': 'GOOD'}", "prompt": "Optimize tray efficiency for column={column}", "kpis_affected": ["tray_efficiency", "energy_consumption", "product_quality"], "real_time_params": ["temperature_profile", "composition", "flow_rates"]},
    {"id": "RF-092", "title": "Refinery-wide emission inventory", "description": "Compile and manage comprehensive refinery emission inventory for regulatory reporting.", "severity": "high", "category": "emissions_compliance", "root_causes": ["incomplete_emission_data", "reporting_errors"], "ai_solution": "Automated emission inventory compilation from continuous monitors and emission factors.", "code": "class EmissionInventory:\n    def compile(self, monitor_data, emission_factors):\n        return {'total_emissions': 50000, 'compliance_status': 'COMPLIANT'}", "prompt": "Compile refinery emission inventory", "kpis_affected": ["emission_inventory", "compliance_status", "reduction_progress"], "real_time_params": ["stack_monitor_data", "fugitive_data", "flaring_data"]},
    {"id": "RF-093", "title": "Refinery blending optimization", "description": "Optimize product blending operations for minimum cost while meeting all specifications.", "severity": "high", "category": "product_quality", "root_causes": ["off-spec_blends", "high_additive_cost", "inventory_issues"], "ai_solution": "Linear programming-based blending optimization with real-time quality tracking.", "code": "class BlendingOptimizer:\n    def optimize(self, blend_components, specifications):\n        return {'optimal_recipe': {}, 'cost_savings': 50000}", "prompt": "Optimize blending for product={product}", "kpis_affected": ["blend_cost", "specification_compliance", "additive_usage"], "real_time_params": ["component_quality", "specifications", "inventory"]},
    {"id": "RF-094", "title": "Utility system optimization", "description": "Optimize refinery utility systems including steam, power, cooling water, and hydrogen.", "severity": "high", "category": "utilities_systems", "root_causes": ["utility_inefficiency", "demand_variability", "aging_equipment"], "ai_solution": "Utility system optimization using system-wide modeling and demand forecasting.", "code": "class UtilityOptimizer:\n    def optimize(self, utility_data, demand_forecast):\n        return {'energy_savings': 10, 'optimization_areas': ['steam_balance', 'power_generation']}", "prompt": "Optimize utility systems for refinery={refinery}", "kpis_affected": ["utility_cost", "energy_efficiency", "carbon_footprint"], "real_time_params": ["utility_data", "demand_data", "equipment_status"]},
    {"id": "RF-095", "title": "Refinery turn-around planning optimization", "description": "Optimize refinery turn-around planning including scope, schedule, and resource allocation.", "severity": "high", "category": "maintenance_reliability", "root_causes": ["scope_creep", "resource_constraints", "schedule_overrun"], "ai_solution": "Turn-around optimization using project management analytics and risk assessment.", "code": "class TurnaroundOptimizer:\n    def optimize(self, scope_data, resource_data):\n        return {'optimized_schedule': {}, 'cost_reduction': 15}", "prompt": "Optimize turn-around planning for unit={unit}", "kpis_affected": ["turnaround_cost", "schedule_performance", "safety"], "real_time_params": ["scope_data", "resource_data", "schedule_data"]},
    {"id": "RF-096", "title": "Refinery safety instrumented systems", "description": "Manage safety instrumented systems including SIL assessment and proof testing.", "severity": "critical", "category": "process_control", "root_causes": ["sis_degradation", "proof_test_failure", "logic_solver_fault"], "ai_solution": "SIS lifecycle management with automated SIL verification and proof test scheduling.", "code": "class SISManager:\n    def manage(self, sis_data, proof_test_results):\n        return {'sil_compliance': True, 'next_proof_test': '6_months'}", "prompt": "Manage SIS for unit={unit}", "kpis_affected": ["sil_level", "proof_test_compliance", "safety_availability"], "real_time_params": ["sis_data", "proof_test_results", "process_data"]},
    {"id": "RF-097", "title": "Refinery predictive analytics platform", "description": "Deploy enterprise predictive analytics for equipment health and process optimization.", "severity": "high", "category": "process_control", "root_causes": ["reactive_maintenance", "process_upsets", "equipment_failures"], "ai_solution": "Enterprise predictive analytics platform integrating process, equipment, and operational data.", "code": "class PredictiveAnalytics:\n    def predict(self, equipment_data, process_data):\n        return {'predictions': [], 'alerts': [], 'optimizations': []}", "prompt": "Deploy predictive analytics for refinery={refinery}", "kpis_affected": ["prediction_accuracy", "maintenance_cost", "process_efficiency"], "real_time_params": ["equipment_data", "process_data", "operational_data"]},
    {"id": "RF-098", "title": "Refinery digital twin for process optimization", "description": "Deploy digital twin for refinery process simulation and real-time optimization.", "severity": "high", "category": "process_control", "root_causes": ["model_inaccuracy", "optimization_gap", "integration_complexity"], "ai_solution": "Refinery digital twin with real-time calibration and multi-unit optimization.", "code": "class RefineryDigitalTwin:\n    def simulate(self, scenario, current_state):\n        return {'optimization_potential': 15, 'unit_interactions': {}}", "prompt": "Deploy digital twin for refinery={refinery}", "kpis_affected": ["model_accuracy", "optimization_potential", "decision_support"], "real_time_params": ["process_data", "equipment_data", "economic_data"]},
    {"id": "RF-099", "title": "Refinery supply chain optimization", "description": "Optimize crude procurement, product sales, and logistics for maximum refinery margin.", "severity": "high", "category": "supply_chain", "root_causes": ["suboptimal_procurement", "logistics_inefficiency", "market_mismatch"], "ai_solution": "Supply chain optimization using market intelligence, logistics modeling, and margin analysis.", "code": "class SupplyChainOptimizer:\n    def optimize(self, market_data, logistics_data):\n        return {'margin_improvement': 2.5, 'optimal_crude_slate': []}", "prompt": "Optimize refinery supply chain", "kpis_affected": ["refinery_margin", "logistics_cost", "inventory_optimization"], "real_time_params": ["market_data", "logistics_data", "inventory_data"]},
    {"id": "RF-100", "title": "Refinery safety management system", "description": "Implement comprehensive Process Safety Management system for refinery operations.", "severity": "critical", "category": "safety_systems", "root_causes": ["psm_gaps", "procedure_violations", "safety_culture_issues"], "ai_solution": "PSM compliance monitoring with automated audit tracking and performance metrics.", "code": "class PSMSystem:\n    def monitor(self, psm_elements, compliance_data):\n        return {'psm_score': 0.92, 'gaps': [], 'improvement_plan': {}}", "prompt": "Implement PSM system for refinery={refinery}", "kpis_affected": ["psm_compliance", "safety_performance", "incident_rate"], "real_time_params": ["psm_data", "compliance_data", "incident_data"]},
]

REFINERY_PROBLEMS.extend(_EXTRA_REFINERY)
