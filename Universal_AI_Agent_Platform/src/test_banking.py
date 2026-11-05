"""Test all Banking AI features with real assertions."""
import sys
sys.path.insert(0, ".")

from banking import (
    FraudDetectionEngine, KYCEngine, AMLTransactionMonitor,
    CreditScoringEngine, TransactionAnomalyDetector, ComplianceEngine,
    FraudCheckRequest, Transaction, KYCRequest, AMLTransactionRequest,
    CreditScoreRequest, AnomalyRequest, ComplianceCheckRequest,
)


def test_fraud_detection():
    print("=" * 60)
    print("TEST 1: FRAUD DETECTION ENGINE")
    print("=" * 60)
    engine = FraudDetectionEngine()

    # Test critical fraud: new device + high value + international
    req = FraudCheckRequest(
        transaction=Transaction(
            account_id="ACC-001", amount=15000, type="wire",
            counterparty="Offshore Corp", counterparty_country="PA",
            device_id="DEVICE-NEW-XYZ", channel="online",
            is_international=True, timestamp="2026-07-20T02:30:00",
        ),
        account_age_days=30,
        avg_monthly_transactions=5,
        avg_transaction_amount=200,
        recent_transactions=[
            {"amount": 9500, "counterparty": "Shell Co A", "is_international": True},
            {"amount": 9800, "counterparty": "Shell Co B", "is_international": True},
            {"amount": 9200, "counterparty": "Shell Co C", "is_international": True},
        ],
        known_devices=["DEVICE-OLD-ABC"],
        known_countries=["US"],
    )
    result = engine.score(req)
    print(f"  Fraud Score: {result['fraud_score']}/100")
    print(f"  Risk Level: {result['risk_level']}")
    print(f"  Recommendation: {result['recommendation']}")
    print(f"  Rules Triggered: {result['rules_triggered']}")
    print(f"  Requires 2FA: {result['requires_2fa']}")
    assert result["fraud_score"] >= 70, f"Expected high fraud score, got {result['fraud_score']}"
    assert result["recommendation"] in ("BLOCK", "HOLD_FOR_REVIEW")
    assert result["rules_triggered"] >= 3
    print("  PASS\n")

    # Test low-risk transaction
    low_req = FraudCheckRequest(
        transaction=Transaction(
            account_id="ACC-002", amount=45, type="debit",
            merchant_name="Starbucks", channel="pos",
            timestamp="2026-07-20T12:30:00",
        ),
        avg_monthly_transactions=30,
        avg_transaction_amount=35,
        known_devices=["DEVICE-001"],
        known_countries=["US"],
        recent_transactions=[
            {"amount": 25, "counterparty": "Amazon"},
            {"amount": 50, "counterparty": "Target"},
        ],
    )
    low_result = engine.score(low_req)
    print(f"  Low-risk Score: {low_result['fraud_score']}/100")
    assert low_result["fraud_score"] < 25, f"Expected low fraud score, got {low_result['fraud_score']}"
    assert low_result["recommendation"] == "APPROVE"
    print("  PASS (low-risk)\n")
    return True


def test_kyc():
    print("=" * 60)
    print("TEST 2: KYC / IDENTITY VERIFICATION")
    print("=" * 60)
    engine = KYCEngine()

    # Test clean customer
    clean = engine.verify(KYCRequest(
        full_name="Jane Smith", nationality="US", country_of_residence="US",
        document_type="passport", document_number="AB1234567",
        occupation="software engineer", annual_income=120000,
        source_of_funds="employment", pep_declared=False,
    ))
    print(f"  Clean customer: risk={clean['risk_score']}, decision={clean['decision']}")
    assert clean["risk_score"] < 25
    assert clean["decision"] == "APPROVED"
    assert clean["sanctions_cleared"] is True
    print("  PASS (clean)\n")

    # Test sanctions match
    sanctions = engine.verify(KYCRequest(
        full_name="Viktor Petrov", nationality="RU", country_of_residence="RU",
        sanctions_screen=True,
    ))
    print(f"  Sanctions match: risk={sanctions['risk_score']}, flags={sanctions['flags']}")
    assert sanctions["risk_score"] >= 80
    assert "SANCTIONS_MATCH" in sanctions["flags"]
    assert sanctions["decision"] == "REJECT"
    print("  PASS (sanctions)\n")

    # Test PEP match
    pep = engine.verify(KYCRequest(
        full_name="John Doe Minister", nationality="NG", country_of_residence="NG",
        occupation="politician", annual_income=50000,
    ))
    print(f"  PEP match: risk={pep['risk_score']}, flags={pep['flags']}")
    assert pep["risk_score"] >= 40
    assert "PEP_MATCH" in pep["flags"]
    print("  PASS (PEP)\n")

    # Test high-risk country
    hr = engine.verify(KYCRequest(
        full_name="Random Person", nationality="KP", country_of_residence="KP",
    ))
    print(f"  High-risk country: risk={hr['risk_score']}, flags={hr['flags']}")
    assert hr["risk_score"] >= 30
    assert "HIGH_RISK_COUNTRY" in hr["flags"]
    print("  PASS (high-risk country)\n")
    return True


