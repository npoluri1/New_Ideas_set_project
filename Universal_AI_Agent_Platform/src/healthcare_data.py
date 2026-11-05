"""
healthcare_data.py — Real medical knowledge base for Healthcare AI features.
Contains ICD-10 codes, drug interactions, triage protocols, clinical trials, and vital sign thresholds.
"""

from typing import Dict, List, Any

# ═══════════════════════════════════════════════════════════════════════════════
# ICD-10 DIAGNOSIS CODES — Real medical coding system
# ═══════════════════════════════════════════════════════════════════════════════

ICD10_CODES: Dict[str, Dict[str, Any]] = {
    "A09": {"description": "Infectious gastroenteritis and colitis, unspecified", "category": "Infectious", "severity_base": "moderate"},
    "B34.9": {"description": "Viral infection, unspecified", "category": "Infectious", "severity_base": "mild"},
    "E11.9": {"description": "Type 2 diabetes mellitus without complications", "category": "Endocrine", "severity_base": "chronic"},
    "E78.5": {"description": "Hyperlipidemia, unspecified", "category": "Endocrine", "severity_base": "chronic"},
    "F32.1": {"description": "Major depressive disorder, single episode, moderate", "category": "Mental", "severity_base": "moderate"},
    "F41.1": {"description": "Generalized anxiety disorder", "category": "Mental", "severity_base": "moderate"},
    "G43.909": {"description": "Migraine, unspecified, not intractable, without status migrainosus", "category": "Neurological", "severity_base": "moderate"},
    "G47.0": {"description": "Insomnia, not elsewhere classified", "category": "Neurological", "severity_base": "mild"},
    "I10": {"description": "Essential (primary) hypertension", "category": "Cardiovascular", "severity_base": "chronic"},
    "I21.9": {"description": "Acute myocardial infarction, unspecified", "category": "Cardiovascular", "severity_base": "critical"},
    "I26.99": {"description": "Other pulmonary embolism without acute cor pulmonale", "category": "Cardiovascular", "severity_base": "critical"},
    "I48.91": {"description": "Unspecified atrial fibrillation", "category": "Cardiovascular", "severity_base": "serious"},
    "I50.9": {"description": "Heart failure, unspecified", "category": "Cardiovascular", "severity_base": "serious"},
    "J06.9": {"description": "Acute upper respiratory infection, unspecified", "category": "Respiratory", "severity_base": "mild"},
    "J18.9": {"description": "Pneumonia, unspecified organism", "category": "Respiratory", "severity_base": "serious"},
    "J44.1": {"description": "Chronic obstructive pulmonary disease with acute exacerbation", "category": "Respiratory", "severity_base": "serious"},
    "J45.20": {"description": "Mild intermittent asthma, uncomplicated", "category": "Respiratory", "severity_base": "mild"},
    "K21.0": {"description": "Gastro-esophageal reflux disease with esophagitis", "category": "Digestive", "severity_base": "moderate"},
    "K35.80": {"description": "Unspecified acute appendicitis", "category": "Digestive", "severity_base": "serious"},
    "K58.9": {"description": "Irritable bowel syndrome without diarrhea", "category": "Digestive", "severity_base": "mild"},
    "M54.5": {"description": "Low back pain", "category": "Musculoskeletal", "severity_base": "mild"},
    "M79.3": {"description": "Panniculitis, unspecified", "category": "Musculoskeletal", "severity_base": "mild"},
    "N18.3": {"description": "Chronic kidney disease, stage 3 (moderate)", "category": "Genitourinary", "severity_base": "serious"},
    "N39.0": {"description": "Urinary tract infection, site not specified", "category": "Genitourinary", "severity_base": "moderate"},
    "R05.9": {"description": "Cough, unspecified", "category": "Symptoms", "severity_base": "mild"},
    "R50.9": {"description": "Fever, unspecified", "category": "Symptoms", "severity_base": "mild"},
    "R51.9": {"description": "Headache, unspecified", "category": "Symptoms", "severity_base": "mild"},
    "S72.001A": {"description": "Fracture of unspecified part of neck of right femur, initial encounter", "category": "Injury", "severity_base": "serious"},
    "S82.001A": {"description": "Unspecified fracture of right patella, initial encounter", "category": "Injury", "severity_base": "moderate"},
    "T78.2XXA": {"description": "Anaphylactic reaction, unspecified, initial encounter", "category": "Injury", "severity_base": "critical"},
    "Z00.00": {"description": "Encounter for general adult medical examination without abnormal findings", "category": "Encounter", "severity_base": "wellness"},
}

# ═══════════════════════════════════════════════════════════════════════════════
# SNOMED CT CLINICAL FINDINGS — Real terminology mapping
# ═══════════════════════════════════════════════════════════════════════════════

SNOMED_FINDINGS: Dict[str, Dict[str, str]] = {
    "chest_pain": {"code": "29857009", "term": "Chest pain", "mapping_icd10": "R07.9"},
    "shortness_of_breath": {"code": "267036007", "term": "Shortness of breath", "mapping_icd10": "R06.02"},
    "fever": {"code": "386661006", "term": "Fever", "mapping_icd10": "R50.9"},
    "headache": {"code": "25064002", "term": "Headache", "mapping_icd10": "R51.9"},
    "nausea": {"code": "422587007", "term": "Nausea", "mapping_icd10": "R11.0"},
    "vomiting": {"code": "422400008", "term": "Vomiting", "mapping_icd10": "R11.10"},
    "abdominal_pain": {"code": "29505008", "term": "Abdominal pain", "mapping_icd10": "R10.9"},
    "dizziness": {"code": "404640003", "term": "Dizziness", "mapping_icd10": "R42"},
    "fatigue": {"code": "84229001", "term": "Fatigue", "mapping_icd10": "R53.1"},
    "cough": {"code": "68154008", "term": "Cough", "mapping_icd10": "R05.9"},
    "back_pain": {"code": "162397003", "term": "Back pain", "mapping_icd10": "M54.5"},
    "joint_pain": {"code": "239964003", "term": "Joint pain", "mapping_icd10": "M25.50"},
    "rash": {"code": "271807003", "term": "Skin rash", "mapping_icd10": "R21"},
    "confusion": {"code": "419283000", "term": "Confusion", "mapping_icd10": "R41.82"},
    "loss_of_consciousness": {"code": "372710003", "term": "Loss of consciousness", "mapping_icd10": "R40.20"},
    "palpitations": {"code": "832400002", "term": "Palpitations", "mapping_icd10": "R00.0"},
    "swelling": {"code": "65124004", "term": "Swelling", "mapping_icd10": "R60.9"},
    "wheezing": {"code": "56018004", "term": "Wheezing", "mapping_icd10": "R06.2"},
}

