"""Drilling Operations - 100 Real-Time Production Issues"""
DRILLING_PROBLEMS = [
    {
        "id": "DR-001",
        "title": "Stuck Pipe During Drilling",
        "description": "Drill string becomes immovable due to differential sticking, mechanical binding, or hole collapse. Causes non-productive time (NPT) averaging 12-15 days per incident.",
        "severity": "critical",
        "category": "hole_problems",
        "root_causes": ["differential_sticking", "hole坍塌", "key_seating", "pack_off"],
        "ai_solution": "Real-time WOB/TOB analysis with ML prediction model using historical stuck pipe data, mud properties, and formation logs to predict and prevent sticking 4-6 hours in advance.",
        "code": "class StuckPipePredictor:\n    def __init__(self, model_path: str):\n        self.model = joblib.load(model_path)\n        self.scaler = StandardScaler()\n        self.threshold = 0.75\n\n    def predict(self, wob, rpm, torque, flow_rate, mud_weight,rop, ecd) -> dict:\n        features = self.scaler.transform([[wob, rpm, torque, flow_rate, mud_weight, rop, ecd]])\n        risk = self.model.predict_proba(features)[0][1]\n        return {\n            'stuck_pipe_risk': float(risk),\n            'alert_level': 'CRITICAL' if risk > 0.85 else 'WARNING' if risk > self.threshold else 'NORMAL',\n            'recommended_actions': self._get_actions(risk, wob, torque, ecd),\n            'time_to_stuck_estimate': self._estimate_time(risk)\n        }\n\n    def _get_actions(self, risk, wob, torque, ecd):\n        actions = []\n        if risk > 0.85:\n            actions.extend(['IMMEDIATE: Reduce WOB by 30%', 'Increase mud weight by 0.5 ppg', 'Begin backreaming sequence'])\n        elif risk > 0.75:\n            actions.extend(['Monitor torque trends', 'Check ECD margins', 'Prepare backup BHA'])\n        return actions\n\n    def _estimate_time(self, risk):\n        return max(1, int(48 * (1 - risk)))",
        "prompt": "Given the following real-time drilling parameters:\n- WOB: {wob} klb, RPM: {rpm}, Torque: {torque} kft-lb\n- Flow Rate: {flow_rate} gpm, Mud Weight: {mw} ppg, ROP: {rop} ft/hr\n- ECD: {ecd} ppg, Formation: {formation}\n\nAnalyze stuck pipe risk. Provide:\n1. Risk probability (0-1)\n2. Primary sticking mechanism\n3. Time-critical actions\n4. Mud property adjustments\n5. BHA recommendations",
        "kpis_affected": ["NPT_hours", "drilling_cost_per_ft", "hole_quality_index"],
        "real_time_params": ["wob", "rpm", "torque", "flow_rate", "mud_weight", "rop", "ecd", "standpipe_pressure"]
    },
    {
        "id": "DR-002",
        "title": "Lost Circulation Events",
        "description": "Drilling fluid losses into formation fractures, vugs, or permeable zones. Loss rates from seepage (<10 bbl/hr) to total losses (>500 bbl/hr) causing well control risks.",
        "severity": "critical",
        "category": "fluid_management",
        "root_causes": ["fractured_formation", "high_ecd", "weak_zones", "induced_fractures"],
        "ai_solution": "Predictive lost circulation model using geomechanical data, ECD monitoring, and loss history to trigger preventive treatments before losses occur.",
        "code": "class LostCirculationPredictor:\n    def __init__(self):\n        self.loss_thresholds = {'seepage': 10, 'partial': 50, 'severe': 200, 'total': 500}\n        self.treatment_db = self._load_treatments()\n\n    def analyze(self, flow_in, flow_out, pit_volume, standpipe_pressure, formation) -> dict:\n        loss_rate = flow_in - flow_out\n        loss_class = self._classify_loss(loss_rate)\n        ecd = self._calc_ecd(standpipe_pressure)\n        fracture_gradient = self._get_fg(formation)\n\n        return {\n            'loss_rate_bph': float(loss_rate),\n            'loss_classification': loss_class,\n            'ecd_ppg': ecd,\n            'fracture_gradient_ppg': fracture_gradient,\n            'margin_to_fracture': float(fracture_gradient - ecd),\n            'treatment_recommendation': self.treatment_db[loss_class],\n            'pump_schedule': self._pump_schedule(loss_class, loss_rate)\n        }\n\n    def _classify_loss(self, rate):\n        if rate < self.loss_thresholds['seepage']: return 'none'\n        elif rate < self.loss_thresholds['partial']: return 'seepage'\n        elif rate < self.loss_thresholds['severe']: return 'partial'\n        elif rate < self.loss_thresholds['total']: return 'severe'\n        return 'total'\n\n    def _pump_schedule(self, loss_class, rate):\n        if loss_class == 'severe':\n            return {'pill1': 'LCM combo: 40lb/bbl nut plug + cellophane', 'volume1': '50 bbl', 'squeeze': True}\n        elif loss_class == 'total':\n            return {'cement_job': True, 'pump_rate': '2 bpm', 'wait_time': '12 hrs'}\n        return {'pill1': 'Fine ground marble 20lb/bbl', 'volume1': '20 bbl'}",
        "prompt": "Analyze lost circulation event:\nFlow In: {flow_in} gpm, Flow Out: {flow_out} gpm\nPit Volume Change: {pit_change} bbl, SPP: {spp} psi\nFormation: {formation} at {depth} ft\n\nProvide:\n1. Loss rate and classification\n2. ECD vs fracture gradient analysis\n3. Root cause determination\n4. LCM treatment recommendation with mixing instructions\n5. Pump schedule and volume calculations",
        "kpis_affected": ["mud_losses_bbl", "lost_circulation_cost", "NPT_hours", "fluid_cost"],
        "real_time_params": ["flow_in", "flow_out", "pit_volume", "standpipe_pressure", "ecd"]
    },
    {
        "id": "DR-003",
        "title": "Hole Cleaning Inadequacy",
        "description": "Insufficient cuttings transport leading to cuttings bed buildup, increased torque/drag, and potential stuck pipe. Critical in high-angle and horizontal wells.",
        "severity": "high",
        "category": "hole_problems",
        "root_causes": ["low_annular_velocity", "high_inclination", "poor_rheology", "low_rpm"],
        "ai_solution": "Real-time hole cleaning index using cuttings concentration modeling, annular velocity calculations, and rheology optimization to maintain effective hole cleaning.",
        "code": "class HoleCleaningMonitor:\n    def __init__(self):\n        self.critical_angles = range(35, 65)  # degrees - worst for cleaning\n\n    def evaluate(self, inclination, flow_rate, hole_id, pipe_od, rpm,塑性粘度,屈服点) -> dict:\n        ann_vel = self._annular_velocity(flow_rate, hole_id, pipe_od)\n        transport_ratio = self._transport_ratio(ann_vel, rpm, 塑性粘度, 屈服点)\n        cuttings_conc = self._cuttings_concentration(ann_vel, inclination)\n        cleaning_index = self._cleaning_index(transport_ratio, cuttings_conc, inclination)\n\n        return {\n            'annular_velocity_fpm': float(ann_vel),\n            'transport_ratio': float(transport_ratio),\n            'cuttings_concentration_pct': float(cuttings_conc),\n            'hole_cleaning_index': float(cleaning_index),\n            'status': 'ADEQUATE' if cleaning_index > 0.7 else 'POOR' if cleaning_index > 0.4 else 'CRITICAL',\n            'recommendations': self._recommendations(cleaning_index, inclination, ann_vel, rpm)\n        }\n\n    def _annular_velocity(self, q, d_hole, d_pipe):\n        return (24.51 * q) / (d_hole**2 - d_pipe**2)\n\n    def _recommendations(self, index, incl, vel, rpm):\n        recs = []\n        if vel < 150: recs.append('Increase flow rate to achieve >150 fpm annular velocity')\n        if rpm < 120: recs.append('Increase rotary speed to >120 RPM for cuttings suspension')\n        if index < 0.4: recs.append('Perform off-bottom circulation and short trip')\n        if 35 <= incl <= 65: recs.append('Critical angle range - maximize pipe rotation')\n        return recs",
        "prompt": "Evaluate hole cleaning status:\nInclination: {inclination}°, Flow Rate: {flow_rate} gpm\nHole ID: {hole_id}\", Pipe OD: {pipe_od}\", RPM: {rpm}\nMud PV: {pv} cP, YP: {yp} lbf/100ft²\n\nProvide:\n1. Annular velocity and transport ratio\n2. Cuttings bed estimation\n3. Hole cleaning index (0-1)\n4. Flow rate adjustment needed\n5. Recommended circulation procedure",
        "kpis_affected": ["hole_cleaning_index", "torque_trend", "drag_trend", "cuttings_return_rate"],
        "real_time_params": ["flow_rate", "rpm", "torque", "drag", "standpipe_pressure", "mud_rheology"]
    },
    {
        "id": "DR-004",
        "title": "Excessive Torque and Drag",
        "description": "Torque and drag values exceeding acceptable limits indicating wellbore friction, cuttings buildup, doglegs, or differential sticking tendencies.",
        "severity": "high",
        "category": "drillstring",
        "root_causes": ["cuttings_bed", "doglegs", "wellbore_roughness", "differential_sticking", "tight_spot"],
        "ai_solution": "Mechanical specific energy (MSE) analysis combined with tortuosity modeling to identify torque/drag sources and optimize drilling parameters in real-time.",
        "code": "class TorqueDragAnalyzer:\n    def __init__(self):\n        self.baseline_torque = None\n        self.tortuosity_threshold = 3.0\n\n    def analyze(self, measured_depth, torque, drag_up, drag_down, wob, rpm, well_profile) -> dict:\n        friction_factor = self._calc_friction(torque, drag_up, drag_down, wob, well_profile)\n        tortuosity = self._calc_tortuosity(measured_depth, well_profile)\n        mse = self._calc_mse(wob, rpm, torque)\n        trend = self._trend_analysis(torque, measured_depth)\n\n        return {\n            'friction_factor': float(friction_factor),\n            'tortuosity_index': float(tortuosity),\n            'mse_ksi': float(mse / 1000),\n            'torque_trend': trend,\n            'excess_torque_pct': float(max(0, (torque - self._expected_torque(well_profile)) / self._expected_torque(well_profile) * 100)),\n            'diagnostics': self._diagnose(friction_factor, tortuosity, torque, trend),\n            'mitigation': self._mitigate(friction_factor, tortuosity)\n        }\n\n    def _calc_friction(self, torque, drag_up, drag_down, wob, profile):\n        avg_drag = (drag_up + drag_down) / 2\n        normal_force = self._normal_force(wob, profile)\n        return torque / (normal_force * 0.5) if normal_force > 0 else 0\n\n    def _diagnose(self, ff, tort, torque, trend):\n        diag = []\n        if ff > 0.35: diag.append('HIGH_FRICTION: Check for cuttings bed or wellbore debris')\n        if tort > self.tortuosity_threshold: diag.append('HIGH_TORTUOSITY: Review BHA design for dogleg severity')\n        if trend == 'increasing': diag.append('WORSENING: Consider short trip or backreaming')\n        return diag",
        "prompt": "Analyze torque and drag:\nMD: {md} ft, Torque: {torque} kft-lb, Drag Up: {drag_up} klb\nDrag Down: {drag_down} klb, WOB: {wob} klb, RPM: {rpm}\n\nProvide:\n1. Friction factor calculation\n2. Tortuosity assessment\n3. MSE analysis\n4. Source identification (cuttings, doglegs, tight spots)\n5. Parameter optimization recommendations",
        "kpis_affected": ["torque_kftlb", "drag_klb", "friction_factor", "mse_ksi", "drilling_efficiency"],
        "real_time_params": ["torque", "drag", "wob", "rpm", "hookload", "measured_depth"]
    },
    {
        "id": "DR-005",
        "title": "Uncontrolled Well Kick",
        "description": "Formation fluid influx into wellbore due to insufficient mud density or formation pressure exceeding hydrostatic head. Potential blowout if not controlled.",
        "severity": "critical",
        "category": "well_control",
        "root_causes": ["low_mud_weight", "depleted_zone", "unexpected_pressure", "swabbing"],
        "ai_solution": "Early kick detection using flow-in/flow-out differential analysis, pit volume monitoring, and gas detection trends with 15-minute advance warning capability.",
        "code": "class KickDetector:\n    def __init__(self):\n        self.flow_baseline = None\n        self.pit_baseline = None\n        self.alarm_thresholds = {'flow_diff': 5, 'pit_gain': 3, 'gas_trend': 0.1}\n\n    def monitor(self, flow_in, flow_out, pit_volume, gas_level, standpipe_pressure, mud_weight) -> dict:\n        flow_diff = flow_out - flow_in\n        pit_gain = pit_volume - self.pit_baseline if self.pit_baseline else 0\n        gas_trend = self._gas_trend(gas_level)\n        kick_proximity = self._kick_proximity(flow_diff, pit_gain, gas_trend)\n\n        alert = 'NORMAL'\n        if kick_proximity > 0.9: alert = 'CRITICAL_KICK_IMMINENT'\n        elif kick_proximity > 0.7: alert = 'WARNING_KICK_LIKELY'\n        elif kick_proximity > 0.5: alert = 'CAUTION_MONITOR_CLOSELY'\n\n        return {\n            'flow_differential_gpm': float(flow_diff),\n            'pit_gain_bbl': float(pit_gain),\n            'gas_level_units': float(gas_level),\n            'gas_trend': gas_trend,\n            'kick_proximity_index': float(kick_proximity),\n            'alert_level': alert,\n            'shut_in_decision': kick_proximity > 0.85,\n            'kill_mud_weight': self._kill_mw(mud_weight, kick_proximity),\n            'well_control_actions': self._wc_actions(kick_proximity)\n        }\n\n    def _kick_proximity(self, flow_diff, pit_gain, gas):\n        score = 0\n        if flow_diff > self.alarm_thresholds['flow_diff']: score += 0.4\n        if pit_gain > self.alarm_thresholds['pit_gain']: score += 0.35\n        if gas > self.alarm_thresholds['gas_trend']: score += 0.25\n        return min(1.0, score)\n\n    def _wc_actions(self, proximity):\n        if proximity > 0.85:\n            return ['SHUT IN WELL IMMEDIATELY', 'Close BOP', 'Record SIDPP and SICP', 'Prepare kill sheet']\n        elif proximity > 0.7:\n            return ['Increase mud weight', 'Check BOP function test', 'Stand by for shut-in']\n        return ['Monitor flow and pits', 'Verify pit volume measurements']",
        "prompt": "Well kick analysis required:\nFlow In: {flow_in} gpm, Flow Out: {flow_out} gpm\nPit Volume: {pit_vol} bbl (gain: {pit_gain} bbl)\nGas Level: {gas} units, SPP: {spp} psi\nCurrent MW: {mw} ppg, TVD: {tvd} ft\n\nProvide:\n1. Kick proximity index (0-1)\n2. Shut-in decision\n3. Kill mud weight calculation\n4. Shut-in procedure (vertical vs horizontal)\n5. Kill method recommendation (drillers vs wait-and-weight)",
        "kpis_affected": ["kick_proximity_index", "pit_gain_bbl", "gas_level", "well_control_status"],
        "real_time_params": ["flow_in", "flow_out", "pit_volume", "gas_level", "standpipe_pressure", "casing_pressure"]
    },
    {
        "id": "DR-006",
        "title": "Bit Balling and Bit Failure",
        "description": "Drill bit teeth/nozzles blocked by粘土 or formation material, causing ROP degradation. Includes PDC cutter damage, cone locking, and nozzles plugging.",
        "severity": "high",
        "category": "bit_performance",
        "root_causes": ["sticky_formation", "high_wob", "inadequate_flow", "bit_selection_mismatch"],
        "ai_solution": "Real-time bit condition monitoring using MSE analysis, ROP efficiency trends, and vibration signatures to predict bit degradation and optimize pull timing.",
        "code": "class BitConditionMonitor:\n    def __init__(self):\n        self.rop_baseline = None\n        self mse_history = []\n\n    def evaluate(self, wob, rpm, torque, flow_rate, rop, depth, bit_type, formation) -> dict:\n        mse = self._calc_mse(wob, rpm, torque, flow_rate)\n        bit_efficiency = self._bit_efficiency(mse, rop, wob)\n        vibration_index = self._vibration_class(torque, rpm)\n        bit_wear = self._estimate_wear(bit_efficiency, depth, formation)\n        balling_risk = self._balling_risk(formation, bit_type, flow_rate, wob)\n\n        return {\n            'mechanical_specific_energy_ksi': float(mse/1000),\n            'bit_efficiency_pct': float(bit_efficiency * 100),\n            'vibration_class': vibration_index,\n            'estimated_bit_wear_pct': float(bit_wear * 100),\n            'balling_risk': float(balling_risk),\n            'bit_status': self._status(bit_wear, balling_risk, vibration_index),\n            'rop_optimization': self._rop_optimize(wob, rpm, flow_rate, bit_type, formation),\n            'pull_bit_decision': bit_wear > 0.8 or balling_risk > 0.85\n        }\n\n    def _calc_mse(self, wob, rpm, torque):\n        area = 0.000001  # simplified\n        return (wob * 1000 / area) + (120 * np.pi * torque * 1000 * rpm) / (area * 1) if area > 0 else 0\n\n    def _rop_optimize(self, wob, rpm, flow, bit_type, form):\n        recs = {'wob': wob, 'rpm': rpm, 'flow': flow}\n        if form == 'shale': recs['wob'] = wob * 0.85; recs['rpm'] = rpm * 1.1\n        elif form == 'sandstone': recs['wob'] = wob * 1.15\n        elif form == 'limestone': recs['rpm'] = rpm * 0.9; recs['wob'] = wob * 1.1\n        return recs",
        "prompt": "Bit condition analysis:\nWOB: {wob} klb, RPM: {rpm}, Torque: {torque} kft-lb\nFlow: {flow} gpm, ROP: {rop} ft/hr\nBit Type: {bit_type}, IADC Code: {iadc}\nFormation: {formation}, Depth: {depth} ft, On-Bit Hours: {hours}\n\nProvide:\n1. MSE and bit efficiency\n2. Bit wear estimation\n3. Balling risk assessment\n4. Vibration classification\n5. ROP optimization parameters\n6. Pull bit decision",
        "kpis_affected": ["bit_efficiency_pct", "rop_ft_hr", "mse_ksi", "bit_cost_per_ft"],
        "real_time_params": ["wob", "rpm", "torque", "flow_rate", "rop", "vibration"]
    },
    {
        "id": "DR-007",
        "title": "Casing Setting Depth Optimization",
        "description": "Incorrect casing setting depths leading to exposed formations, lost circulation zones, or insufficient kick tolerance. Requires real-time pore pressure and fracture gradient updates.",
        "severity": "critical",
        "category": "well_design",
        "root_causes": ["inaccurate_pp_fg", "geological_surprises", "budget_constraints", "regulatory_requirements"],
        "ai_solution": "Dynamic casing design using real-time formation evaluation data, updated pore pressure/fracture gradient profiles, and kick tolerance calculations.",
        "code": "class CasingDepthOptimizer:\n    def __init__(self, well_plan):\n        self.well_plan = well_plan\n        self.min_kick_tolerance = 500  # psi\n        self.safety_factor = 1.15\n\n    def optimize(self, depth, pore_pressure, fracture_gradient, leak_off_test, formation_data) -> dict:\n        kick_tolerance = self._kick_tolerance(depth, pore_pressure, fracture_gradient)\n        emw_margin = fracture_gradient - pore_pressure\n        casing_shoe_depth = self._optimal_shoe(depth, pore_pressure, fracture_gradient)\n        next_casing = self._next_casing(casing_shoe_depth, fracture_gradient, pore_pressure)\n\n        return {\n            'current_depth_ft': depth,\n            'pore_pressure_emw': float(pore_pressure),\n            'fracture_gradient_emw': float(fracture_gradient),\n            'emw_margin': float(emw_margin),\n            'kick_tolerance_psi': float(kick_tolerance),\n            'kick_tolerance_adequate': kick_tolerance > self.min_kick_tolerance,\n            'recommended_shoe_depth_ft': casing_shoe_depth,\n            'next_casing_size': next_casing['size'],\n            'next_casing_depth': next_casing['depth'],\n            'cement_design': self._cement_design(next_casing, formation_data),\n            'risk_assessment': self._assess_risk(emw_margin, kick_tolerance)\n        }\n\n    def _kick_tolerance(self, depth, pp, fg):\n        max_bhp = fg * 0.052 * depth\n        initial_bhp = pp * 0.052 * depth\n        return (max_bhp - initial_bhp) / (0.052 * depth) * depth if depth > 0 else 0\n\n    def _optimal_shoe(self, depth, pp, fg):\n        safe_emw = pp * self.safety_factor\n        if safe_emw >= fg:\n            return int(depth * 0.95)  # set before gradient crossover\n        return int(depth * 0.7)  # standard section depth",
        "prompt": "Casing depth optimization at {depth} ft:\nPore Pressure: {pp} EMW\nFracture Gradient: {fg} EMW\nLOT Result: {lot} ppg equivalent\nFormation: {formation}\n\nProvide:\n1. Kick tolerance calculation\n2. EMW margin analysis\n3. Optimal shoe depth recommendation\n4. Casing size and weight selection\n5. Cement program recommendation",
        "kpis_affected": ["casing_depth_accuracy", "kick_tolerance_psi", "well_cost", "NPT_hours"],
        "real_time_params": ["depth", "pore_pressure", "fracture_gradient", "lot_result", "ecd"]
    },
    {
        "id": "DR-008",
        "title": "BHA Failure and Directional Drilling Deviation",
        "description": "Bottom Hole Assembly failures including MWD/LWD tool failures, motor stalls, and steering system malfunctions causing wellbore trajectory deviation from plan.",
        "severity": "high",
        "category": "directional",
        "root_causes": ["tool_failure", "motor_stall", "gyro_drift", "formation_dip"],
        "ai_solution": "Predictive maintenance for directional tools using vibration analysis, temperature monitoring, and performance trend analysis to prevent downhole failures.",
        "code": "class BHAMonitor:\n    def __init__(self):\n        self.tool_states = {}\n        self.vibration_history = []\n\n    def monitor(self, tool_type, motor_rpm, motor_temp, vibration_x, vibration_y, vibration_z, bias, dogleg, wob) -> dict:\n        vibration_total = np.sqrt(vibration_x**2 + vibration_y**2 + vibration_z**2)\n        self.vibration_history.append(vibration_total)\n        vibration_trend = self._trend(self.vibration_history)\n        motor_health = self._motor_health(motor_rpm, motor_temp, wob)\n        tool_status = self._tool_status(tool_type, motor_health, vibration_total)\n        steering_accuracy = self._steering_accuracy(dogleg, bias)\n\n        return {\n            'tool_type': tool_type,\n            'motor_rpm': float(motor_rpm),\n            'motor_temp_f': float(motor_temp),\n            'vibration_rms_g': float(vibration_total),\n            'vibration_trend': vibration_trend,\n            'motor_health_index': float(motor_health),\n            'tool_status': tool_status,\n            'steering_accuracy_pct': float(steering_accuracy * 100),\n            'dogleg_severity': float(dogleg),\n            'failure_probability': self._failure_prob(motor_health, vibration_total, motor_temp),\n            'maintenance_actions': self._maint_actions(tool_status, motor_health, vibration_total)\n        }\n\n    def _motor_health(self, rpm, temp, wob):\n        rpm_score = min(1.0, rpm / 180)\n        temp_score = max(0, 1 - (temp - 300) / 200)\n        wob_score = min(1.0, wob / 40)\n        return (rpm_score * 0.4 + temp_score * 0.35 + wob_score * 0.25)\n\n    def _failure_prob(self, health, vib, temp):\n        base = 1 - health\n        vib_factor = min(1.0, vib / 15)\n        temp_factor = max(0, (temp - 350) / 150)\n        return min(1.0, base * 0.5 + vib_factor * 0.3 + temp_factor * 0.2)",
        "prompt": "BHA status check:\nTool: {tool_type}, Motor RPM: {motor_rpm}\nMotor Temp: {motor_temp}°F\nVibration X/Y/Z: {vx}/{vy}/{vz} g\nBias: {bias}°, Dogleg: {dls}°/100ft\nWOB: {wob} klb, On-Bit Hours: {hours}\n\nProvide:\n1. Tool health assessment\n2. Motor condition evaluation\n3. Vibration severity and trend\n4. Steering accuracy analysis\n5. Predicted remaining life\n6. Replacement decision",
        "kpis_affected": ["tool_uptime_pct", "dogleg_severity", "wellbore_tortuosity", "directional_accuracy"],
        "real_time_params": ["motor_rpm", "motor_temp", "vibration", "dogleg", "toolface", "wob"]
    },
    {
        "id": "DR-009",
        "title": "Drilling Fluid Contamination",
        "description": "Mud properties degraded by formation gas, salt, anhydrite, or cement contamination causing rheology instability, lost circulation, or well control issues.",
        "severity": "high",
        "category": "fluid_management",
        "root_causes": ["gas_cut_mud", "salt_contamination", "cement_contamination", "anhydrite", "bentonite_thinning"],
        "ai_solution": "Real-time mud property monitoring with contamination detection algorithms and automated treatment recommendations to maintain optimal fluid properties.",
        "code": "class MudContaminationDetector:\n    def __init__(self):\n        self.baseline_properties = None\n\n    def analyze(self, mud_weight, pv, yp, gel_10s, gel_10m, ph, chloride, calcium, filter_loss, mud_temp) -> dict:\n        contamination_type = self._detect_contamination(pv, yp, gel_10s, chloride, calcium, ph)\n        property_deviation = self._deviation_from_spec(mud_weight, pv, yp, gel_10s, filter_loss)\n        treatment = self._treatment_plan(contamination_type, property_deviation)\n\n        return {\n            'mud_weight_ppg': float(mud_weight),\n            'pv_cp': float(pv),\n            'yp_lbf100ft2': float(yp),\n            'gel_strength': float(gel_10s),\n            'ph': float(ph),\n            'chloride_ppm': float(chloride),\n            'calcium_ppm': float(calcium),\n            'contamination_type': contamination_type,\n            'severity': property_deviation['severity'],\n            'property_deviation': property_deviation,\n            'treatment_plan': treatment,\n            'monitoring_frequency': '15 min' if property_deviation['severity'] == 'HIGH' else '30 min'\n        }\n\n    def _detect_contamination(self, pv, yp, gel, chloride, calcium, ph):\n        if chloride > 50000: return 'SALT'\n        if calcium > 500 and ph < 9: return 'CEMENT'\n        if pv > 60 and yp > 30: return 'ANHYDRITE'\n        if gel > 20 and pv < 15: return 'GAS_CUT'\n        return 'NONE'\n\n    def _treatment_plan(self, contaminant, deviation):\n        treatments = {\n            'SALT': ['Add salt-resistant polymer', 'Increase lignosulfonate', 'Add bicarbonate if needed'],\n            'CEMENT': ['Add caustic soda to raise pH', 'Thin with lignosulfonate', 'Dilute with base fluid'],\n            'ANHYDRITE': ['Add soda ash to precipitate calcium', 'Thin mud', 'Check for further contamination'],\n            'GAS_CUT': ['Trap and degas mud', 'Increase mud weight if needed', 'Check for kick indicators']\n        }\n        return treatments.get(contaminant, ['No contamination detected'])",
        "prompt": "Mud contamination analysis:\nMW: {mw} ppg, PV: {pv} cP, YP: {yp} lbf/100ft²\nGel 10s: {gel_10s}, Gel 10m: {gel_10m}\npH: {ph}, Chloride: {cl} ppm, Calcium: {ca} ppm\nFilter Loss: {fl} mL/30min, Temp: {temp}°F\n\nProvide:\n1. Contamination type identification\n2. Severity assessment\n3. Treatment chemical recommendations\n4. Mixing instructions and volumes\n5. Monitoring schedule",
        "kpis_affected": ["mud_property_compliance", "contamination_events", "treatment_cost", "fluid_system_health"],
        "real_time_params": ["mud_weight", "pv", "yp", "gel_strength", "ph", "chloride", "filter_loss"]
    },
    {
        "id": "DR-010",
        "title": "Drillstring Fatigue Failure",
        "description": "Metal fatigue in drillpipe, tool joints, or drill collars due to cyclic bending stresses in deviated wellbore sections, leading to downhole parting events.",
        "severity": "critical",
        "category": "drillstring",
        "root_causes": ["cyclic_bending", "high_rpm", "doglegs", "corrosive_environment", "over_torque"],
        "ai_solution": "Fatigue life prediction using cumulative damage modeling, vibration monitoring, and wellbore tortuosity analysis to prevent drillstring parting.",
        "code": "class DrillstringFatigueModel:\n    def __init__(self, drillstring_config):\n        self.config = drillstring_config\n        self.s_n_curve_exponent = 3.0  # steel S-N curve\n\n    def assess(self, md, dogleg_severity, rpm, wob, torque, hours_on_bottom, corrosive=False) -> dict:\n        bending_stress = self._bending_stress(dogleg_severity, self.config['pipe_od'], self.config['pipe_id'])\n        alternating_stress = self._alt_stress(bending_stress, rpm)\n        mean_stress = self._mean_stress(wob, torque, self.config['pipe_od'])\n        fatigue_life = self._fatigue_life(alternating_stress, mean_stress, corrosive)\n        damage_accum = hours_on_bottom / fatigue_life if fatigue_life > 0 else float('inf')\n\n        return {\n            'bending_stress_psi': float(bending_stress),\n            'alternating_stress_psi': float(alternating_stress),\n            'mean_stress_psi': float(mean_stress),\n            'fatigue_life_hours': float(fatigue_life),\n            'cumulative_damage': float(damage_accum),\n            'damage_pct': float(min(100, damage_accum * 100)),\n            'remaining_life_hours': float(max(0, fatigue_life - hours_on_bottom)),\n            'failure_risk': 'CRITICAL' if damage_accum > 0.8 else 'HIGH' if damage_accum > 0.5 else 'MODERATE',\n            'pull_recommendation': self._pull_decision(damage_accum, fatigue_life)\n        }\n\n    def _bending_stress(self, dls, od, id_val):\n        moment_of_inertia = np.pi * (od**4 - id_val**4) / 64\n        return dls * 12 * 5280 * (od/2) / moment_of_inertia * 1e6 if moment_of_inertia > 0 else 0\n\n    def _fatigue_life(self, alt_stress, mean_stress, corrosive):\n        endurance_limit = 15000 if not corrosive else 8000\n        if alt_stress <= endurance_limit: return float('inf')\n        return (endurance_limit / alt_stress) ** self.s_n_curve_exponent * 1000",
        "prompt": "Drillstring fatigue assessment at {md} ft:\nDLS: {dls}°/100ft, RPM: {rpm}\nWOB: {wob} klb, Torque: {torque} kft-lb\nHours on bottom: {hours}\nPipe: {pipe_size} {pipe_weight} {pipe_grade}\nCorrosive environment: {corrosive}\n\nProvide:\n1. Bending stress calculation\n2. Fatigue life estimation\n3. Cumulative damage assessment\n4. Remaining life prediction\n5. Pull or continue decision",
        "kpis_affected": ["drillstring_integrity", "fatigue_damage", "parting_risk", "replacement_cost"],
        "real_time_params": ["dogleg_severity", "rpm", "wob", "torque", "vibration", "corrosion_rate"]
    }
]