def test_aml():
    print("=" * 60)
    print("TEST 3: AML TRANSACTION MONITORING")
    print("=" * 60)
    engine = AMLTransactionMonitor()

    # Test structuring pattern
    struct_txns = [
        Transaction(account_id="A1", amount=9500, type="credit", counterparty=f"Sender{i}", timestamp=f"2026-07-{10+i:02d}T10:00:00")
        for i in range(5)
    ]
    result = engine.analyze(AMLTransactionRequest(
        account_id="A1", transactions=struct_txns, account_type="individual",
    ))
    print(f"  Structuring: alerts={result['alerts_triggered']}, patterns={result['patterns_detected']}")
    print(f"  Risk: {result['aggregate_risk_score']}, SAR required: {result['sar_filing_required']}")
    assert result["alerts_triggered"] >= 1
    assert "structuring" in result["patterns_detected"]
    assert result["sar_filing_required"] is True
    print("  PASS (structuring)\n")

    # Test layering (pass-through)
    layer_txns = [
        Transaction(account_id="A2", amount=50000, type="credit", counterparty="Source", timestamp="2026-07-15T09:00:00"),
        Transaction(account_id="A2", amount=48000, type="wire", counterparty="Destination", timestamp="2026-07-15T10:00:00"),
    ]
    layer_result = engine.analyze(AMLTransactionRequest(
        account_id="A2", transactions=layer_txns, account_type="individual",
    ))
    print(f"  Layering: patterns={layer_result['patterns_detected']}")
    assert "layering" in layer_result["patterns_detected"]
    print("  PASS (layering)\n")

    # Test high-risk jurisdiction
    intl_txns = [
        Transaction(account_id="A3", amount=5000, type="wire", counterparty="Korean Co", counterparty_country="KP", timestamp="2026-07-15T09:00:00"),
    ]
    intl_result = engine.analyze(AMLTransactionRequest(
        account_id="A3", transactions=intl_txns, account_type="business",
    ))
    print(f"  High-risk jurisdiction: patterns={intl_result['patterns_detected']}")
    assert "high_risk_jurisdiction" in intl_result["patterns_detected"]
    print("  PASS (jurisdiction)\n")

    # Test SAR draft generation
    assert "sar_draft" in result, "SAR draft should be generated for high-risk cases"
    assert result["sar_draft"]["sar_type"] == "initial"
    assert len(result["sar_draft"]["narrative"]) > 0
    print(f"  SAR Draft: {result['sar_draft']['narrative'][:100]}...")
    print("  PASS (SAR draft)\n")
    return True


def test_credit_scoring():
    print("=" * 60)
    print("TEST 4: CREDIT SCORING ENGINE")
    print("=" * 60)
    engine = CreditScoringEngine()

    # Test excellent credit
    excellent = engine.score(CreditScoreRequest(
        payment_history="excellent", num_late_payments_30=0,
        total_credit_limit=50000, total_credit_used=3000,
        credit_history_years=15, num_active_accounts=5,
        account_types=["revolving", "installment", "mortgage"],
        num_hard_inquiries_12m=0, annual_income=150000,
        monthly_debt_payments=2000,
    ))
    print(f"  Excellent credit: score={excellent['credit_score']}, rating={excellent['rating']}")
    print(f"  DTI: {excellent['dti_ratio']}, DTI rating: {excellent['dti_rating']}")
    assert excellent["credit_score"] >= 750, f"Expected 750+, got {excellent['credit_score']}"
    assert excellent["rating"] in ("Exceptional", "Very Good")
    print("  PASS (excellent)\n")

    # Test poor credit
    poor = engine.score(CreditScoreRequest(
        payment_history="very_poor", num_late_payments_30=5,
        num_late_payments_60=3, num_late_payments_90=2,
        has_bankruptcy=False,
        total_credit_limit=10000, total_credit_used=9500,
        credit_history_years=2, num_active_accounts=1,
        account_types=["revolving"],
        num_hard_inquiries_12m=8, annual_income=35000,
        monthly_debt_payments=1800,
    ))
    print(f"  Poor credit: score={poor['credit_score']}, rating={poor['rating']}")
    assert poor["credit_score"] <= 550, f"Expected <=550, got {poor['credit_score']}"
    assert poor["rating"] in ("Poor", "Fair")
    assert len(poor["improvement_suggestions"]) > 0
    print(f"  Suggestions: {len(poor['improvement_suggestions'])}")
    print("  PASS (poor)\n")

    # Test bankruptcy impact
    bk = engine.score(CreditScoreRequest(
        payment_history="very_poor", has_bankruptcy=True,
        total_credit_limit=5000, total_credit_used=4800,
        credit_history_years=1, num_active_accounts=1,
        account_types=["revolving"],
        num_hard_inquiries_12m=3,
    ))
    print(f"  Bankruptcy: score={bk['credit_score']}, payment factor={bk['factor_scores']['payment_history']['score']}")
    assert bk["factor_scores"]["payment_history"]["score"] == 0
    assert bk["credit_score"] <= 400
    print("  PASS (bankruptcy)\n")
    return True


