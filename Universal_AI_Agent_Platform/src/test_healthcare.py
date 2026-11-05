"""Test all Healthcare AI features with real assertions."""
import asyncio
import sys
sys.path.insert(0, ".")

from healthcare import (
    TriageEngine, VitalSignsEngine, DrugInteractionEngine,
    ClinicalTrialMatcher, MedicalCodingEngine, HIPAAPiiMasker, MedicalRAGEngine,
    TriageRequest, VitalSigns, VitalAnalysisRequest, DrugCheckRequest,
    ClinicalTrialMatchRequest, DocumentAnalyzeRequest, PIIMaskRequest, HealthQueryRequest,
)

async def test_all():
    passed = 0
    total = 7

    # TEST 1: Triage
    print("=" * 60)
    print("TEST 1: PATIENT TRIAGE (ESI)")
    print("=" * 60)
    engine = TriageEngine()
    req = TriageRequest(
        age=67, gender="M",
        chief_complaint="chest pain with shortness of breath",
        symptoms=["chest_pain", "shortness_of_breath", "dizziness"],
        vital_signs=VitalSigns(
            heart_rate=112, blood_pressure_systolic=88,
            blood_pressure_diastolic=52, oxygen_saturation=89,
            temperature=37.8, respiratory_rate=28,
        ),
        medical_history=["diabetes", "heart failure"],
        current_medications=["metformin", "lisinopril"],
        onset_hours=0.5, pain_scale=9,
    )
    result = engine.assess(req)
    esi = result["esi_level"]
    print(f"  ESI Level: {esi} - {result['esi_name']}")
    print(f"  Reasons: {result['assessment_reasons']}")
    print(f"  Wait: {result['target_wait_minutes']} min")
    print(f"  Risk flags: {result['risk_flags']}")
    print(f"  Actions: {len(result['immediate_actions'])} items")
    assert esi <= 2, f"Expected ESI 1-2, got {esi}"
    print("  PASS\n")
    passed += 1

    # TEST 2: Vitals
    print("=" * 60)
    print("TEST 2: VITAL SIGNS ANALYSIS")
    print("=" * 60)
    ve = VitalSignsEngine()
    vr = ve.analyze(
        VitalSigns(
            heart_rate=42, blood_pressure_systolic=75,
            blood_pressure_diastolic=45, oxygen_saturation=87,
            temperature=40.5, respiratory_rate=32, blood_glucose=380,
        ), patient_age=72,
    )
    print(f"  Status: {vr['overall_status']}")
    print(f"  Critical: {vr['critical_findings']}")
    print(f"  Org dysfunction score: {vr['simplified_organ_dysfunction_score']}")
    assert vr["overall_status"] == "critical"
    assert vr["simplified_organ_dysfunction_score"] >= 2
    print("  PASS\n")
    passed += 1

    # TEST 3: Drug Interactions
    print("=" * 60)
    print("TEST 3: DRUG INTERACTION CHECKER")
    print("=" * 60)
    de = DrugInteractionEngine()
    dresult = de.check(DrugCheckRequest(
        medications=["warfarin", "aspirin", "ibuprofen"],
        patient_age=68, kidney_function="mild_impairment",
    ))
    print(f"  Risk: {dresult['risk_level']}")
    print(f"  Interactions: {dresult['interaction_count']}")
    for i in dresult["interactions"]:
        print(f"    [{i['severity']}] {i['drug_a']} + {i['drug_b']}")
    print(f"  Disease interactions: {len(dresult['disease_interactions'])}")
    assert dresult["interaction_count"] >= 2
    print("  PASS\n")
    passed += 1

    # TEST 4: Clinical Trial Matching
    print("=" * 60)
    print("TEST 4: CLINICAL TRIAL MATCHING")
    print("=" * 60)
    cm = ClinicalTrialMatcher()
    cr = cm.match(ClinicalTrialMatchRequest(
        age=55, gender="M",
        diagnoses=["Non-Small Cell Lung Cancer"],
        cancer_stage="IV", ecog_status=1,
        prior_therapies=[],
        lab_values={"absolute_neutrophil_count": 3000, "platelet_count": 180000, "hemoglobin": 11.5},
    ))
    print(f"  Screened: {cr['total_trials_screened']}")
    print(f"  Eligible: {cr['potentially_eligible_count']}")
    for m in cr["all_matches"]:
        print(f"    {m['trial_id']}: score={m['match_score']}, eligible={m['potentially_eligible']}")
    assert cr["potentially_eligible_count"] >= 1
    print("  PASS\n")
    passed += 1

    # TEST 5: Medical Document Analysis
    print("=" * 60)
    print("TEST 5: DOCUMENT ANALYSIS (ICD-10 + SNOMED)")
    print("=" * 60)
    me = MedicalCodingEngine()
    dr = me.analyze_document(DocumentAnalyzeRequest(
        document_text=(
            "Patient presents with chest pain and shortness of breath. "
            "HR 112, BP 88/52, SpO2 89%. History of type 2 diabetes. "
            "Medications: metformin, lisinopril, aspirin. "
            "Temperature 38.5. Confusion noted."
        ),
        document_type="clinical_note",
    ))
    print(f"  Symptoms: {dr['extracted_symptoms']}")
    print(f"  ICD-10: {len(dr['matched_icd10_codes'])} codes")
    for icd in dr["matched_icd10_codes"][:3]:
        print(f"    {icd['code']}: {icd['description']} (conf={icd['confidence']:.2f})")
    print(f"  SNOMED: {len(dr['matched_snomed_findings'])} mappings")
    print(f"  Meds: {dr['medications_mentioned']}")
    print(f"  Alerts: {len(dr['clinical_alerts'])}")
    assert len(dr["matched_icd10_codes"]) > 0
    assert len(dr["matched_snomed_findings"]) > 0
    print("  PASS\n")
    passed += 1

    # TEST 6: PII Masking
    print("=" * 60)
    print("TEST 6: HIPAA PII MASKING")
    print("=" * 60)
    pi = HIPAAPiiMasker()
    pr = pi.mask(PIIMaskRequest(
        text=(
            "Patient John Smith, DOB 03/15/1958, SSN 123-45-6789, MRN 00012345. "
            "Phone (555) 123-4567, email john.smith@hospital.com. "
            "Address 123 Main Street, Springfield 62701. "
            "Patient ID PT-98765. NPI 1234567890."
        ),
        mask_strategy="replace",
    ))
    print(f"  PHI detected: {pr['total_phi_detected']}")
    for f in pr["phi_breakdown"]:
        print(f"    [{f['risk_level']}] {f['type']}: {f['count']}x")
    print(f"  HIPAA compliant: {pr['hipaa_compliance']['compliant']}")
    masked = pr["masked_text"]
    assert "John Smith" not in masked
    assert "123-45-6789" not in masked
    print(f"  Masked: {masked[:100]}...")
    print("  PASS\n")
    passed += 1

    # TEST 7: Medical RAG
    print("=" * 60)
    print("TEST 7: MEDICAL RAG QUERY")
    print("=" * 60)
    rg = MedicalRAGEngine()
    rr = rg.query(HealthQueryRequest(query="How to treat sepsis in emergency department"))
    print(f"  Docs: {rr['documents_retrieved']}")
    print(f"  Answer (200 chars): {rr['answer'][:200]}")
    print(f"  Sources: {[s['topic'] for s in rr['sources']]}")
    assert rr["documents_retrieved"] > 0
    print("  PASS\n")
    passed += 1

    print("=" * 60)
    print(f"RESULTS: {passed}/{total} TESTS PASSED")
    print("=" * 60)

asyncio.run(test_all())