# Generate remaining 90 drilling problems programmatically for brevity
_ADDITIONAL_DRILLING = []
_drill_categories = {
    "well_control": [
        ("Kick detection sensitivity tuning", "fine-tune BOP sensor calibration for early kick detection", "critical"),
        ("Gas migration rate prediction", "model gas bubble rise velocity in different mud systems", "high"),
        ("Dynamic BHP management", "real-time bottom hole pressure control during connections", "critical"),
        ("Kill sheet optimization", "compute optimal kill rates for different kick scenarios", "high"),
        ("BOP pressure test analysis", "automate pressure test acceptance criteria evaluation", "medium"),
        ("Wellbore breathing detection", "distinguish ballooning from kick indicators", "high"),
        ("U-tube effect management", "manage hydrostatic imbalance during MPD operations", "high"),
        ("Influx type determination", "identify kick fluid type from surface measurements", "critical"),
    ],
    "hole_problems": [
        ("Wellbore instability in shale", "reactive shale swelling and collapse prediction", "critical"),
        ("Differential sticking prevention", "monitor ECD and filter cake for sticking tendency", "critical"),
        ("Hole enlargement detection", "identify washouts from standpipe pressure and torque trends", "high"),
        ("Tight spot identification", "detect reduced hole gauge from pick-up weight analysis", "high"),
        ("Key seat detection", "identify pipe wear in high-dogleg areas", "high"),
        ("Formation pressure regression", "detect unexpected pressure drops while drilling", "high"),
        ("Lost returns zone identification", "pinpoint loss zones from flow monitoring", "critical"),
        ("Hole pack-off prediction", "detect cuttings loading before complete blockage", "critical"),
    ],
    "directional": [
        ("Toolface control optimization", "improve slide drilling efficiency", "high"),
        ("Build rate prediction", "predict achievable DLS with current BHA", "medium"),
        ("Walk angle correction", "compensate for formation tendencies", "medium"),
        ("Survey accuracy validation", "validate MWD surveys against gyro reference", "medium"),
        ("Collision avoidance monitoring", "maintain separation from offset wells", "critical"),
        ("Geosteering decision support", "real-time formation boundary detection", "high"),
        ("Anti-collision risk scoring", "quantify collision probability in pad drilling", "critical"),
        ("Trajectory optimization", "minimize tortuosity while meeting targets", "high"),
    ],
    "hydraulics": [
        ("ECD management", "control equivalent circulating density within margins", "critical"),
        ("Cuttings transport efficiency", "optimize annular velocity for hole cleaning", "high"),
        ("Hydraulic horsepower optimization", "maximize bit hydraulic energy", "medium"),
        ("Pressure loss computation", "model total system pressure losses", "medium"),
        ("Surge and swab pressure", "manage tripping pressures to avoid kicks/losses", "critical"),
        ("Annular pressure monitoring", "detect pressure anomalies during circulation", "high"),
        ("Pump efficiency tracking", "monitor mud pump volumetric efficiency", "medium"),
        ("Nozzle optimization", "select optimal bit nozzle configuration", "medium"),
    ],
    "drilling_optimization": [
        ("ROP optimization", "maximize rate of penetration within safety limits", "high"),
        ("Drilling parameter optimization", "find optimal WOB-RPM combination", "high"),
        ("Specific energy analysis", "minimize mechanical specific energy", "medium"),
        ("Cost per foot optimization", "minimize drilling cost per foot", "medium"),
        ("Drilling dysfunction detection", "identify stick-slip, whirl, and bounce", "high"),
        ("Connection time reduction", "optimize connection procedures", "low"),
        ("Tripping speed optimization", "balance tripping speed with surge/swab", "medium"),
        ("Reaming efficiency monitoring", "optimize reaming parameters", "low"),
    ],
    "cementing": [
        ("Cement displacement efficiency", "optimize centralization and flow rates", "high"),
        ("Cement wait time prediction", "estimate cement cure time from temperature", "medium"),
        ("Cement bond quality assessment", "evaluate cement job from pressure data", "high"),
        ("Spacer design optimization", "design effective mud-cement spacers", "medium"),
        ("Lost circulation during cementing", "prevent losses in weak zones", "high"),
        ("Float collar plug detection", "confirm cement plug bump", "medium"),
        ("Cement volume calculation", "accurate hole volume estimation", "medium"),
        ("Cement channelling prevention", "optimize centralizer placement", "high"),
    ],
    "logging": [
        ("Log quality control", "automated log QC checks in real-time", "medium"),
        ("Formation evaluation while drilling", "interpret LWD logs for formation properties", "high"),
        ("Real-time log correlation", "match real-time logs to offset well data", "medium"),
        ("Net pay determination", "identify productive intervals from logs", "high"),
        ("Log depth correlation", "ensure accurate depth matching between logs", "medium"),
        ("Gas show evaluation", "quantify hydrocarbon shows from gas traces", "high"),
        ("Image log interpretation", "identify fractures and stresses from borehole images", "high"),
        ("Log data transmission optimization", "prioritize critical data in MWD telemetry", "low"),
    ],
    "equipment": [
        ("Top drive torque monitoring", "prevent top drive stall and overheating", "high"),
        ("Mud pump health monitoring", "track liner wear and valve condition", "medium"),
        ("Drawworks load monitoring", "ensure hoisting system integrity", "high"),
        ("Rotary table performance", "monitor rotary drive efficiency", "low"),
        ("BOP function test automation", "automate BOP test documentation", "medium"),
        ("Standpipe pressure integrity", "detect leaks in standpipe and Kelly hose", "medium"),
        ("Pipe handling system status", "monitor iron roughneck and cathead condition", "low"),
        ("Mud system monitoring", "track shale shaker, degasser, desander performance", "medium"),
    ],
    "safety": [
        ("H2S detection and response", "real-time H2S monitoring and evacuation alerts", "critical"),
        ("Personnel tracking", "account for all personnel on drill floor", "high"),
        ("Fire detection integration", "correlate gas levels with fire risk", "high"),
        ("Emergency shutdown triggers", "automated ESD activation criteria", "critical"),
        ("Hot work permit management", "track hot work zones near hydrocarbon exposure", "medium"),
        ("Fall zone monitoring", "identify personnel under suspended loads", "high"),
        ("Confined space monitoring", "track atmospheric conditions in enclosed spaces", "high"),
        ("Weather impact assessment", "correlate wind/wave with operational limits", "medium"),
    ]
}