def test_anomaly_detection():
    print("=" * 60)
    print("TEST 5: TRANSACTION ANOMALY DETECTION")
    print("=" * 60)
    engine = TransactionAnomalyDetector()

    # Create transactions with one clear outlier
    normal_amounts = [25, 35, 42, 28, 31, 38, 45, 29, 33, 40]
    txns = [
        Transaction(account_id="A1", amount=a, type="debit", merchant_name=f"Store{i}",
                    timestamp=f"2026-07-{10 + i // 3:02d}T{12 + i % 5}:00:00")
        for i, a in enumerate(normal_amounts)
    ]
    # Add one extreme outlier
    txns.append(Transaction(
        account_id="A1", amount=9999, type="debit", merchant_name="Suspicious Shop",
        timestamp="2026-07-20T14:00:00",
    ))

    result = engine.analyze(txns, "A1")
    print(f"  Transactions: {result['transactions_analyzed']}")
    print(f"  Amount stats: mean={result['amount_stats']['mean']}, std={result['amount_stats']['std_dev']}")
    print(f"  Anomalies: {result['anomalies_found']}, rate={result['overall_anomaly_rate']}%")
    assert result["anomalies_found"] >= 1, "Should detect the 9999 outlier"
    assert result["amount_stats"]["mean"] > 0
    assert result["amount_stats"]["std_dev"] > 0
    print("  PASS\n")
    return True


def test_compliance():
    print("=" * 60)
    print("TEST 6: REGULATORY COMPLIANCE")
    print("=" * 60)
    engine = ComplianceEngine()

    # Test compliant account
    clean = engine.check(ComplianceCheckRequest(
        account_id="A1",
        transactions=[
            Transaction(account_id="A1", amount=500, type="debit"),
            Transaction(account_id="A1", amount=300, type="credit"),
        ],
        account_balance=10000, jurisdiction="US", account_type="individual",
    ))
    print(f"  Compliant: status={clean['overall_status']}, violations={len(clean['violations'])}")
    assert clean["overall_status"] == "compliant"
    print("  PASS (compliant)\n")

    # Test CTR-required transactions
    ctr = engine.check(ComplianceCheckRequest(
        account_id="A2",
        transactions=[
            Transaction(account_id="A2", amount=15000, type="cash"),
            Transaction(account_id="A2", amount=12000, type="cash"),
        ],
        account_balance=5000, jurisdiction="US",
    ))
    print(f"  CTR required: filings={len(ctr['filing_requirements'])}")
    assert len(ctr["filing_requirements"]) >= 1
    print("  PASS (CTR)\n")

    # Test sanctioned jurisdiction
    sanction = engine.check(ComplianceCheckRequest(
        account_id="A3", jurisdiction="IR",
    ))
    print(f"  Sanctioned: status={sanction['overall_status']}, violations={sanction['violations']}")
    assert sanction["overall_status"] == "non_compliant"
    assert any(v["severity"] == "critical" for v in sanction["violations"])
    print("  PASS (sanction)\n")

    # Test high-risk customer with high volume
    hr_vol = engine.check(ComplianceCheckRequest(
        account_id="A4",
        transactions=[
            Transaction(account_id="A4", amount=30000, type="wire"),
            Transaction(account_id="A4", amount=25000, type="wire"),
        ],
        customer_risk_rating="high",
    ))
    print(f"  High-risk volume: violations={len(hr_vol['violations'])}")
    assert len(hr_vol["violations"]) >= 1
    print("  PASS (high-risk volume)\n")
    return True


def main():
    passed = 0
    total = 6
    tests = [
        ("Fraud Detection", test_fraud_detection),
        ("KYC Verification", test_kyc),
        ("AML Monitoring", test_aml),
        ("Credit Scoring", test_credit_scoring),
        ("Anomaly Detection", test_anomaly_detection),
        ("Compliance Check", test_compliance),
    ]
    for name, fn in tests:
        try:
            if fn():
                passed += 1
        except Exception as e:
            print(f"  FAIL: {e}\n")
    print("=" * 60)
    print(f"RESULTS: {passed}/{total} TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
