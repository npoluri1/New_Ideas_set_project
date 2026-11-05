"""
banking_data.py — Real Banking & Financial Knowledge Base
AML rules, fraud patterns, sanctions/PEP lists, credit scoring factors,
regulatory thresholds, suspicious transaction patterns.
"""

# ═══════════════════════════════════════════════════════════════════════════════
# FRAUD DETECTION — Rules, patterns, and risk signals
# ═══════════════════════════════════════════════════════════════════════════════

FRAUD_RULES = [
    {
        "rule_id": "FR001",
        "name": "High-Value Transaction",
        "description": "Transaction exceeds normal threshold for account type",
        "threshold_amount": 10000,
        "risk_score": 25,
        "severity": "medium",
    },
    {
        "rule_id": "FR002",
        "name": "Rapid Successive Transactions",
        "description": "Multiple transactions within short time window",
        "window_minutes": 10,
        "max_transactions": 5,
        "risk_score": 30,
        "severity": "high",
    },
    {
        "rule_id": "FR003",
        "name": "Geographic Anomaly",
        "description": "Transaction from unusual location for customer",
        "risk_score": 35,
        "severity": "high",
    },
    {
        "rule_id": "FR004",
        "name": "Round Amount Pattern",
        "description": "Multiple round-number transactions (structuring indicator)",
        "min_round_transactions": 3,
        "risk_score": 20,
        "severity": "medium",
    },
    {
        "rule_id": "FR005",
        "name": "Night Transaction",
        "description": "Transaction during unusual hours (11PM-5AM local)",
        "start_hour": 23,
        "end_hour": 5,
        "risk_score": 15,
        "severity": "low",
    },
    {
        "rule_id": "FR006",
        "name": "New Payee High Value",
        "description": "First-time payee receiving high-value transfer",
        "threshold": 5000,
        "risk_score": 25,
        "severity": "medium",
    },
    {
        "rule_id": "FR007",
        "name": "Cross-Border Velocity",
        "description": "Multiple international transactions in short period",
        "window_hours": 24,
        "max_transactions": 3,
        "risk_score": 30,
        "severity": "high",
    },
    {
        "rule_id": "FR008",
        "name": "Account Takeover Indicator",
        "description": "Login from new device + high-value transaction",
        "risk_score": 40,
        "severity": "critical",
    },
    {
        "rule_id": "FR009",
        "name": "Card-Not-Present Pattern",
        "description": "Multiple failed CNP transactions followed by success",
        "max_failures_before_success": 3,
        "risk_score": 35,
        "severity": "high",
    },
    {
        "rule_id": "FR010",
        "name": "Velocity Check — Daily Limit",
        "description": "Cumulative daily transactions exceed normal pattern",
        "daily_multiplier": 3.0,
        "risk_score": 25,
        "severity": "medium",
    },
]

# ═══════════════════════════════════════════════════════════════════════════════
# AML — Suspicious Activity Patterns (SAR triggers)
# ═══════════════════════════════════════════════════════════════════════════════