# ═══════════════════════════════════════════════════════════════════════════════
# DRUG INTERACTION DATABASE — Real pharmacological interactions
# ═══════════════════════════════════════════════════════════════════════════════

DRUG_INTERACTIONS: List[Dict[str, Any]] = [
    {
        "drug_a": "warfarin",
        "drug_b": "aspirin",
        "severity": "major",
        "description": "Increased risk of bleeding when combined. Both affect hemostasis through different mechanisms.",
        "clinical_effect": "Significantly increased risk of gastrointestinal and intracranial hemorrhage.",
        "management": "Avoid combination if possible. If necessary, monitor INR frequently and watch for signs of bleeding.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "warfarin",
        "drug_b": "ibuprofen",
        "severity": "major",
        "description": "NSAIDs inhibit platelet function and can cause gastric erosions, increasing bleeding risk with anticoagulants.",
        "clinical_effect": "Increased risk of GI bleeding. NSAIDs may also displace warfarin from protein binding sites.",
        "management": "Avoid concurrent use. Use acetaminophen for pain relief instead.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "metformin",
        "drug_b": "alcohol",
        "severity": "major",
        "description": "Alcohol potentiates the effect of metformin on lactate metabolism, increasing risk of lactic acidosis.",
        "clinical_effect": "Risk of potentially fatal lactic acidosis. Alcohol impairs hepatic gluconeogenesis.",
        "management": "Advise patient to limit alcohol intake. Monitor for symptoms of lactic acidosis (weakness, malaise, respiratory distress).",
        "evidence_level": "Established",
    },
    {
        "drug_a": "lisinopril",
        "drug_b": "potassium",
        "severity": "moderate",
        "description": "ACE inhibitors reduce aldosterone secretion, leading to potassium retention. Potassium supplementation compounds this effect.",
        "clinical_effect": "Risk of hyperkalemia which can cause cardiac arrhythmias.",
        "management": "Monitor serum potassium levels regularly. Avoid potassium supplements unless hypokalemia is documented.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "sertraline",
        "drug_b": "tramadol",
        "severity": "major",
        "description": "Both drugs inhibit serotonin reuptake. Combined use increases risk of serotonin syndrome.",
        "clinical_effect": "Serotonin syndrome: agitation, hyperthermia, neuromuscular hyperactivity, autonomic instability.",
        "management": "Avoid combination. Use non-serotonergic pain management alternatives.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "atorvastatin",
        "drug_b": "clarithromycin",
        "severity": "major",
        "description": "Macrolide antibiotics inhibit CYP3A4, significantly increasing statin plasma levels.",
        "clinical_effect": "Increased risk of rhabdomyolysis and acute kidney injury due to elevated statin levels.",
        "management": "Temporarily suspend atorvastatin during clarithromycin course, or use azithromycin instead.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "metoprolol",
        "drug_b": "verapamil",
        "severity": "major",
        "description": "Both drugs reduce heart rate and myocardial contractility through different mechanisms.",
        "clinical_effect": "Risk of severe bradycardia, heart block, and heart failure exacerbation.",
        "management": "Avoid combination. If essential, monitor heart rate and ECG closely in controlled setting.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "methotrexate",
        "drug_b": "ibuprofen",
        "severity": "major",
        "description": "NSAIDs reduce renal clearance of methotrexate, increasing its toxicity.",
        "clinical_effect": "Risk of fatal methotrexate toxicity: pancytopenia, mucositis, hepatotoxicity, nephrotoxicity.",
        "management": "Avoid NSAIDs during methotrexate therapy. Use acetaminophen if analgesia is needed.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "amoxicillin",
        "drug_b": "warfarin",
        "severity": "moderate",
        "description": "Some antibiotics can enhance the anticoagulant effect of warfarin by disrupting gut flora involved in vitamin K synthesis.",
        "clinical_effect": "Potential increase in INR and bleeding risk.",
        "management": "Monitor INR during and after antibiotic course. Adjust warfarin dose if needed.",
        "evidence_level": " probable",
    },
    {
        "drug_a": "ciprofloxacin",
        "drug_b": "tizanidine",
        "severity": "major",
        "description": "Ciprofloxacin is a potent CYP1A2 inhibitor. Tizanidine is metabolized by CYP1A2.",
        "clinical_effect": "Dramatically elevated tizanidine levels leading to severe hypotension, excessive sedation.",
        "management": "Contraindicated. Do not co-administer.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "lithium",
        "drug_b": "ibuprofen",
        "severity": "major",
        "description": "NSAIDs reduce renal lithium clearance, potentially causing toxic lithium levels.",
        "clinical_effect": "Lithium toxicity: tremor, ataxia, confusion, renal failure, cardiac arrhythmias.",
        "management": "Avoid NSAIDs in lithium-treated patients. Monitor lithium levels closely if combination unavoidable.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "omeprazole",
        "drug_b": "clopidogrel",
        "severity": "major",
        "description": "Omeprazole inhibits CYP2C19, which is required for clopidogrel activation (prodrug).",
        "clinical_effect": "Reduced antiplatelet effect of clopidogrel, increasing risk of cardiovascular events.",
        "management": "Use pantoprazole instead (weaker CYP2C19 inhibitor) or H2-receptor antagonist.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "fluoxetine",
        "drug_b": "phenelzine",
        "severity": "major",
        "description": "Combined serotonergic and MAO inhibitor activity creates extreme serotonin syndrome risk.",
        "clinical_effect": "Life-threatening serotonin syndrome with hyperthermia, seizures, multi-organ failure.",
        "management": "Absolute contraindication. Allow 5-week washout between MAOIs and SSRIs.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "digoxin",
        "drug_b": "amiodarone",
        "severity": "major",
        "description": "Amiodarone inhibits P-glycoprotein and CYP3A4, increasing digoxin levels by ~70%.",
        "clinical_effect": "Digoxin toxicity: nausea, visual disturbances, cardiac arrhythmias.",
        "management": "Reduce digoxin dose by 50% when starting amiodarone. Monitor digoxin levels.",
        "evidence_level": "Established",
    },
    {
        "drug_a": "metformin",
        "drug_b": "contrast_dye",
        "severity": "major",
        "description": "IV contrast dye can cause acute kidney injury, impairing metformin clearance.",
        "clinical_effect": "Risk of metformin accumulation and fatal lactic acidosis in setting of contrast-induced nephropathy.",
        "management": "Hold metformin 48 hours before and after IV contrast. Check renal function before resuming.",
        "evidence_level": "Established",
    },
]