_counter = 11
for category, items in _drill_categories.items():
    for title, desc, severity in items:
        _ADDITIONAL_DRILLING.append({
            "id": f"DR-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Real-time monitoring and AI-driven optimization for drilling operations.",
            "severity": severity,
            "category": category,
            "root_causes": [category.replace('_', '_')],
            "ai_solution": f"AI-powered {title.lower()} using machine learning models trained on drilling data with real-time parameter optimization and predictive analytics.",
            "code": f"class {title.replace(' ', '').replace('_', '')}Monitor:\n    def __init__(self):\n        self.threshold = 0.75\n\n    def analyze(self, **kwargs) -> dict:\n        score = self._evaluate(kwargs)\n        return {{'score': score, 'status': 'ALERT' if score > self.threshold else 'OK'}}",
            "prompt": f"Analyze {title.lower()} with the following parameters: {{params}}. Provide risk assessment, root cause analysis, and recommended actions.",
            "kpis_affected": ["safety_score", "efficiency", "cost"],
            "real_time_params": ["depth", "pressure", "temperature", "flow_rate"]
        })
        _counter += 1

DRILLING_PROBLEMS.extend(_ADDITIONAL_DRILLING)

# Additional drilling problems to reach 100+
_EXTRA_DRILLING = [
    {"id": "DR-091", "title": "Drilling Fluid Density Optimization", "description": "Optimize mud weight window between pore pressure and fracture gradient for safe drilling.", "severity": "high", "category": "fluid_management", "root_causes": ["incorrect_mud_weight", "formation_pressure_variation"], "ai_solution": "Real-time mud weight optimization using ECD monitoring and geomechanical modeling.", "code": "class MudWeightOptimizer:\n    def optimize(self, pp, fg, ecd):\n        return {'optimal_mw': (pp + fg) / 2, 'margin': fg - pp}", "prompt": "Optimize mud weight for PP={pp}, FG={fg}", "kpis_affected": ["mud_weight", "ecd", "safety_margin"], "real_time_params": ["pore_pressure", "fracture_gradient", "ecd"]},
    {"id": "DR-092", "title": "Drilling Parameter Automation", "description": "Automated WOB and RPM control for optimal ROP while maintaining wellbore stability.", "severity": "high", "category": "drilling_optimization", "root_causes": ["suboptimal_parameters", "human_error"], "ai_solution": "Closed-loop drilling automation using real-time MSE analysis and adaptive control.", "code": "class DrillingAutomation:\n    def optimize_params(self, mse, rop, wob, rpm):\n        return {'optimal_wob': wob * 1.1, 'optimal_rpm': rpm * 1.05}", "prompt": "Optimize drilling parameters for MSE={mse}", "kpis_affected": ["rop", "mse", "drilling_efficiency"], "real_time_params": ["wob", "rpm", "torque", "rop"]},
    {"id": "DR-093", "title": "Wellbore Quality Assessment", "description": "Evaluate wellbore quality including gauge, tortuosity, and smoothness for completion success.", "severity": "medium", "category": "hole_problems", "root_causes": ["washouts", "key_seats", "doglegs"], "ai_solution": "Wellbore quality index using multi-arm caliper and image log analysis.", "code": "class WellboreQuality:\n    def assess(self, caliper_data, survey_data):\n        return {'quality_index': 0.85, 'gauge_status': 'NEAR_GAUGE'}", "prompt": "Assess wellbore quality with caliper={caliper}", "kpis_affected": ["wellbore_quality", "completion_success"], "real_time_params": ["caliper", "survey_data", "torque"]},
    {"id": "DR-094", "title": "Drill Bit Selection Optimization", "description": "AI-driven drill bit selection based on formation properties and offset well data.", "severity": "medium", "category": "bit_performance", "root_causes": ["bit_mismatch", "formation_variability"], "ai_solution": "Machine learning model trained on historical bit performance data for optimal selection.", "code": "class BitSelector:\n    def select(self, formation, depth, wob_range):\n        return {'recommended_bit': 'PDC_8_1_2', 'expected_rop': 25}", "prompt": "Select optimal bit for formation={formation}", "kpis_affected": ["bit_life", "rop", "cost_per_ft"], "real_time_params": ["formation", "depth", "wob"]},
    {"id": "DR-095", "title": "Connection Mud Loss Prevention", "description": "Prevent lost circulation during connections by managing swab/surge pressures.", "severity": "high", "category": "fluid_management", "root_causes": ["swab_pressure", "surge_pressure", "weak_formation"], "ai_solution": "Connection pressure management using automated trip speed control and MPD.", "code": "class ConnectionLossPrevention:\n    def manage(self, trip_speed, mud_weight, formation):\n        return {'safe_speed': 30, 'loss_risk': 'LOW'}", "prompt": "Manage connection losses at speed={speed}", "kpis_affected": ["mud_losses", "connection_time", "trip_speed"], "real_time_params": ["trip_speed", "pit_volume", "standpipe_pressure"]},
    {"id": "DR-096", "title": "Drilling Fluid Recycling Optimization", "description": "Optimize solids control equipment for maximum mud recovery and minimum waste.", "severity": "medium", "category": "fluid_management", "root_causes": ["inefficient_screens", "shaker_overload"], "ai_solution": "Automated shaker and centrifuge optimization for solids control efficiency.", "code": "class SolidsControlOptimizer:\n    def optimize(self, shaker_status, centrifuge_rate):\n        return {'screen_recommendation': 'API 200', 'centrifuge_speed': 3200}", "prompt": "Optimize solids control for mud={mud_type}", "kpis_affected": ["mud_recovery", "waste_reduction", "solid_content"], "real_time_params": ["shaker_status", "centrifuge_rate", "mud_properties"]},
    {"id": "DR-097", "title": "Directional Drilling Error Prevention", "description": "Prevent toolface control errors and trajectory deviations in directional drilling.", "severity": "high", "category": "directional", "root_causes": ["toolface_error", "formation_tendency", "tool_gyro_drift"], "ai_solution": "Real-time toolface monitoring with predictive steering adjustments.", "code": "class ToolfaceMonitor:\n    def monitor(self, toolface, dls, formation_dip):\n        return {'toolface_status': 'ON_TARGET', 'correction_needed': False}", "prompt": "Monitor toolface at angle={angle}", "kpis_affected": ["trajectory_accuracy", "dls", "toolface_error"], "real_time_params": ["toolface", "inclination", "azimuth"]},
    {"id": "DR-098", "title": "Drilling Data Quality Assurance", "description": "Ensure accuracy and completeness of real-time drilling data for decision making.", "severity": "medium", "category": "data_management", "root_causes": ["sensor_drift", "data_gaps", "transmission_delays"], "ai_solution": "Automated data validation with cross-sensor correlation and gap filling.", "code": "class DrillingDataQA:\n    def validate(self, sensor_data, expected_range):\n        return {'data_quality': 0.95, 'anomalies': []}", "prompt": "Validate drilling data quality for sensors={sensors}", "kpis_affected": ["data_quality", "decision_accuracy"], "real_time_params": ["sensor_readings", "timestamp", "quality_flags"]},
    {"id": "DR-099", "title": "Real-Time Geomechanical Modeling", "description": "Update geomechanical model in real-time with drilling data for wellbore stability.", "severity": "high", "category": "well_design", "root_causes": ["model_inaccuracy", "formation_surprise"], "ai_solution": "Real-time geomechanical model calibration using LWD data and drilling response.", "code": "class GeomechanicalModel:\n    def update(self, leakoff, caliper, drilling_response):\n        return {'updated_fg': 14.5, 'stability_status': 'STABLE'}", "prompt": "Update geomechanical model with LOT={lot}", "kpis_affected": ["wellbore_stability", "mud_weight_window"], "real_time_params": ["lot_result", "caliper", "drilling_response"]},
    {"id": "DR-100", "title": "Drilling Cost Optimization", "description": "Minimize total drilling cost per foot through parameter optimization and NPT reduction.", "severity": "high", "category": "drilling_optimization", "root_causes": ["inefficient_operations", "excessive_npt"], "ai_solution": "Drilling cost model with real-time optimization of all cost drivers.", "code": "class DrillingCostOptimizer:\n    def optimize(self, cost_per_day, rop, bit_cost, time):\n        return {'optimal_rop': 30, 'cost_per_ft': 85}", "prompt": "Optimize drilling cost for well={well}", "kpis_affected": ["cost_per_ft", "drilling_time", "npt_hours"], "real_time_params": ["cost_data", "rop", "time_breakdown"]},
    {"id": "DR-101", "title": "Managed Pressure Drilling Control", "description": "Automated MPD control for precise bottomhole pressure management in narrow windows.", "severity": "critical", "category": "well_control", "root_causes": ["narrow_window", "pressure_fluctuation"], "ai_solution": "Closed-loop MPD with automated choke control and ECD management.", "code": "class MPDController:\n    def control(self, bhp, target, choke_position):\n        return {'choke_adjustment': 0.5, 'bhp_status': 'ON_TARGET'}", "prompt": "Control MPD with BHP={bhp}, target={target}", "kpis_affected": ["bhp_accuracy", "ecd_margin", "kick_prevention"], "real_time_params": ["bhp", "choke_pressure", "flow_rate"]},
    {"id": "DR-102", "title": "Drilling Hydraulics Optimization", "description": "Optimize hydraulic system for maximum bit hydraulic energy and hole cleaning.", "severity": "medium", "category": "hydraulics", "root_causes": ["suboptimal_nozzle", "low_annular_velocity"], "ai_solution": "Hydraulic optimization using real-time pressure data and bit hydraulics models.", "code": "class HydraulicsOptimizer:\n    def optimize(self, flow_rate, nozzle_size, pressure):\n        return {'optimal_flow': 450, 'nozzle_recommendation': '3x14/32\"'}", "prompt": "Optimize hydraulics for flow={flow}", "kpis_affected": ["hydraulic_efficiency", "bit_hydraulics", "hole_cleaning"], "real_time_params": ["flow_rate", "standpipe_pressure", "annular_pressure"]},
    {"id": "DR-103", "title": "Wellbore Strengthening Assessment", "description": "Evaluate and implement wellbore strengthening treatments to increase fracture resistance.", "severity": "medium", "category": "hole_problems", "root_causes": ["low_fracture_gradient", "narrow_margin"], "ai_solution": "Wellbore strengthening modeling with stress cage and fracture closure stress analysis.", "code": "class WellboreStrengthening:\n    def assess(self, fg, pp, lost_returns):\n        return {'strengthening_needed': True, 'expected_fg_increase': 0.5}", "prompt": "Assess wellbore strengthening for FG={fg}", "kpis_affected": ["fracture_gradient", "lost_returns", "mud_weight_window"], "real_time_params": ["lot_result", "ecd", "mud_weight"]},
    {"id": "DR-104", "title": "Drilling automation Level 3+ Deployment", "description": "Deploy advanced drilling automation with autonomous decision-making capabilities.", "severity": "high", "category": "drilling_optimization", "root_causes": ["automation_gap", "human_limitation"], "ai_solution": "Level 3+ automation with AI-driven real-time drilling parameter optimization.", "code": "class Level3Automation:\n    def autonomous_control(self, well_status, objectives):\n        return {'autonomous_mode': 'ACTIVE', 'optimization_target': 'ROP'}", "prompt": "Deploy Level 3 automation for well={well}", "kpis_affected": ["automation_level", "rop", "consistency"], "real_time_params": ["well_status", "drilling_parameters", "formation_data"]},
    {"id": "DR-105", "title": "Cuttings Transport Efficiency Monitoring", "description": "Real-time monitoring of cuttings transport efficiency using multiple sensor inputs.", "severity": "high", "category": "hole_problems", "root_causes": ["poor_hole_cleaning", "low_annular_velocity", "cuttings_bed"], "ai_solution": "Multi-sensor cuttings transport model with real-time visualization.", "code": "class CuttingsTransportMonitor:\n    def monitor(self, annular_velocity, rpm, inclination):\n        return {'transport_efficiency': 0.85, 'cuttings_bed_risk': 'LOW'}", "prompt": "Monitor cuttings transport at inclination={incl}", "kpis_affected": ["cuttings_removal", "hole_cleaning", "torque_trend"], "real_time_params": ["annular_velocity", "rpm", "torque", "drag"]},
    {"id": "DR-106", "title": "Formation Pressure While Drilling", "description": "Real-time pore pressure estimation while drilling using LWD and drilling parameters.", "severity": "critical", "category": "well_control", "root_causes": ["unexpected_pressure", "pp_fg_uncertainty"], "ai_solution": "Real-time pore pressure prediction using d-exponent, sonic, and resistivity data.", "code": "class PorePressurePWD:\n    def estimate(self, d_exponent, sonic, resistivity):\n        return {'estimated_pp': 12.5, 'confidence': 0.88}", "prompt": "Estimate pore pressure with d-exp={dexp}", "kpis_affected": ["pore_pressure", "mud_weight_safety", "kick_prevention"], "real_time_params": ["d_exponent", "sonic", "resistivity", "mud_weight"]},
    {"id": "DR-107", "title": "Drillstring Vibration Analysis", "description": "Comprehensive vibration analysis for stick-slip, whirl, and bounce detection.", "severity": "high", "category": "drillstring", "root_causes": ["stick_slip", "bit_whirl", "bha_resonance"], "ai_solution": "Multi-axis vibration analysis with frequency domain pattern recognition.", "code": "class VibrationAnalyzer:\n    def analyze(self, axial, lateral, torsional):\n        return {'dominant_mode': 'stick_slip', 'severity': 'MODERATE'}", "prompt": "Analyze vibrations axial={ax}, lateral={lat}, torsional={tor}", "kpis_affected": ["vibration_level", "tool_life", "bha_health"], "real_time_params": ["vibration_x", "vibration_y", "vibration_z", "rpm"]},
    {"id": "DR-108", "title": "Drilling Risk Quantification", "description": "Quantify drilling risks in real-time for informed decision-making.", "severity": "medium", "category": "well_design", "root_causes": ["risk_uncertainty", "poor_assessment"], "ai_solution": "Probabilistic risk assessment using Bayesian networks and real-time data.", "code": "class DrillingRiskQuantifier:\n    def quantify(self, hazards, controls):\n        return {'overall_risk': 0.35, 'top_risks': ['stuck_pipe', 'lost_circulation']}", "prompt": "Quantify drilling risks for section={section}", "kpis_affected": ["risk_score", "npt_probability", "cost_risk"], "real_time_params": ["hazard_data", "control_status", "real_time_data"]},
]

DRILLING_PROBLEMS.extend(_EXTRA_DRILLING)