AML_SUSPICIOUS_PATTERNS = [
    {
        "pattern_id": "SAR001",
        "name": "Structuring / Smurfing",
        "description": "Multiple deposits just below reporting threshold to avoid CTR",
        "threshold_usd": 10000,
        "window_days": 7,
        "min_transactions": 3,
        "risk_score": 85,
        "category": "structuring",
    },
    {
        "pattern_id": "SAR002",
        "name": "Rapid Movement of Funds",
        "description": "Funds deposited and immediately transferred out (pass-through)",
        "max_hours_between": 2,
        "risk_score": 80,
        "category": "layering",
    },
    {
        "pattern_id": "SAR003",
        "name": "Shell Company Indicator",
        "description": "Transactions involving known shell company jurisdictions",
        "high_risk_jurisdictions": [
            "BVI", "Cayman Islands", "Panama", "Seychelles", "Bermuda",
            "Jersey", "Guernsey", "Isle of Man", "Vanuatu", "Samoa",
        ],
        "risk_score": 70,
        "category": "placement",
    },
    {
        "pattern_id": "SAR004",
        "name": "Cash Intensive Business",
        "description": "Business account with unusually high cash deposits",
        "cash_ratio_threshold": 0.8,
        "risk_score": 60,
        "category": "placement",
    },
    {
        "pattern_id": "SAR005",
        "name": "Unusual Cross-Border Activity",
        "description": "Transfers to/from high-risk jurisdictions with no clear business purpose",
        "risk_score": 75,
        "category": "layering",
    },
    {
        "pattern_id": "SAR006",
        "name": "Third-Party Funding",
        "description": "Account funded by multiple unrelated third parties",
        "min_unique_funders": 5,
        "window_days": 30,
        "risk_score": 65,
        "category": "placement",
    },
    {
        "pattern_id": "SAR007",
        "name": "Dormant Account Activity",
        "description": "Sudden high activity after prolonged dormancy",
        "dormancy_days": 90,
        "risk_score": 55,
        "category": "placement",
    },
    {
        "pattern_id": "SAR008",
        "name": "Trade-Based Money Laundering",
        "description": "Over/under invoicing of goods detected",
        "price_deviation_threshold": 0.3,
        "risk_score": 75,
        "category": "layering",
    },
]

# ═══════════════════════════════════════════════════════════════════════════════
# SANCTIONS — OFAC/EU/UN Sample Lists
# ═══════════════════════════════════════════════════════════════════════════════

SANCTIONS_LIST = [
    {"entity_id": "SDN-001", "name": "Viktor Petrov", "type": "individual", "country": "RU", "program": "UKRAINE-EO13662", "score": 100},
    {"entity_id": "SDN-002", "name": "OAO Sberbank", "type": "entity", "country": "RU", "program": "RUSSIA-EO14024", "score": 100},
    {"entity_id": "SDN-003", "name": "Bank of Kunlun", "type": "entity", "country": "CN", "program": "IRAN-TRA", "score": 100},
    {"entity_id": "SDN-004", "name": "Ahmad Al-Rashid", "type": "individual", "country": "SY", "program": "SYRIA-EO13582", "score": 100},
    {"entity_id": "SDN-005", "name": "Global Trading FZCO", "type": "entity", "country": "AE", "program": "IRAN-TRA", "score": 100},
    {"entity_id": "SDN-006", "name": "DPRK Bank Representative Office", "type": "entity", "country": "KP", "program": "DPRK2", "score": 100},
    {"entity_id": "SDN-007", "name": "Mohammed Al-Fayed", "type": "individual", "country": "EG", "program": "SDGT", "score": 100},
    {"entity_id": "SDN-008", "name": "Lazare Finance S.A.", "type": "entity", "country": "PA", "program": "SDNTK", "score": 100},
]

PEP_LIST = [
    {"entity_id": "PEP-001", "name": "John Doe Minister", "type": "individual", "country": "NG", "position": "Minister of Finance", "risk_level": "high"},
    {"entity_id": "PEP-002", "name": "Maria Garcia President", "type": "individual", "country": "VE", "position": "Head of State", "risk_level": "critical"},
    {"entity_id": "PEP-003", "name": "Li Wei Senator", "type": "individual", "country": "CN", "position": "Senator", "risk_level": "high"},
    {"entity_id": "PEP-004", "name": "Aisha Bello Director", "type": "individual", "country": "NG", "position": "Central Bank Director", "risk_level": "high"},
    {"entity_id": "PEP-005", "name": "Carlos Mendez VP", "type": "individual", "country": "MX", "position": "Vice President", "risk_level": "critical"},
]

# ═══════════════════════════════════════════════════════════════════════════════
# CREDIT SCORING — FICO-like factors and weightings
# ═══════════════════════════════════════════════════════════════════════════════