# ═══════════════════════════════════════════════════════════════════════════════
# VITAL SIGN THRESHOLDS — Real clinical reference ranges
# ═══════════════════════════════════════════════════════════════════════════════

VITAL_THRESHOLDS: Dict[str, Dict[str, Any]] = {
    "heart_rate": {
        "unit": "bpm",
        "normal_low": 60,
        "normal_high": 100,
        "critical_low": 40,
        "critical_high": 150,
        "categories": [
            {"range": [0, 40], "level": "critical", "label": "Severe bradycardia", "action": "Immediate cardiac monitoring, atropine, consider pacing"},
            {"range": [40, 50], "level": "warning", "label": "Bradycardia", "action": "Monitor, evaluate for medication causes"},
            {"range": [50, 60], "level": "caution", "label": "Low normal", "action": "Normal for athletes, monitor if symptomatic"},
            {"range": [60, 100], "level": "normal", "label": "Normal sinus rhythm", "action": "No intervention required"},
            {"range": [100, 120], "level": "caution", "label": "Mild tachycardia", "action": "Assess for fever, pain, dehydration, anxiety"},
            {"range": [120, 150], "level": "warning", "label": "Tachycardia", "action": "ECG, assess volume status, treat underlying cause"},
            {"range": [150, 300], "level": "critical", "label": "Severe tachycardia / possible arrhythmia", "action": "Immediate ECG, IV access, cardiology consult"},
        ],
    },
    "blood_pressure_systolic": {
        "unit": "mmHg",
        "normal_low": 90,
        "normal_high": 120,
        "critical_low": 80,
        "critical_high": 180,
        "categories": [
            {"range": [0, 80], "level": "critical", "label": "Severe hypotension / shock", "action": "Aggressive fluid resuscitation, vasopressors, ICU admission"},
            {"range": [80, 90], "level": "warning", "label": "Hypotension", "action": "Fluid challenge, assess for bleeding, sepsis, dehydration"},
            {"range": [90, 120], "level": "normal", "label": "Normal", "action": "No intervention required"},
            {"range": [120, 140], "level": "caution", "label": "Elevated", "action": "Lifestyle modification counseling, recheck"},
            {"range": [140, 160], "level": "warning", "label": "Stage 2 hypertension", "action": "Initiate or adjust antihypertensive therapy"},
            {"range": [160, 180], "level": "critical", "label": "Hypertensive urgency", "action": "Oral antihypertensives, monitor closely, evaluate for end-organ damage"},
            {"range": [180, 300], "level": "critical", "label": "Hypertensive emergency", "action": "IV antihypertensives, ICU, evaluate for encephalopathy, MI, renal failure"},
        ],
    },
    "blood_pressure_diastolic": {
        "unit": "mmHg",
        "normal_low": 60,
        "normal_high": 80,
        "critical_low": 50,
        "critical_high": 120,
        "categories": [
            {"range": [0, 50], "level": "critical", "label": "Severe diastolic hypotension", "action": "Volume resuscitation, evaluate for shock"},
            {"range": [50, 60], "level": "warning", "label": "Low diastolic", "action": "Monitor, assess symptoms, evaluate aortic regurgitation"},
            {"range": [60, 80], "level": "normal", "label": "Normal", "action": "No intervention required"},
            {"range": [80, 90], "level": "caution", "label": "Elevated", "action": "Lifestyle modification, recheck"},
            {"range": [90, 100], "level": "warning", "label": "Stage 2 hypertension", "action": "Initiate antihypertensive therapy"},
            {"range": [100, 120], "level": "critical", "label": "Severe diastolic hypertension", "action": "Urgent evaluation for end-organ damage, IV medications"},
            {"range": [120, 300], "level": "critical", "label": "Hypertensive emergency", "action": "Immediate IV antihypertensives, ICU monitoring"},
        ],
    },
    "oxygen_saturation": {
        "unit": "%",
        "normal_low": 95,
        "normal_high": 100,
        "critical_low": 88,
        "critical_high": 100,
        "categories": [
            {"range": [0, 88], "level": "critical", "label": "Severe hypoxemia", "action": "High-flow oxygen, consider intubation, ABG, evaluate for PE/pneumothorax"},
            {"range": [88, 90], "level": "warning", "label": "Moderate hypoxemia", "action": "Supplemental O2, position upright, ABG, CXR"},
            {"range": [90, 94], "level": "caution", "label": "Mild hypoxemia", "action": "Nasal cannula O2, monitor, assess respiratory status"},
            {"range": [94, 97], "level": "normal", "label": "Acceptable", "action": "Monitor, no O2 supplementation needed for most patients"},
            {"range": [97, 100], "level": "normal", "label": "Normal", "action": "No intervention required"},
        ],
    },
    "temperature": {
        "unit": "C",
        "normal_low": 36.1,
        "normal_high": 37.2,
        "critical_low": 34.0,
        "critical_high": 40.0,
        "categories": [
            {"range": [0, 34.0], "level": "critical", "label": "Severe hypothermia", "action": "Passive rewarming, warm IV fluids, cardiac monitoring, treat underlying cause"},
            {"range": [34.0, 35.0], "level": "warning", "label": "Moderate hypothermia", "action": "Active rewarming, warm blankets, monitor for arrhythmias"},
            {"range": [35.0, 36.1], "level": "caution", "label": "Mild hypothermia", "action": "Warm environment, monitor, reassess"},
            {"range": [36.1, 37.2], "level": "normal", "label": "Normal body temperature", "action": "No intervention required"},
            {"range": [37.2, 38.0], "level": "caution", "label": "Low-grade fever", "action": "Monitor, assess for infection, hydration status"},
            {"range": [38.0, 39.0], "level": "warning", "label": "Fever", "action": "Antipyretics, identify source, blood cultures if sepsis suspected"},
            {"range": [39.0, 40.0], "level": "critical", "label": "High fever", "action": "Aggressive cooling, broad-spectrum antibiotics if sepsis, ICU consideration"},
            {"range": [40.0, 45.0], "level": "critical", "label": "Hyperpyrexia", "action": "Medical emergency, aggressive cooling, full sepsis workup, ICU"},
        ],
    },
    "respiratory_rate": {
        "unit": "breaths/min",
        "normal_low": 12,
        "normal_high": 20,
        "critical_low": 8,
        "critical_high": 30,
        "categories": [
            {"range": [0, 8], "level": "critical", "label": "Severe respiratory depression", "action": "Assist ventilation, naloxone if opioid-related, prepare for intubation"},
            {"range": [8, 12], "level": "warning", "label": "Bradypnea", "action": "Monitor, assess for sedation, metabolic acidosis, neurological cause"},
            {"range": [12, 20], "level": "normal", "label": "Normal respiratory rate", "action": "No intervention required"},
            {"range": [20, 24], "level": "caution", "label": "Mild tachypnea", "action": "Assess for pain, anxiety, metabolic acidosis, early respiratory distress"},
            {"range": [24, 30], "level": "warning", "label": "Tachypnea", "action": "Supplemental O2, CXR, ABG, evaluate for respiratory failure"},
            {"range": [30, 60], "level": "critical", "label": "Severe tachypnea / respiratory distress", "action": "Emergency intervention, non-invasive ventilation or intubation"},
        ],
    },
    "blood_glucose": {
        "unit": "mg/dL",
        "normal_low": 70,
        "normal_high": 140,
        "critical_low": 54,
        "critical_high": 400,
        "categories": [
            {"range": [0, 54], "level": "critical", "label": "Severe hypoglycemia", "action": "IV dextrose (D50), glucagon, continuous glucose monitoring"},
            {"range": [54, 70], "level": "warning", "label": "Hypoglycemia", "action": "Oral glucose, recheck in 15 min, adjust diabetes medications"},
            {"range": [70, 140], "level": "normal", "label": "Normal glucose", "action": "No intervention required"},
            {"range": [140, 200], "level": "caution", "label": "Elevated (postprandial or diabetic range)", "action": "Fasting glucose test, HbA1c, dietary counseling"},
            {"range": [200, 300], "level": "warning", "label": "Hyperglycemia", "action": "Insulin sliding scale, check for DKA in diabetics"},
            {"range": [300, 400], "level": "critical", "label": "Severe hyperglycemia", "action": "Aggressive insulin, IV fluids, check electrolytes, evaluate for DKA/HHS"},
            {"range": [400, 1000], "level": "critical", "label": "Critical hyperglycemia / DKA/HHS", "action": "ICU admission, IV insulin drip, aggressive hydration, electrolyte replacement"},
        ],
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# ESI TRIAGE LEVELS — Emergency Severity Index (real 5-level triage system)
# ═══════════════════════════════════════════════════════════════════════════════

ESI_LEVELS = {
    1: {
        "name": "Resuscitation",
        "description": "Conditions that are immediately life-threatening",
        "target_wait_minutes": 0,
        "examples": [
            "Cardiac arrest / respiratory arrest",
            "Severe respiratory distress / apnea",
            "Unresponsive / GCS <= 8",
            "Active seizures",
            "Massive hemorrhage / shock",
            "Major trauma",
            "Anaphylaxis",
            "Acute MI with hemodynamic instability",
        ],
        "resources_needed": "Immediate life-saving interventions",
        "disposition": "Resuscitation bay, immediate physician evaluation",
    },
    2: {
        "name": "Emergent",
        "description": "High-risk situation, confused/lethargic/disoriented, severe pain/distress",
        "target_wait_minutes": 10,
        "examples": [
            "Chest pain with concerning ECG changes",
            "Severe shortness of breath",
            "Significant head injury with GCS 9-14",
            "Acute abdominal pain with signs of peritonitis",
            "Active suicidal ideation with plan",
            "Significant allergic reaction (no airway compromise)",
            "Major joint dislocation / open fractures",
            "Acute stroke symptoms (within thrombolytic window)",
        ],
        "resources_needed": "Multiple resources (labs, imaging, IV, monitoring)",
        "disposition": "Acute care bed, continuous monitoring",
    },
    3: {
        "name": "Urgent",
        "description": "Stable but needs ≥2 resources to diagnose/treat",
        "target_wait_minutes": 30,
        "examples": [
            "Abdominal pain with stable vitals",
            "Back pain with neurological deficit",
            "High fever with rash",
            "Laceration requiring repair",
            "Possible DVT (leg swelling, calf tenderness)",
            "Mild-moderate asthma exacerbation responding to initial treatment",
            "Renal colic",
            "Diabetic with foot ulcer (not septic)",
        ],
        "resources_needed": "2+ resources (labs, imaging, procedures)",
        "disposition": "Exam room, physician evaluation within 30 minutes",
    },
    4: {
        "name": "Less Urgent",
        "description": "Stable, needs 1 resource",
        "target_wait_minutes": 60,
        "examples": [
            "Simple fracture (finger, toe, stable wrist)",
            "Earache / sinus infection",
            "Urinary tract infection",
            "Simple laceration (may need glue/sutures)",
            "Medication refill request",
            "Mild allergic reaction (localized)",
            "Sprain / strain",
            "Stable minor burn",
        ],
        "resources_needed": "1 resource (simple lab, X-ray, or medication)",
        "disposition": "Exam room, physician evaluation when available",
    },
    5: {
        "name": "Non-Urgent",
        "description": "Stable, needs no resources",
        "target_wait_minutes": 120,
        "examples": [
            "Common cold / upper respiratory infection",
            "Minor rash without systemic symptoms",
            "Medication question / refill",
            "Chronic stable conditions",
            "Minor insect bite",
            "Sunburn",
            "Abrasions / minor contusions",
        ],
        "resources_needed": "No resources — diagnosis and treatment from history/physical alone",
        "disposition": "Consider redirect to urgent care / primary care / telehealth",
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# CLINICAL TRIALS SEED DATA — Real-style eligibility criteria
# ═══════════════════════════════════════════════════════════════════════════════

CLINICAL_TRIALS: List[Dict[str, Any]] = [
    {
        "trial_id": "NCT04826588",
        "title": "Pembrolizumab Plus Chemotherapy in Metastatic NSCLC",
        "phase": "Phase 3",
        "status": "Recruiting",
        "condition": "Non-Small Cell Lung Cancer",
        "intervention": "Pembrolizumab + Platinum-based chemotherapy",
        "sponsor": "Merck Sharp & Dohme LLC",
        "location": "Multiple centers, United States",
        "eligibility": {
            "age_min": 18,
            "age_max": None,
            "diagnoses_required": ["Non-Small Cell Lung Cancer"],
            "diagnoses_excluded": ["Small Cell Lung Cancer"],
            "stages": ["IIIB", "IIIC", "IV"],
            "ecog_status": [0, 1],
            "lab_requirements": {
                "absolute_neutrophil_count_min": 1500,
                "platelet_count_min": 100000,
                "hemoglobin_min": 9.0,
                "creatinine_max": 2.0,
                "bilirubin_max": 1.5,
                "alt_max": 200,
                "ast_max": 200,
            },
            "prior_therapy": "No prior systemic therapy for metastatic disease",
            "biomarkers": ["PD-L1 TPS >= 1%"],
            "exclusions": [
                "Active autoimmune disease requiring systemic treatment",
                "Known HIV, hepatitis B, or hepatitis C",
                "Prior organ transplantation",
                "Active CNS metastases (unless treated and stable >4 weeks)",
                "Pregnancy or breastfeeding",
            ],
        },
    },
    {
        "trial_id": "NCT03529110",
        "title": "Semaglutide for Weight Management in Obesity",
        "phase": "Phase 3",
        "status": "Recruiting",
        "condition": "Obesity",
        "intervention": "Semaglutide 2.4mg subcutaneous weekly",
        "sponsor": "Novo Nordisk",
        "location": "Global, 100+ sites",
        "eligibility": {
            "age_min": 18,
            "age_max": 75,
            "diagnoses_required": ["Obesity"],
            "diagnoses_excluded": ["Type 1 Diabetes", "Pancreatitis"],
            "bmi_min": 30.0,
            "bmi_max": None,
            "weight_loss_history": "Failed at least one prior weight management attempt",
            "lab_requirements": {
                "hba1c_max": 6.5,
                "alt_max": 150,
                "ast_max": 150,
                "lipase_max": 200,
            },
            "exclusions": [
                "Personal or family history of medullary thyroid carcinoma",
                "Multiple Endocrine Neoplasia syndrome type 2",
                "Type 1 diabetes mellitus",
                "Pancreatitis (current or history)",
                "Severe psychiatric disorder",
                "Gastric bypass surgery",
                "Pregnancy or planned pregnancy",
            ],
        },
    },
    {
        "trial_id": "NCT04291116",
        "title": "Tirzepatide vs Insulin Glargine in Type 2 Diabetes",
        "phase": "Phase 3",
        "status": "Active, not recruiting",
        "condition": "Type 2 Diabetes Mellitus",
        "intervention": "Tirzepatide once weekly vs Insulin Glargine daily",
        "sponsor": "Eli Lilly and Company",
        "location": "United States, Japan, Europe",
        "eligibility": {
            "age_min": 18,
            "age_max": 90,
            "diagnoses_required": ["Type 2 Diabetes Mellitus"],
            "diagnoses_excluded": ["Type 1 Diabetes", "Gestational Diabetes"],
            "hba1c_min": 7.0,
            "hba1c_max": 10.5,
            "lab_requirements": {
                "alt_max": 150,
                "ast_max": 150,
                "egfr_min": 45,
            },
            "prior_therapy": "Inadequate control on metformin ± one other oral agent",
            "exclusions": [
                "Type 1 diabetes mellitus",
                "History of diabetic ketoacidosis",
                "Pancreatitis (within 6 months)",
                "Proliferative diabetic retinopathy requiring treatment",
                "Gastric bypass or sleeve gastrectomy",
                "Pregnancy or breastfeeding",
            ],
        },
    },
    {
        "trial_id": "NCT03036124",
        "title": "CAR-T Cell Therapy for Relapsed/Refractory B-ALL",
        "phase": "Phase 2",
        "status": "Recruiting",
        "condition": "B-Cell Acute Lymphoblastic Leukemia",
        "intervention": "Tisagenlecleucel (Kymriah)",
        "sponsor": "Novartis Pharmaceuticals",
        "location": "Major academic medical centers, US",
        "eligibility": {
            "age_min": 3,
            "age_max": 25,
            "diagnoses_required": ["B-Cell Acute Lymphoblastic Leukemia"],
            "disease_status": "Relapsed or refractory after >=2 prior lines of therapy",
            "blast_percentage_min": 5,
            "lab_requirements": {
                "absolute_neutrophil_count_min": 500,
                "platelet_count_min": 50000,
                "cardiac_ef_min": 45,
                "lvef_min": 45,
            },
            "exclusions": [
                "Active CNS involvement with leukemic blasts",
                "Prior CAR-T cell therapy",
                "Active uncontrolled infection",
                "HIV, HBV, or HCV active infection",
                "Pregnancy",
                "Significant organ dysfunction",
            ],
        },
    },
    {
        "trial_id": "NCT04537555",
        "title": "Deep Brain Stimulation for Treatment-Resistant Depression",
        "phase": "Phase 2",
        "status": "Recruiting",
        "condition": "Treatment-Resistant Major Depressive Disorder",
        "intervention": "Bilateral deep brain stimulation of the subcallosal cingulate (Brodmann area 25)",
        "sponsor": "Functional Neuromodulation Ltd.",
        "location": "Duke University, Emory University, UT Southwestern",
        "eligibility": {
            "age_min": 21,
            "age_max": 70,
            "diagnoses_required": ["Major Depressive Disorder"],
            "disease_duration_years_min": 2,
            "phq9_score_min": 20,
            "prior_failed_medications_min": 4,
            "exclusions": [
                "Active psychosis",
                "Bipolar disorder",
                "Active substance use disorder (past 12 months)",
                "Active suicidal ideation with intent",
                "Metallic implants incompatible with MRI",
                "Anticoagulation therapy",
                "Pregnancy",
            ],
        },
    },
]

# ═══════════════════════════════════════════════════════════════════════════════
# MEDICAL KNOWLEDGE BASE — For RAG pipeline
# ═══════════════════════════════════════════════════════════════════════════════

MEDICAL_KNOWLEDGE: List[Dict[str, str]] = [
    {
        "topic": "Acute Myocardial Infarction",
        "content": "Acute myocardial infarction (AMI) is characterized by myocardial necrosis due to prolonged ischemia. Diagnosis requires at least 2 of: chest pain >20 min, ECG changes (ST elevation, Q waves, T wave inversion), and elevated cardiac biomarkers (troponin I/T, CK-MB). Initial management follows the MONA protocol: Morphine (for pain), Oxygen (if SpO2 <90%), Nitroglycerin (sublingual), Aspirin (324mg chewed). STEMI requires emergent PCI within 90 minutes or fibrinolysis within 30 minutes if PCI unavailable. Dual antiplatelet therapy (aspirin + P2Y12 inhibitor) for at least 12 months post-MI.",
        "source": "AHA/ACC STEMI Guidelines 2023",
    },
    {
        "topic": "Sepsis Management",
        "content": "Sepsis is defined as life-threatening organ dysfunction caused by a dysregulated host response to infection (Sepsis-3 criteria: SOFA score increase >=2). The Surviving Sepsis Campaign (2021) recommends: 1) Measure lactate level, 2) Obtain blood cultures before antibiotics, 3) Administer broad-spectrum antibiotics within 1 hour, 4) Begin 30 mL/kg crystalloid for hypotension or lactate >=4 mmol/L, 5) Apply vasopressors if hypotensive after fluids (target MAP >=65 mmHg), 6) Reassess volume status and tissue perfusion using serial lactate measurements. qSOFA (altered mentation, RR>=22, SBP<=100) can be used as screening tool.",
        "source": "Surviving Sepsis Campaign 2021",
    },
    {
        "topic": "Diabetic Ketoacidosis",
        "content": "DKA is characterized by hyperglycemia (glucose >250 mg/dL), metabolic acidosis (pH <7.3, bicarbonate <18 mEq/L), and ketonemia/ketonuria. Severity: mild (pH 7.25-7.3, bicarb 15-18), moderate (pH 7.00-7.24, bicarb 10-14.9), severe (pH <7.00, bicarb <10). Treatment: aggressive IV fluid resuscitation (1-1.5L/hr initial), continuous IV insulin infusion (0.1 units/kg/hr), potassium replacement (maintain K 4-5 mEq/L), bicarbonate only if pH <6.9. Monitor glucose hourly, electrolytes every 2-4 hours. Resolution: glucose <200 mg/dL AND 2 of: bicarb >=15, venous pH >7.3, anion gap <=12.",
        "source": "ADA Standards of Medical Care 2024",
    },
    {
        "topic": "Hypertension Management",
        "content": "Hypertension is classified: Normal (<120/<80), Elevated (120-129/<80), Stage 1 (130-139/80-89), Stage 2 (>=140/>=90), Hypertensive Crisis (>180/>120). First-line agents: ACE inhibitors or ARBs (preferred in diabetes, CKD, heart failure), CCBs (preferred in elderly, Black patients), thiazide diuretics. Target: <130/80 for most adults (ACC/AHA 2017). Lifestyle modifications: DASH diet, sodium restriction (<2300mg/day), weight loss (1mmHg per kg lost), exercise (30 min/day most days), limit alcohol (2 drinks/day men, 1 drink/day women). Resistant hypertension (uncontrolled on 3 agents including diuretic): add spironolactone 25-50mg.",
        "source": "ACC/AHA Hypertension Guidelines 2017",
    },
    {
        "topic": "Asthma Exacerbation Management",
        "content": "Acute asthma exacerbation severity: Mild (dyspnea on talking, RR <20, SpO2 >=95%, peak flow >70% predicted), Moderate (dyspnea at rest, RR 20-30, SpO2 90-95%, peak flow 50-70%), Severe (dyspnea at rest, RR >30, SpO2 <90%, peak flow <50%, accessory muscle use, inability to speak sentences), Life-threatening (silent chest, bradycardia, exhaustion, confusion, cyanosis, SpO2 <90%). Treatment: short-acting beta-2 agonist (albuterol) nebulized every 20 min x3, ipratropium bromide for moderate-severe, oral prednisone 40-50mg (adults) or IV methylprednisolone if unable to swallow. Consider MgSO4 2g IV for severe exacerbations not responding to initial therapy. Discharge criteria: stable for 1 hour post-treatment, peak flow >70% predicted, SpO2 >94%.",
        "source": "GINA Global Strategy for Asthma 2024",
    },
    {
        "topic": "Stroke Assessment and Management",
        "content": "Acute ischemic stroke assessment uses the NIH Stroke Scale (NIHSS, 0-42 score). Door-to-CT time target: <25 minutes. Door-to-needle (tPA) time target: <60 minutes. IV alteplase (tPA) eligibility: onset <4.5 hours, BP <185/110 before treatment, no intracranial hemorrhage on CT, no recent surgery/trauma/bleeding, glucose >60 mg/dL. Dose: 0.9 mg/kg (max 90mg), 10% bolus over 1 min, remainder over 60 min. Blood pressure management post-tPA: maintain <180/105 for 24 hours. Large vessel occlusion (LVO) within 24 hours may be eligible for mechanical thrombectomy (DAWN/DEFUSE-3 criteria: ischemic core/penumbra mismatch, NIHSS >=6). Post-stroke: aspirin 325mg within 24-48 hours (or clopidogrel for minor stroke/TIA), statin therapy, DVT prophylaxis.",
        "source": "AHA/ASA Guidelines for Early Management of Acute Ischemic Stroke 2019",
    },
]

# ═══════════════════════════════════════════════════════════════════════════════
# SHOCK INDEX — Real clinical calculation (HR / SBP)
# ═══════════════════════════════════════════════════════════════════════════════

SHOCK_INDEX_THRESHOLDS = [
    {"min": 0.0, "max": 0.7, "level": "normal", "interpretation": "Normal hemodynamic status"},
    {"min": 0.7, "max": 0.9, "level": "caution", "interpretation": "Mildly elevated — monitor closely"},
    {"min": 0.9, "max": 1.1, "level": "warning", "interpretation": "Moderately elevated — consider early intervention, fluid resuscitation"},
    {"min": 1.1, "max": 1.5, "level": "critical", "interpretation": "Severe — high mortality risk, aggressive resuscitation, ICU"},
    {"min": 1.5, "max": 99.0, "level": "critical", "interpretation": "Extremely elevated — cardiogenic shock, immediate life support"},
]

# ═══════════════════════════════════════════════════════════════════════════════
# MEWS (Modified Early Warning Score) — Real clinical scoring system
# ═══════════════════════════════════════════════════════════════════════════════

MEWS_PARAMS = {
    "heart_rate": [
        {"range": [0, 40], "score": 3, "label": "Very slow"},
        {"range": [40, 50], "score": 2, "label": "Slow"},
        {"range": [50, 100], "score": 0, "label": "Normal"},
        {"range": [100, 110], "score": 1, "label": "Mildly elevated"},
        {"range": [110, 129], "score": 2, "label": "Elevated"},
        {"range": [130, 999], "score": 3, "label": "Very elevated"},
    ],
    "systolic_bp": [
        {"range": [0, 70], "score": 3, "label": "Very low"},
        {"range": [70, 80], "score": 2, "label": "Low"},
        {"range": [80, 100], "score": 1, "label": "Borderline"},
        {"range": [100, 199], "score": 0, "label": "Normal"},
        {"range": [200, 999], "score": 3, "label": "Very high"},
    ],
    "respiratory_rate": [
        {"range": [0, 8], "score": 3, "label": "Very slow"},
        {"range": [8, 14], "score": 1, "label": "Slightly slow"},
        {"range": [14, 20], "score": 0, "label": "Normal"},
        {"range": [20, 29], "score": 2, "label": "Elevated"},
        {"range": [29, 999], "score": 3, "label": "Very elevated"},
    ],
    "temperature": [
        {"range": [0, 35.0], "score": 3, "label": "Very low"},
        {"range": [35.0, 36.0], "score": 1, "label": "Low"},
        {"range": [36.0, 38.0], "score": 0, "label": "Normal"},
        {"range": [38.0, 39.0], "score": 1, "label": "Elevated"},
        {"range": [39.0, 999], "score": 3, "label": "Very elevated"},
    ],
    "avpu": [
        {"value": "A", "score": 0, "label": "Alert"},
        {"value": "V", "score": 1, "label": "Responds to Voice"},
        {"value": "P", "score": 2, "label": "Responds to Pain"},
        {"value": "U", "score": 3, "label": "Unresponsive"},
    ],
}

MEWS_INTERPRETATION = [
    {"min_score": 0, "max_score": 4, "risk": "low", "action": "Routine monitoring, reassess in 4-6 hours"},
    {"min_score": 5, "max_score": 6, "risk": "moderate", "action": "Increase monitoring frequency, notify physician, consider transfer to higher acuity area"},
    {"min_score": 7, "max_score": 12, "risk": "high", "action": "Urgent physician review, consider ICU transfer, activate rapid response if deteriorating"},
    {"min_score": 13, "max_score": 20, "risk": "critical", "action": "Immediate life-saving intervention, ICU admission, consider intubation"},
]

# ═══════════════════════════════════════════════════════════════════════════════
# NLU KEYWORDS — Chief complaint parsing for triage
# ═══════════════════════════════════════════════════════════════════════════════

CRITICAL_SYMPTOM_KEYWORDS = [
    "chest pain", "shortness of breath", "difficulty breathing", "unable to breathe",
    "unresponsive", "not breathing", "seizure", "seizing", "hemorrhage", "bleeding heavily",
    "altered mental status", "confused", "fainted", "passed out", "loss of consciousness",
    "stroke", "facial droop", "slurred speech", "weakness on one side",
    "anaphylaxis", "swollen throat", "can't swallow", "throat closing",
    "overdose", "took too many pills", "poisoning",
    "major trauma", "car accident", "fell from height", "gunshot", "stab wound",
    "cardiac arrest", "heart stopped", "no pulse",
    "diabetic emergency", "low blood sugar", "unconscious diabetic",
]

HIGH_ACUITY_KEYWORDS = [
    "severe pain", "worst headache", "thunderclap headache",
    "abdominal pain", "right lower quadrant", "peritonitis",
    "suicidal", "wanting to die", "self-harm",
    "severe allergic reaction", "hives all over", "swelling face",
    "active labor", "heavy bleeding", "pregnant and bleeding",
    "high fever", "fever and rash", "fever and stiff neck",
    "sudden vision loss", "eye injury", "chemical in eye",
    "severe burn", "burns over body",
    "mental status change", "acting strange", "not making sense",
]

TIME_CRITICAL_KEYWORDS = [
    "chest pain", "stroke symptoms", "severe bleeding", "anaphylaxis",
    "cardiac arrest", "seizure active", "overdose recent", "respiratory distress",
    "penetrating trauma", "major trauma",
]

# ═══════════════════════════════════════════════════════════════════════════════
# RESOURCE ALLOCATION — Bed, staff, equipment by ESI level
# ═══════════════════════════════════════════════════════════════════════════════

RESOURCE_ALLOCATION = {
    1: {
        "bed_type": "Resuscitation Bay",
        "staff_required": ["Emergency Physician", "Critical Care Nurse", "Respiratory Therapist", "ED Technician"],
        "equipment": ["Crash Cart", "Defibrillator/AED", "Ventilator", "Intubation Kit", "IV Pumps"],
        "estimated_cost_range": "$2,500 - $5,000",
        "typical_stay_hours": "4-24",
        "stat_orders": ["CBC", "BMP", "Cardiac Enzymes", "Lactate", "Coagulation Panel", "12-Lead EKG", "Chest X-Ray", "ABG"],
    },
    2: {
        "bed_type": "Acute Care Bed",
        "staff_required": ["Emergency Physician", "Registered Nurse", "ED Technician"],
        "equipment": ["Cardiac Monitor", "IV Pump", "Pulse Oximeter", "Oxygen Supply"],
        "estimated_cost_range": "$1,000 - $3,000",
        "typical_stay_hours": "4-12",
        "stat_orders": ["CBC", "BMP", "ECG", "Chest X-Ray"],
    },
    3: {
        "bed_type": "Exam Room",
        "staff_required": ["Emergency Physician", "Registered Nurse"],
        "equipment": ["Basic Monitoring", "IV Access Kit", "Point-of-Care Testing"],
        "estimated_cost_range": "$500 - $1,500",
        "typical_stay_hours": "2-8",
        "stat_orders": ["Targeted labs based on complaint"],
    },
    4: {
        "bed_type": "Exam Room",
        "staff_required": ["Physician/APP", "Registered Nurse"],
        "equipment": ["Basic Supplies"],
        "estimated_cost_range": "$200 - $800",
        "typical_stay_hours": "1-4",
        "stat_orders": ["Minimal — based on clinical need"],
    },
    5: {
        "bed_type": "Fast Track / Telehealth",
        "staff_required": ["Physician/APP"],
        "equipment": ["Basic Supplies"],
        "estimated_cost_range": "$100 - $400",
        "typical_stay_hours": "0.5-2",
        "stat_orders": ["None — clinical diagnosis"],
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# DRUG ALTERNATIVES — Safer alternatives for flagged interactions
# ═══════════════════════════════════════════════════════════════════════════════

DRUG_ALTERNATIVES = {
    "warfarin": {
        "class": "Anticoagulant",
        "alternatives": ["apixaban", "rivaroxaban", "edoxaban", "dabigatran"],
        "note": "DOACs preferred over warfarin for most indications (better safety profile, no INR monitoring needed)",
    },
    "aspirin": {
        "class": "NSAID/Antiplatelet",
        "alternatives": ["acetaminophen", "clopidogrel"],
        "note": "For pain: acetaminophen preferred. For antiplatelet: clopidogrel if aspirin contraindicated",
    },
    "ibuprofen": {
        "class": "NSAID",
        "alternatives": ["acetaminophen", "naproxen", "celecoxib"],
        "note": "Acetaminophen preferred for pain. If NSAID needed, celecoxib (COX-2 selective) has lower GI bleeding risk",
    },
    "metformin": {
        "class": "Antidiabetic",
        "alternatives": ["empagliflozin", "sitagliptin", "pioglitazone", "insulin"],
        "note": "SGLT2 inhibitors (empagliflozin) preferred if eGFR adequate. DPP-4 inhibitors for renal impairment",
    },
    "lisinopril": {
        "class": "ACE Inhibitor",
        "alternatives": ["losartan", "valsartan", "amlodipine"],
        "note": "ARBs (losartan) if ACE inhibitor cough develops. CCBs (amlodipine) as alternative class",
    },
    "omeprazole": {
        "class": "Proton Pump Inhibitor",
        "alternatives": ["pantoprazole", "famotidine", "ranitidine"],
        "note": "Pantoprazole preferred with clopidogrel (weaker CYP2C19 inhibition). H2 blockers for mild GERD",
    },
    "sertraline": {
        "class": "SSRI",
        "alternatives": ["escitalopram", "venlafaxine", "bupropion"],
        "note": "Bupropion has no serotonergic activity — safe with tramadol. Escitalopram if switching SSRI",
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# DISEASE-DRUG INTERACTIONS — Drug-disease contraindications
# ═══════════════════════════════════════════════════════════════════════════════

DISEASE_DRUG_INTERACTIONS = [
    {"disease": "Chronic Kidney Disease", "drug_class": "NSAIDs", "severity": "major", "effect": "Worsens renal function, risk of acute kidney injury", "management": "Avoid NSAIDs. Use acetaminophen or low-dose aspirin."},
    {"disease": "Chronic Kidney Disease", "drug_class": "ACE Inhibitor", "severity": "moderate", "effect": "May worsen renal function in bilateral renal artery stenosis", "management": "Monitor creatinine and potassium. Hold if AKI develops."},
    {"disease": "Chronic Kidney Disease", "drug_class": "Metformin", "severity": "major", "effect": "Risk of lactic acidosis if eGFR <30", "management": "Contraindicated if eGFR <30. Dose reduce if eGFR 30-45."},
    {"disease": "Heart Failure", "drug_class": "NSAIDs", "severity": "major", "effect": "Fluid retention, worsens heart failure, reduces diuretic efficacy", "management": "Avoid NSAIDs. Use acetaminophen for pain."},
    {"disease": "Heart Failure", "drug_class": "Calcium Channel Blocker (non-dihydropyridine)", "severity": "moderate", "effect": "Negative inotropy may worsen systolic heart failure", "management": "Avoid verapamil/diltiazem in HFrEF. Use amlodipine if CCB needed."},
    {"disease": "Asthma", "drug_class": "Beta-Blocker", "severity": "major", "effect": "Bronchospasm, worsening respiratory function", "management": "Avoid non-selective beta-blockers. Cardioselective (metoprolol) may be used cautiously."},
    {"disease": "Asthma", "drug_class": "Aspirin", "severity": "moderate", "effect": "Aspirin-exacerbated respiratory disease (AERD) in ~10% of asthmatics", "management": "Trial with caution. Use acetaminophen as first-line analgesic."},
    {"disease": "Liver Disease", "drug_class": "Acetaminophen", "severity": "moderate", "effect": "Reduced clearance, risk of hepatotoxicity at lower doses", "management": "Limit to 2g/day in liver disease. Avoid if active hepatitis or cirrhosis."},
    {"disease": "Liver Disease", "drug_class": "Statins", "severity": "moderate", "effect": "Risk of hepatotoxicity", "management": "Monitor liver enzymes. Avoid in active liver disease."},
    {"disease": "Pregnancy", "drug_class": "ACE Inhibitor", "severity": "major", "effect": "Teratogenic — renal agenesis, oligohydramnios, fetal death", "management": "Absolutely contraindicated. Switch to labetalol or nifedipine."},
    {"disease": "Pregnancy", "drug_class": "Warfarin", "severity": "major", "effect": "Teratogenic — warfarin embryopathy (nasal hypoplasia, stippled epiphyses)", "management": "Use LMWH (enoxaparin) instead. Warfarin OK in 2nd/3rd trimester for mechanical valves."},
    {"disease": "Pregnancy", "drug_class": "NSAIDs", "severity": "major", "effect": "Premature closure of ductus arteriosus, oligohydramnios, fetal renal impairment", "management": "Avoid after 20 weeks. Use acetaminophen for pain/fever."},
]