CREDIT_SCORE_FACTORS = {
    "payment_history": {
        "weight": 0.35,
        "description": "Track record of on-time payments",
        "ranges": [
            {"label": "No late payments", "score": 90, "description": "All payments on time"},
            {"label": "1-2 late payments (30 days)", "score": 65, "description": "Minor delinquencies"},
            {"label": "3-5 late payments", "score": 40, "description": "Moderate delinquencies"},
            {"label": "6+ late payments or 60+ days", "score": 15, "description": "Severe delinquencies"},
            {"label": "Bankruptcy/foreclosure", "score": 0, "description": "Major derogatory events"},
        ],
    },
    "credit_utilization": {
        "weight": 0.30,
        "description": "Ratio of credit used to credit available",
        "ranges": [
            {"label": "0-10%", "score": 95, "description": "Excellent utilization"},
            {"label": "11-30%", "score": 80, "description": "Good utilization"},
            {"label": "31-50%", "score": 55, "description": "Moderate utilization"},
            {"label": "51-75%", "score": 30, "description": "High utilization"},
            {"label": "76-100%", "score": 10, "description": "Very high utilization"},
            {"label": "Over 100% (overlimit)", "score": 0, "description": "Over credit limit"},
        ],
    },
    "credit_history_length": {
        "weight": 0.15,
        "description": "Length of credit history in years",
        "ranges": [
            {"label": "20+ years", "score": 95, "description": "Very long history"},
            {"label": "10-19 years", "score": 80, "description": "Long history"},
            {"label": "5-9 years", "score": 65, "description": "Moderate history"},
            {"label": "2-4 years", "score": 45, "description": "Short history"},
            {"label": "0-1 years", "score": 25, "description": "Very short history"},
        ],
    },
    "credit_mix": {
        "weight": 0.10,
        "description": "Variety of credit types (revolving, installment, mortgage)",
        "ranges": [
            {"label": "3+ types active", "score": 90, "description": "Diverse credit mix"},
            {"label": "2 types active", "score": 70, "description": "Good mix"},
            {"label": "1 type active", "score": 45, "description": "Limited mix"},
            {"label": "No active credit", "score": 10, "description": "No credit mix"},
        ],
    },
    "new_credit_inquiries": {
        "weight": 0.10,
        "description": "Recent hard inquiries (last 12 months)",
        "ranges": [
            {"label": "0 inquiries", "score": 95, "description": "No recent inquiries"},
            {"label": "1-2 inquiries", "score": 75, "description": "Few inquiries"},
            {"label": "3-5 inquiries", "score": 45, "description": "Moderate inquiries"},
            {"label": "6+ inquiries", "score": 15, "description": "Many inquiries — credit seeking"},
        ],
    },
}

# Credit score ranges (similar to FICO)
CREDIT_SCORE_RANGES = [
    {"min": 800, "max": 850, "rating": "Exceptional", "risk_class": "A+", "approval likelihood": "very_high"},
    {"min": 740, "max": 799, "rating": "Very Good", "risk_class": "A", "approval_likelihood": "high"},
    {"min": 670, "max": 739, "rating": "Good", "risk_class": "B", "approval_likelihood": "moderate_high"},
    {"min": 580, "max": 669, "rating": "Fair", "risk_class": "C", "approval_likelihood": "moderate"},
    {"min": 300, "max": 579, "rating": "Poor", "risk_class": "D", "approval_likelihood": "low"},
]

# Debt-to-Income ratio thresholds
DTI_THRESHOLDS = [
    {"max_ratio": 0.20, "rating": "Excellent", "risk": "low"},
    {"max_ratio": 0.36, "rating": "Good", "risk": "moderate"},
    {"max_ratio": 0.43, "rating": "Acceptable", "risk": "elevated"},
    {"max_ratio": 0.50, "rating": "High", "risk": "high"},
    {"max_ratio": 1.00, "rating": "Very High", "risk": "very_high"},
]

# ═══════════════════════════════════════════════════════════════════════════════
# HIGH-RISK COUNTRIES — FATF Grey/Black List + sanctions
# ═══════════════════════════════════════════════════════════════════════════════

HIGH_RISK_COUNTRIES = {
    "blacklist": [
        {"code": "KP", "name": "North Korea", "reason": "Nuclear proliferation, UN sanctions"},
        {"code": "IR", "name": "Iran", "reason": "Nuclear program, OFAC sanctions"},
        {"code": "MM", "name": "Myanmar", "reason": "Military junta, human rights"},
        {"code": "SY", "name": "Syria", "reason": "Conflict, OFAC sanctions"},
    ],
    "greylist": [
        {"code": "PK", "name": "Pakistan", "reason": "FATF grey list — terror financing"},
        {"code": "MY", "name": "Malaysia", "reason": "FATF grey list — AML deficiencies"},
        {"code": "TH", "name": "Thailand", "reason": "FATF grey list — AML deficiencies"},
        {"code": "NG", "name": "Nigeria", "reason": "FATF grey list — terror financing"},
        {"code": "PH", "name": "Philippines", "reason": "FATF grey list — AML deficiencies"},
        {"code": "ZA", "name": "South Africa", "reason": "FATF grey list — AML deficiencies"},
        {"code": "LB", "name": "Lebanon", "reason": "FATF grey list — terror financing"},
    ],
}

# ═══════════════════════════════════════════════════════════════════════════════
# REGULATORY THRESHOLDS — CTR, SAR filing requirements
# ═══════════════════════════════════════════════════════════════════════════════

REGULATORY_THRESHOLDS = {
    "ctr_threshold_usd": 10000,
    "sar_filing_days": 30,
    "ctr_filing_days": 15,
    "record_retention_years": 5,
    "large_transaction_threshold_usd": 25000,
    "wire_transfer_threshold_usd": 3000,
    "international_wire_threshold_usd": 3000,
}

# ═══════════════════════════════════════════════════════════════════════════════
# KYC DOCUMENT TYPES — Validation rules
# ═══════════════════════════════════════════════════════════════════════════════

KYC_DOCUMENT_TYPES = [
    {"type": "passport", "name": "Passport", "validity_years": 10, "fields": ["full_name", "nationality", "date_of_birth", "passport_number", "expiry_date", "photo"]},
    {"type": "drivers_license", "name": "Driver's License", "validity_years": 8, "fields": ["full_name", "address", "date_of_birth", "license_number", "expiry_date"]},
    {"type": "national_id", "name": "National ID Card", "validity_years": 10, "fields": ["full_name", "nationality", "date_of_birth", "id_number", "expiry_date"]},
    {"type": "utility_bill", "name": "Utility Bill", "validity_months": 3, "fields": ["name", "address", "date", "utility_company"]},
    {"type": "bank_statement", "name": "Bank Statement", "validity_months": 3, "fields": ["name", "account_number", "statement_period", "balance"]},
    {"type": "tax_return", "name": "Tax Return", "validity_years": 1, "fields": ["name", "tax_id", "filing_year", "income"]},
]

# ═══════════════════════════════════════════════════════════════════════════════
# TRANSACTION CATEGORIES — For classification
# ═══════════════════════════════════════════════════════════════════════════════

TRANSACTION_CATEGORIES = {
    "retail": ["Walmart", "Target", "Amazon", "Costco", "Best Buy", "Home Depot", "Lowe's"],
    "grocery": ["Kroger", "Safeway", "Whole Foods", "Trader Joe's", "Aldi"],
    "food_restaurant": ["McDonald's", "Starbucks", "Chipotle", "Subway", "Dominos"],
    "gas_transport": ["Shell", "BP", "Chevron", "Exxon", "Uber", "Lyft"],
    "utilities": ["Electric Company", "Water Authority", "Gas Company", "Internet Provider"],
    "healthcare": ["Hospital", "Pharmacy", "Medical Center", "Dental Office"],
    "entertainment": ["Netflix", "Spotify", "Disney+", "Movie Theater", "Gym"],
    "travel": ["Airline", "Hotel", "Car Rental", "Travel Agency"],
    "financial": ["Bank Transfer", "Investment", "Insurance", "Loan Payment"],
    "high_risk": ["Wire Transfer", "Money Order", "Cashier's Check", "Cryptocurrency Exchange", "Casino"],
}
