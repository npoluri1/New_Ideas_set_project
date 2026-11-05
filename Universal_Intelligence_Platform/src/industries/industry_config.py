"""
industry_config.py — Compact configuration for 30 Industry Verticals.
Each industry has 6-10 categories, each category has 10-15 features.
Features are generated dynamically from category templates.
Total: 3,000+ real-time features across all verticals.
"""

# Feature type templates per category domain
FEATURE_TEMPLATES = {
    "pipeline": {
        "feature_types": ["chart", "stream", "table", "action", "alert", "metric", "toggle", "workflow", "editor", "calendar", "gauge", "dashboard", "report", "test", "diff"],
        "realtime_ratio": 0.7,
    },
    "management": {
        "feature_types": ["table", "dashboard", "chart", "action", "workflow", "metric", "alert", "stream", "calendar", "editor", "toggle", "gauge", "report"],
        "realtime_ratio": 0.5,
    },
    "analytics": {
        "feature_types": ["chart", "dashboard", "metric", "gauge", "stream", "alert", "report", "table"],
        "realtime_ratio": 0.8,
    },
    "automation": {
        "feature_types": ["action", "workflow", "stream", "alert", "toggle", "calendar", "table", "editor"],
        "realtime_ratio": 0.6,
    },
    "security": {
        "feature_types": ["alert", "table", "action", "stream", "toggle", "metric", "workflow", "report"],
        "realtime_ratio": 0.7,
    },
    "integration": {
        "feature_types": ["action", "stream", "table", "dashboard", "workflow", "toggle", "metric"],
        "realtime_ratio": 0.6,
    },
    "content": {
        "feature_types": ["editor", "table", "action", "workflow", "calendar", "toggle", "stream", "dashboard"],
        "realtime_ratio": 0.4,
    },
    "monitoring": {
        "feature_types": ["dashboard", "stream", "chart", "metric", "alert", "gauge", "table", "action"],
        "realtime_ratio": 0.9,
    },
    "financial": {
        "feature_types": ["chart", "table", "dashboard", "metric", "report", "action", "alert", "gauge"],
        "realtime_ratio": 0.6,
    },
    "collaboration": {
        "feature_types": ["stream", "table", "action", "calendar", "editor", "dashboard", "workflow"],
        "realtime_ratio": 0.7,
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# 30 INDUSTRY VERTICALS — Compact Config
# Format: (id, name, icon, color, [(category_name, category_display, template_type, [feature_names])])
# ═══════════════════════════════════════════════════════════════════════════════

INDUSTRIES_CONFIG = [

    ("healthcare", "Healthcare & Life Sciences", "MED", "#ef4444", [
        ("clinical", "Clinical Operations", "monitoring", [
            "Patient Monitoring Dashboard", "Vital Signs Real-Time Stream", "Clinical Decision Support",
            "Medication Administration Tracking", "Lab Results Pipeline", "Radiology Image Analysis",
            "Patient Flow Management", "Bed Occupancy Optimization", "Clinical Trial Enrollment",
            "Adverse Event Reporting", "Disease Outbreak Surveillance", "Telehealth Session Analytics",
        ]),
        ("ehr", "Electronic Health Records", "content", [
            "Patient Chart Management", "Clinical Documentation", "Order Entry (CPOE)",
            "Problem List Management", "Allergy Tracking", "Immunization Records",
            "Referral Management", "Discharge Summary Automation", "Clinical Coding (ICD-10)",
            "Health Information Exchange", "Patient Portal Analytics", "Record Reconciliation",
        ]),
        ("pharma", "Pharmaceutical & Drug Development", "pipeline", [
            "Drug Discovery Pipeline", "Clinical Trial Management", "Regulatory Submission Tracker",
            "Safety Signal Detection", "Manufacturing Batch Release", "Supply Chain Serialization",
            "Patent Expiry Monitoring", "Competitive Intelligence", "Real-World Evidence Analytics",
            "Biomarker Discovery", "Formulation Development", "Quality Control Automation",
        ]),
        ("genomics", "Genomics & Precision Medicine", "analytics", [
            "Sequencing Data Analysis", "Variant Calling Pipeline", "Gene Expression Profiling",
            "Pharmacogenomics Dashboard", "Genetic Risk Scoring", "Ancestry Analysis",
            "Cancer Genomics Profiling", "Rare Disease Diagnosis Support", "Biobank Management",
            "CRISPR Guide Design", "Proteomics Data Integration", "Multi-Omics Analytics",
        ]),
        ("imaging", "Medical Imaging & Diagnostics", "analytics", [
            "X-Ray Analysis", "CT Scan Processing", "MRI Image Enhancement",
            "Ultrasound AI Assist", "Pathology Slide Analysis", "Mammography Screening",
            "PET Scan Quantification", "Image Registration & Fusion", "DICOM Management",
            "Radiology AI Model Training", "Image Quality Assurance", "Report Generation",
        ]),
        ("population", "Population Health Management", "analytics", [
            "Risk Stratification Models", "Care Gap Analysis", "Chronic Disease Management",
            "Preventive Care Tracking", "Social Determinants of Health", "Health Equity Dashboard",
            "Readmission Risk Prediction", "Care Coordination Metrics", "Outcomes Tracking",
            "Cost-per-Outcome Analysis", "Population Wellness Scoring", "Intervention Effectiveness",
        ]),
        ("compliance", "Healthcare Compliance", "security", [
            "HIPAA Compliance Monitoring", "Patient Consent Management", "Audit Trail Analysis",
            "Credential Verification", "Incident Reporting System", "Quality Metrics Dashboard",
            "Regulatory Change Tracking", "Vendor Risk Assessment", "Data Breach Response",
            "Staff Training Compliance", "Facility Inspection Tracking", "Policy Management",
        ]),
    ]),

    # ── 02. FINANCE & BANKING ──────────────────────────────────────────────

    ("finance", "Finance & Banking", "FIN", "#10b981", [
        ("trading", "Trading & Markets", "stream", [
            "Real-Time Market Data Feed", "Order Book Visualization", "Trade Execution Analytics",
            "Portfolio Risk Dashboard", "Algorithmic Trading Monitor", "Market Microstructure Analysis",
            "Spread Analysis", "Liquidity Monitoring", "High-Frequency Trade Analytics",
            "Market Making Dashboard", "Dark Pool Activity Tracking", "Cross-Asset Correlation",
        ]),
        ("lending", "Lending & Credit", "management", [
            "Loan Origination Pipeline", "Credit Scoring Dashboard", "Underwriting Automation",
            "Portfolio Risk Assessment", "Delinquency Tracking", "Collections Management",
            "Collateral Valuation", "Interest Rate Risk", "Regulatory Capital (Basel III)",
            "Stress Testing Results", "Credit Loss Forecasting", "NPL Portfolio Analytics",
        ]),
        ("payments", "Payments & Transactions", "stream", [
            "Transaction Processing Monitor", "Fraud Detection Real-Time", "Payment Reconciliation",
            "Cross-Border Payment Tracking", "SWIFT Message Monitoring", "Card Transaction Analytics",
            "Digital Wallet Performance", "Settlement & Clearing", "Chargeback Management",
            "Payment Method Analytics", "Merchant Onboarding", "PCI DSS Compliance",
        ]),
        ("wealth", "Wealth Management", "dashboard", [
            "Client Portfolio Dashboard", "Asset Allocation Analytics", "Performance Attribution",
            "Fee-Based Revenue Tracking", "Client Relationship Scoring", "Compliance Monitoring",
            "Investment Proposal Generator", "Market Outlook Dashboard", "Client Reporting Automation",
            "Goal-Based Planning", "Tax-Loss Harvesting Alerts", "Rebalancing Engine",
        ]),
        ("regtech", "Regulatory Technology", "compliance", [
            "KYC/AML Screening", "Transaction Monitoring", "Suspicious Activity Reporting",
            "Regulatory Reporting Automation", "Policy Change Management", "Audit Trail Analytics",
            "Sanctions Screening", "Beneficial Ownership Tracking", "PEP Database Monitoring",
            "Compliance Training Tracking", "Regulatory Exam Preparation", "Risk & Control Self-Assessment",
        ]),
        ("insurtech", "Insurance Technology", "financial", [
            "Policy Administration System", "Claims Processing Pipeline", "Underwriting Automation",
            "Actuarial Modeling", "Fraud Detection Engine", "Agent Commission Tracking",
            "Reinsurance Management", "Customer Self-Service Portal", "Product Configuration",
            "Rate Filing Management", "Catastrophe Modeling", "Loss Ratio Analytics",
        ]),
    ]),

    # ── 03. RETAIL & E-COMMERCE ────────────────────────────────────────────

    ("retail", "Retail & E-Commerce", "RET", "#f59e0b", [
        ("ecommerce", "E-Commerce Platform", "pipeline", [
            "Product Catalog Management", "Shopping Cart Analytics", "Checkout Conversion Funnel",
            "Payment Processing Monitor", "Inventory Availability Check", "Price Optimization Engine",
            "Recommendation Engine Dashboard", "Search Analytics", "Customer Review Management",
            "A/B Testing Framework", "Page Load Performance", "Mobile App Analytics",
        ]),
        ("inventory", "Inventory & Supply", "management", [
            "Inventory Level Dashboard", "Reorder Point Automation", "Demand Forecasting",
            "Warehouse Management", "Supplier Performance Tracking", "Purchase Order Management",
            "Stock Transfer Tracking", "Dead Stock Analysis", "ABC Classification",
            "Shrinkage & Loss Prevention", "Multi-Warehouse Balancing", "Vendor Scorecard",
        ]),
        ("pos", "Point of Sale & In-Store", "stream", [
            "POS Transaction Monitor", "Cash Register Reconciliation", "Queue Length Analytics",
            "In-Store Traffic Heatmap", "Staff Scheduling Optimization", "Planogram Compliance",
            "Shelf Stock Monitoring", "Customer Dwell Time", "Promotion Effectiveness",
            "Self-Checkout Analytics", "Loyalty Program Dashboard", "Receipt Analytics",
        ]),
        ("marketing", "Retail Marketing", "analytics", [
            "Campaign Performance Dashboard", "Email Marketing Analytics", "Social Commerce Tracking",
            "Influencer ROI Measurement", "Ad Spend Optimization", "Customer Journey Mapping",
            "Coupon & Promotion Engine", "Seasonal Demand Planning", "Brand Sentiment Analysis",
            "Competitor Price Monitoring", "Market Basket Analysis", "Geo-Targeting Analytics",
        ]),
        ("customer", "Customer Experience", "collaboration", [
            "Customer Support Ticketing", "Live Chat Analytics", "Returns & Refund Management",
            "Customer Lifetime Value", "Churn Prediction", "NPS Survey Dashboard",
            "Complaint Resolution Tracking", "Product Recommendation Feedback", "VIP Customer Program",
            "Customer Segmentation Engine", "Behavioral Analytics", "Omnichannel Engagement",
        ]),
        ("fulfillment", "Fulfillment & Logistics", "pipeline", [
            "Order Fulfillment Pipeline", "Shipping Rate Optimization", "Last-Mile Delivery Tracking",
            "Warehouse Pick-Pack-Ship", "Returns Processing", "Carrier Performance Dashboard",
            "Delivery Promise Tracking", "Route Optimization", "Package Tracking Analytics",
            "Fulfillment Cost Analysis", "Same-Day Delivery Monitor", "Cross-Docking Analytics",
        ]),
    ]),

    # ── 04. MANUFACTURING & INDUSTRIAL ────────────────────────────────────

    ("manufacturing", "Manufacturing & Industrial", "MFG", "#6366f1", [
        ("production", "Production Management", "pipeline", [
            "Production Schedule Dashboard", "Work Order Tracking", "Machine Utilization Monitor",
            "Production Yield Analytics", "Quality Control Checkpoints", "Defect Rate Tracking",
            "Downtime Analysis", "Changeover Time Optimization", "Capacity Planning",
            "BOM (Bill of Materials) Management", "Production Cost Analysis", "OEE Dashboard",
        ]),
        ("scada", "SCADA & Industrial Control", "stream", [
            "Process Variable Monitoring", "Alarm Management Dashboard", "Historian Data Analytics",
            "PLC Program Management", "Control Loop Tuning", "Safety Instrumented Systems",
            "Batch Process Monitoring", "Continuous Process Optimization", "Energy Consumption Monitoring",
            "Emissions Monitoring", "Predictive Maintenance (IoT)", "Digital Twin Dashboard",
        ]),
        ("quality", "Quality Management", "management", [
            "Non-Conformance Reporting", "CAPA (Corrective Action)", "Supplier Quality Audit",
            "Statistical Process Control", "Measurement System Analysis", "FMEA Dashboard",
            "Document Control", "Calibration Management", "Product Recall Management",
            "Customer Complaint Tracking", "Six Sigma Project Tracking", "Inspection Scheduling",
        ]),
        ("maintenance", "Maintenance & Reliability", "automation", [
            "Preventive Maintenance Scheduler", "Predictive Maintenance Analytics", "Work Order Management",
            "Spare Parts Inventory", "Asset Lifecycle Management", "Reliability Centered Maintenance",
            "Vibration Analysis Dashboard", "Thermal Imaging Analytics", "Oil Analysis Tracking",
            "MTBF/MTTR Dashboard", "Maintenance Cost Tracking", "Contractor Management",
        ]),
        ("supply", "Supply Chain Management", "management", [
            "Supplier Relationship Dashboard", "Procurement Pipeline", "Material Requirements Planning",
            "Logistics Tracking", "Customs & Trade Compliance", "Vendor Managed Inventory",
            "Supply Chain Risk Dashboard", "Total Cost of Ownership", "Strategic Sourcing",
            "Contract Management", "Goods Receipt Tracking", "Supply Chain Visibility",
        ]),
        ("compliance_mfg", "Manufacturing Compliance", "security", [
            "ISO 9001 Compliance", "ISO 14001 Environmental", "OSHA Safety Compliance",
            "FDA 21 CFR Part 11", "CE Marking Management", "Product Certification Tracking",
            "Hazardous Material Handling", "Worker Safety Monitoring", "Environmental Impact Reporting",
            "Waste Management Tracking", "Energy Efficiency Compliance", "Carbon Footprint Tracking",
        ]),
    ]),

    # ── 05. LOGISTICS & TRANSPORTATION ────────────────────────────────────

    ("logistics", "Logistics & Transportation", "LOG", "#06b6d4", [
        ("fleet", "Fleet Management", "monitoring", [
            "Vehicle GPS Tracking", "Driver Behavior Analytics", "Fuel Consumption Monitor",
            "Maintenance Schedule Dashboard", "Route Optimization Engine", "Fleet Utilization Analytics",
            "ETL Compliance Monitoring", "Accident & Incident Reporting", "Driver Scorecard",
            "Vehicle Inspection Tracking", "Fleet Cost Analysis", "Idle Time Monitoring",
        ]),
        ("warehouse", "Warehouse Operations", "pipeline", [
            "Warehouse Layout Optimization", "Pick Path Optimization", "Wave Planning Dashboard",
            "Dock Scheduling", "Labor Management System", "Slotting Optimization",
            "Cycle Count Management", "Putaway Strategy Dashboard", "Cross-Dock Operations",
            "Warehouse KPI Dashboard", "Automation Performance", "Inventory Accuracy Tracking",
        ]),
        ("shipping", "Shipping & Freight", "stream", [
            "Shipment Tracking Dashboard", "Freight Rate Comparison", "Bill of Lading Management",
            "Customs Documentation", "Container Loading Optimization", "Freight Audit & Payment",
            "Carrier Performance Scorecard", "Temperature Monitoring (Cold Chain)", "Hazmat Compliance",
            "Multi-Modal Transit Tracking", "Demurrage & Detention Tracker", "Shipping Cost Analytics",
        ]),
        ("lastmile", "Last-Mile Delivery", "stream", [
            "Delivery Route Optimization", "Driver Mobile App Analytics", "Proof of Delivery Tracking",
            "Customer Delivery Preferences", "Failed Delivery Analysis", "Delivery Time Window Management",
            "Crowdsourced Delivery Monitor", "Package Locker Analytics", "Real-Time Delivery Tracking",
            "Customer Notification System", "Delivery Proof Analytics", "Return Pickup Management",
        ]),
        ("air", "Air Freight & Aviation", "monitoring", [
            "Air Cargo Tracking", "Flight Schedule Management", "Aircraft Load Planning",
            "ULD Management", "Air Waybill Processing", "Airport Operations Dashboard",
            "Airspace Capacity Monitoring", "Fuel Management", "Crew Scheduling",
            "Maintenance Tracking", "Passenger Load Factor", "On-Time Performance Analytics",
        ]),
        ("maritime", "Maritime & Shipping", "monitoring", [
            "Vessel Tracking (AIS)", "Port Operations Dashboard", "Container Yard Management",
            "Berth Allocation Planning", "Voyage Planning & Optimization", "Cargo Manifest Management",
            "Port Terminal Analytics", "Vessel Performance Monitoring", "Ballast Water Management",
            "Port State Compliance", "Shipping Schedule Optimization", "Maritime Risk Assessment",
        ]),
    ]),

    # ── 06. EDUCATION & EDTECH ────────────────────────────────────────────

    ("education", "Education & EdTech", "EDU", "#a855f7", [
        ("lms", "Learning Management System", "content", [
            "Course Catalog Management", "Student Enrollment Dashboard", "Assignment Submission Tracker",
            "Grade Book Analytics", "Learning Path Visualization", "Quiz & Assessment Builder",
            "Discussion Forum Analytics", "Content Engagement Metrics", "Completion Rate Dashboard",
            "Certificate Generation", "Prerequisite Enforcement", "Course Evaluation Analytics",
        ]),
        ("student", "Student Information System", "management", [
            "Student Profile Management", "Attendance Tracking Dashboard", "Discipline Incident Tracking",
            "Counseling Session Management", "Parent Communication Portal", "Financial Aid Tracking",
            "Transcript Management", "Enrollment Verification", "Student Health Records",
            "Emergency Contact Management", "Student Activity Tracking", "Alumni Database Management",
        ]),
        ("analytics_ed", "Educational Analytics", "analytics", [
            "Student Performance Analytics", "Predictive Dropout Model", "Learning Outcome Measurement",
            "Teacher Effectiveness Dashboard", "Curriculum Gap Analysis", "Resource Utilization Analytics",
            "Class Size Optimization", "Test Score Distribution Analysis", "Engagement Prediction Model",
            "Institutional Research Dashboard", "Benchmark Comparison", "Learning Analytics Dashboard",
        ]),
        ("content_dev", "Content Development", "pipeline", [
            "Content Authoring Workflow", "Peer Review Management", "Content Version Control",
            "Multimedia Production Pipeline", "Accessibility Compliance Checker", "Translation Management",
            "Content Quality Scoring", "Copyright & Licensing Tracker", "Content Library Analytics",
            "Interactive Content Builder", "Assessment Item Analysis", "Content Update Scheduler",
        ]),
        ("admin", "School Administration", "management", [
            "Timetable Generation", "Room Allocation Optimization", "Staff Schedule Management",
            "Budget Tracking Dashboard", "Procurement Management", "Facility Maintenance Requests",
            "Transportation Route Planning", "Food Service Management", "Event Calendar Management",
            "Compliance Reporting", "Strategic Planning Dashboard", "Stakeholder Communication",
        ]),
        ("research", "Research & Grants", "pipeline", [
            "Grant Application Pipeline", "Research Project Tracking", "IRB Submission Management",
            "Publication & Citation Analytics", "Lab Equipment Booking", "Research Data Management",
            "Collaboration Network Mapping", "Funding Source Dashboard", "Research Impact Metrics",
            "Technology Transfer Tracking", "Ethics Compliance Monitoring", "Conference & Workshop Calendar",
        ]),
    ]),

    # ── 07. TELECOMMUNICATIONS ────────────────────────────────────────────

    ("telecom", "Telecommunications", "TEL", "#ec4899", [
        ("network", "Network Operations", "monitoring", [
            "Network Topology Dashboard", "Cell Tower Health Monitor", "Bandwidth Utilization Analytics",
            "Latency & Jitter Monitoring", "Network Capacity Planning", "Fiber Cut Detection",
            "5G Network Rollout Tracker", "Backhaul Performance", "Core Network Health",
            "CDN Performance Dashboard", "DNS Resolution Monitoring", "DDoS Attack Detection",
        ]),
        ("billing_tel", "Billing & Revenue", "financial", [
            "Real-Time Rating Engine", "Usage Metering Dashboard", "Invoice Generation Pipeline",
            "Revenue Assurance Analytics", "Interconnect Billing", "Roaming Revenue Tracking",
            "Fraud Detection (Subscription)", "Churn Revenue Impact", "ARPU Analytics",
            "Bundle Plan Optimization", "Promotion Redemption Tracking", "Payment Collection Dashboard",
        ]),
        ("crm_tel", "Customer Relationship", "collaboration", [
            "Customer Service Dashboard", "Call Center Analytics", "Ticket Resolution Tracking",
            "Customer Churn Prediction", "Net Promoter Score Tracking", "Service Level Agreement Monitoring",
            "Customer Onboarding Workflow", "Service Fault Management", "Customer Retention Campaign",
            "Upsell & Cross-Sell Analytics", "Customer Sentiment Analysis", "Agent Performance Dashboard",
        ]),
        ("provisioning", "Service Provisioning", "automation", [
            "Service Activation Pipeline", "Number Portability Management", "SIM Card Management",
            "Broadband Service Provisioning", "IPTV Service Management", "Cloud PBX Configuration",
            "SD-WAN Deployment Tracking", "IoT Device Provisioning", "Service Qualification Engine",
            "Order Orchestration", "Service Impact Analysis", "Provisioning Audit Trail",
        ]),
        ("spectrum", "Spectrum & Regulatory", "management", [
            "Spectrum Allocation Dashboard", "Frequency License Management", "Spectrum Usage Analytics",
            "Regulatory Compliance Tracking", "Tower Lease Management", "SAR Monitoring",
            "Emergency Services (E911) Compliance", "Numbering Plan Management", "Quality of Service Reporting",
            "Regulatory Filing Tracker", "Interference Detection", "Spectrum Auction Planning",
        ]),
        ("iot_tel", "IoT & Connected Devices", "stream", [
            "Device Fleet Dashboard", "IoT Data Pipeline Monitor", "Device Health Monitoring",
            "Firmware Update Management", "SIM Lifecycle Management", "Data Usage Analytics",
            "Device Authentication & Security", "API Gateway Analytics", "Edge Computing Performance",
            "Connected Vehicle Platform", "Smart City Integration", "Digital Twin Network",
        ]),
    ]),

    # ── 08. ENERGY & UTILITIES ────────────────────────────────────────────

    ("energy", "Energy & Utilities", "NRG", "#14b8a6", [
        ("grid", "Power Grid Management", "monitoring", [
            "Grid Load Balancing Dashboard", "Transformer Health Monitoring", "Substation Automation",
            "Frequency Control Analytics", "Voltage Regulation Monitor", "Grid Stability Analysis",
            "Renewable Integration Dashboard", "Demand Response Management", "Outage Management System",
            "SCADA Monitoring", "Grid Asset Health Index", "Predictive Grid Analytics",
        ]),
        ("renewable", "Renewable Energy", "analytics", [
            "Solar Farm Performance", "Wind Turbine Monitoring", "Energy Output Forecasting",
            "Weather Impact Analysis", "Panel Efficiency Tracking", "Turbine Maintenance Scheduling",
            "Battery Storage Management", "Grid Feed-In Optimization", "Carbon Offset Tracking",
            "Renewable Certificate Management", "PPA (Power Purchase Agreement) Tracker", "ROI Dashboard",
        ]),
        ("oilgas", "Oil & Gas Operations", "pipeline", [
            "Well Production Monitoring", "Pipeline Integrity Management", "Refinery Operations Dashboard",
            "Drilling Performance Analytics", "Reservoir Simulation", "Seismic Data Management",
            "HSE Compliance Dashboard", "Equipment Reliability Tracking", "Crude Oil Quality Monitoring",
            "Gas Processing Plant Analytics", "LNG Terminal Operations", "Downstream Distribution",
        ]),
        ("water", "Water & Wastewater", "monitoring", [
            "Water Quality Monitoring", "Distribution Network Analytics", "Treatment Plant Operations",
            "Leak Detection Dashboard", "Pump Station Monitoring", "Reservoir Level Tracking",
            "Billing & Consumption Analytics", "Regulatory Compliance Reporting", "Customer Meter Management",
            "Stormwater Management", "SCADA Integration Dashboard", "Capital Improvement Planning",
        ]),
        ("utility_billing", "Utility Billing & CRM", "financial", [
            "Meter Data Management", "Billing Cycle Dashboard", "Payment Processing Analytics",
            "Customer Account Management", "Rate Structure Optimization", "Demand Forecasting",
            "Revenue Recovery Analytics", "Service Order Management", "Outage Communication System",
            "Energy Efficiency Program Tracking", "Low-Income Assistance Dashboard", "Smart Meter Analytics",
        ]),
        ("nuclear", "Nuclear Operations", "security", [
            "Reactor Core Monitoring", "Radiation Safety Dashboard", "Nuclear Security Systems",
            "Waste Management Tracking", "Emergency Response Planning", "Regulatory Compliance (NRC)",
            "Fuel Cycle Management", "Worker Dosimetry Tracking", "Maintenance Outage Planning",
            "Decommissioning Project Management", "Spent Fuel Pool Monitoring", "Containment Integrity",
        ]),
    ]),

    # ── 09. MEDIA & ENTERTAINMENT ─────────────────────────────────────────

    ("media", "Media & Entertainment", "MED", "#f97316", [
        ("streaming", "Streaming Platform", "stream", [
            "Content Delivery Analytics", "Viewer Engagement Dashboard", "Recommendation Engine Metrics",
            "Video Quality Monitoring (QoE)", "Subscriber Growth Analytics", "Content Performance Ranking",
            "Ad Insertion Analytics", "CDN Performance Dashboard", "A/B Test Results",
            "Content Acquisition ROI", "Regional Viewing Patterns", "Device Usage Analytics",
        ]),
        ("production", "Content Production", "pipeline", [
            "Production Schedule Dashboard", "Budget Tracking System", "Casting & Talent Management",
            "Script Development Pipeline", "Post-Production Workflow", "VFX Production Tracking",
            "Music Licensing Management", "Location Scouting Dashboard", "Equipment Inventory",
            "Crew Management System", "Dailies Review Platform", "Delivery Compliance Tracker",
        ]),
        ("advertising", "Ad Sales & Revenue", "financial", [
            "Ad Inventory Management", "CPM/CPC Analytics Dashboard", "Campaign Performance Tracking",
            "Ad Yield Optimization", "Programmatic Ad Exchange", "Sponsorship Management",
            "Cross-Platform Ad Attribution", "Revenue Forecasting", "Advertiser Relationship Dashboard",
            "Ad Quality Monitoring", "Brand Safety Analytics", "Ad Load Optimization",
        ]),
        ("distribution", "Content Distribution", "pipeline", [
            "Distribution Rights Management", "Windowing Strategy Dashboard", "Theater Release Tracking",
            "Digital Release Pipeline", "International Distribution", "DRM & Content Protection",
            "Syndication Management", "Catalog Metadata Management", "Content Localization Pipeline",
            "Platform Submission Tracker", "Piracy Detection Dashboard", "Content Lifecycle Analytics",
        ]),
        ("audience", "Audience Analytics", "analytics", [
            "Audience Demographics Dashboard", "Sentiment Analysis Pipeline", "Social Media Monitoring",
            "Fan Engagement Analytics", "Market Research Dashboard", "Competitive Benchmarking",
            "Trend Prediction Engine", "Influencer Partnership Tracking", "Event Attendance Analytics",
            "Merchandise Sales Analytics", "Content Rating Analysis", "Audience Segmentation Engine",
        ]),
        ("gaming", "Gaming & Interactive", "stream", [
            "Player Behavior Analytics", "Game Economy Dashboard", "Live Ops Event Tracking",
            "In-App Purchase Analytics", "Player Retention Dashboard", "Cheat Detection System",
            "Multiplayer Matchmaking Analytics", "Server Performance Monitor", "User Generated Content Moderation",
            "Achievement & Progression Analytics", "Virtual Economy Balancing", "Cross-Platform Play Analytics",
        ]),
    ]),

    # ── 10. PROFESSIONAL SERVICES ─────────────────────────────────────────

    ("professional_services", "Professional Services", "PRO", "#8b5cf6", [
        ("projects", "Project Management", "management", [
            "Project Portfolio Dashboard", "Resource Allocation Tracker", "Milestone & Deliverable Tracking",
            "Budget vs Actual Analytics", "Risk Register Dashboard", "Change Request Management",
            "Timesheet Analytics", "Project Health Scorecard", "Stakeholder Communication Hub",
            "Gantt Chart & Timeline", "Critical Path Analysis", "Project Post-Mortem Analytics",
        ]),
        ("consulting", "Consulting Delivery", "workflow", [
            "Engagement Pipeline Dashboard", "Consultant Utilization Tracker", "Deliverable Review Workflow",
            "Client Satisfaction Tracking", "Knowledge Transfer Management", "Proposal Development Tracker",
            "Competency Matrix", "Industry Expertise Mapping", "Client Account Health Score",
            "Engagement Profitability Analysis", "Methodology Compliance", "Thought Leadership Pipeline",
        ]),
        ("legal_ps", "Legal & Compliance", "management", [
            "Contract Lifecycle Management", "Matter Management Dashboard", "Legal Spend Analytics",
            "eDiscovery Pipeline", "Compliance Monitoring Dashboard", "Policy Management System",
            "Risk Assessment Matrix", "Regulatory Change Tracker", "Audit Management",
            "IP Portfolio Management", "Litigation Hold Tracking", "Legal Hold Analytics",
        ]),
        ("talent", "Talent & People", "collaboration", [
            "Recruitment Pipeline Dashboard", "Candidate Scorecard", "Onboarding Workflow",
            "Performance Review Analytics", "Skills Gap Analysis", "Succession Planning Dashboard",
            "Employee Engagement Tracking", "Learning & Development Portal", "Compensation Benchmarking",
            "Diversity & Inclusion Metrics", "Workforce Planning Analytics", "Exit Interview Analysis",
        ]),
        ("finance_ps", "Financial Management", "financial", [
            "Revenue Recognition Dashboard", "WIP (Work-in-Progress) Analytics", "Billing & Collections",
            "Profitability by Engagement", "Cash Flow Forecasting", "Budget Planning Dashboard",
            "Expense Management", "Partner Compensation Analytics", "Client Aging Report",
            "Financial KPI Dashboard", "Tax Compliance Tracking", "Audit Preparation Dashboard",
        ]),
        ("knowledge", "Knowledge Management", "content", [
            "Knowledge Base Search Analytics", "Document Template Library", "Best Practice Repository",
            "Lessons Learned Database", "Expert Directory", "Competency Framework",
            "Proposal & Pitch Library", "Client Case Study Database", "Training Material Repository",
            "Industry Research Portal", "Regulatory Update Feed", "Competitive Intelligence Hub",
        ]),
    ]),

    # ── 11. CONSTRUCTION & INFRASTRUCTURE ─────────────────────────────────

    ("construction", "Construction & Infrastructure", "CON", "#78716c", [
        ("project_con", "Project Planning & Control", "management", [
            "Construction Schedule (CPM)", "Resource Loading Dashboard", "Cost Control Analytics",
            "RFI (Request for Information) Tracker", "Submittal Management", "Change Order Tracking",
            "Progress Photo Documentation", "Daily Report Analytics", "Weather Impact Assessment",
            "Critical Path Method Dashboard", "Earned Value Analytics", "Milestone Tracking",
        ]),
        ("safety", "Safety & Compliance", "security", [
            "Safety Incident Reporting", "Toolbox Talk Tracking", "PPE Compliance Monitoring",
            "Near-Miss Reporting Dashboard", "Safety Inspection Scheduling", "Certification Tracking",
            "Hazard Identification System", "Emergency Response Plan", "Safety Training Analytics",
            "Regulatory Compliance Dashboard", "Environmental Monitoring", "Waste Management Tracking",
        ]),
        ("bim", "Building Information Modeling", "dashboard", [
            "BIM Model Version Control", "Clash Detection Dashboard", "Quantity Takeoff Analytics",
            "4D Schedule Visualization", "5D Cost Integration", "Design Change Tracking",
            "Multi-Discipline Coordination", "LOD (Level of Development) Tracking", "BIM Execution Plan",
            "Federated Model Management", "Construction Simulation", "As-Built Documentation",
        ]),
        ("procurement_con", "Procurement & Materials", "pipeline", [
            "Material Procurement Pipeline", "Supplier Bid Management", "Purchase Order Tracking",
            "Delivery Schedule Management", "Material Testing & QC", "Inventory Management",
            "Equipment Rental Tracking", "Subcontractor Qualification", "Vendor Payment Tracking",
            "Material Price Fluctuation Analytics", "Logistics Coordination", "Waste Reduction Analytics",
        ]),
        ("field", "Field Operations", "stream", [
            "Site Activity Dashboard", "Equipment Utilization Tracking", "Labor Productivity Analytics",
            "Quality Inspection Checklist", "Punch List Management", "Survey & Layout Tracking",
            "Concrete Pour Monitoring", "Crane Operation Analytics", "Material Placement Tracking",
            "Work Zone Safety Monitoring", "Progress vs Plan Comparison", "Drone Survey Analytics",
        ]),
        ("commercial", "Commercial Management", "financial", [
            "Contract Value Dashboard", "Bill of Quantities Tracking", "Variation Order Management",
            "Progress Claim Analytics", "Retention Management", "Defects Liability Tracking",
            "Performance Security Management", "Subcontractor Payment Analytics", "Cost Forecast Dashboard",
            "Risk & Opportunity Register", "Profitability Analysis", "Client Relationship Dashboard",
        ]),
    ]),

    # ── 12. HOSPITALITY & TOURISM ─────────────────────────────────────────

    ("hospitality", "Hospitality & Tourism", "HOS", "#fbbf24", [
        ("pms", "Property Management System", "management", [
            "Room Availability Dashboard", "Reservation Management", "Guest Check-In/Out Analytics",
            "Room Assignment Optimization", "Housekeeping Dashboard", "Maintenance Request Tracking",
            "Revenue Management (RMS)", "Rate Parity Monitoring", "Group Booking Management",
            "Overbooking Analytics", "Room Upgrade Tracking", "Guest Preference Database",
        ]),
        ("revenue_h", "Revenue Management", "analytics", [
            "Dynamic Pricing Dashboard", "Demand Forecasting Model", "Competitor Rate Monitoring",
            "Channel Manager Analytics", "OTA Performance Dashboard", "Direct Booking Analytics",
            "RevPAR Tracking", "ADR Trend Analysis", "Occupancy Forecasting",
            "Market Segmentation Analytics", "Package & Bundle Performance", "Seasonal Pricing Optimization",
        ]),
        ("guest", "Guest Experience", "collaboration", [
            "Guest Feedback Dashboard", "Review Management (TripAdvisor)", "Loyalty Program Analytics",
            "Guest Journey Mapping", "Concierge Service Tracking", "VIP Guest Management",
            "Complaint Resolution Pipeline", "Guest Satisfaction Survey", "Personalization Engine",
            "Experience Upgrade Analytics", "Repeat Guest Analytics", "Guest Communication Hub",
        ]),
        ("food_beverage", "Food & Beverage Management", "pipeline", [
            "Restaurant Reservations", "Menu Engineering Analytics", "Food Cost Tracking",
            "Kitchen Order Management", "Inventory & Procurement", "Bar & Beverage Analytics",
            "Room Service Operations", "Banquet & Event Catering", "Nutrition & Dietary Tracking",
            "Supplier Performance Dashboard", "Waste Reduction Analytics", "Health Inspection Compliance",
        ]),
        ("events", "Events & Conferencing", "management", [
            "Event Booking Pipeline", "Venue Availability Calendar", "Event Planning Checklist",
            "AV Equipment Management", "Seating Arrangement Tools", "Catering Order Management",
            "Event Revenue Analytics", "Attendee Registration System", "Speaker & Agenda Management",
            "Post-Event Survey Analytics", "Sponsorship Tracking", "Event Marketing Dashboard",
        ]),
        ("tourism", "Tourism & Activities", "stream", [
            "Tour Booking Dashboard", "Activity Availability Tracking", "Guide Scheduling",
            "Guest Activity Recommendations", "Transportation Coordination", "Ticket Sales Analytics",
            "Weather-Adjusted Programming", "Seasonal Demand Planning", "Partner & Vendor Management",
            "Guest Safety Tracking", "Photo & Memory Services", "Cultural Experience Analytics",
        ]),
    ]),

    # ── 13. AEROSPACE & DEFENSE ───────────────────────────────────────────

    ("aerospace", "Aerospace & Defense", "AERO", "#334155", [
        ("aircraft", "Aircraft Operations", "monitoring", [
            "Flight Operations Dashboard", "Aircraft Health Monitoring", "Fuel Efficiency Analytics",
            "Flight Plan Optimization", "Crew Scheduling & Rostering", "MEL (Minimum Equipment List) Tracking",
            "AOG (Aircraft on Ground) Response", "Performance Monitoring (EHM)", "Engine Trend Monitoring",
            "Dispatch Reliability Analytics", "Noise Abatement Compliance", "Flight Data Monitoring",
        ]),
        ("mro", "Maintenance, Repair & Overhaul", "pipeline", [
            "MRO Work Order Dashboard", "Component Life Tracking", "Heavy Check Scheduling",
            "Parts Inventory Management", "Certification & Airworthiness", "NRC (Non-Routine Card) Tracking",
            "Maintenance Forecasting", "Reliability Program Dashboard", "SB (Service Bulletin) Compliance",
            "AD (Airworthiness Directive) Tracking", "Tool Calibration Management", "MRO Cost Analytics",
        ]),
        ("defense", "Defense Programs", "security", [
            "Program Milestone Tracking", "Defense Acquisition Pipeline", "Test & Evaluation Dashboard",
            "Contract Performance Metrics", "Supply Chain Security", "Export Control Compliance (ITAR)",
            "Security Clearance Tracking", "Threat Assessment Dashboard", "Mission Readiness Analytics",
            "Weapon System Availability", "Force Structure Planning", "Budget Execution Tracking",
        ]),
        ("satellite", "Satellite & Space", "monitoring", [
            "Satellite Telemetry Dashboard", "Orbit Propagation Tracking", "Ground Station Operations",
            "Payload Performance Monitoring", "Launch Campaign Dashboard", "Space Situational Awareness",
            "Satellite Fleet Management", "Link Budget Analysis", "Space Weather Impact",
            "Debris Tracking Dashboard", "Mission Planning Optimization", "Ground Segment Health",
        ]),
        ("manufacturing_aero", "Aerospace Manufacturing", "pipeline", [
            "Composite Layup Tracking", "NDT (Non-Destructive Testing) Analytics", "Assembly Line Dashboard",
            "Parts Traceability", "Quality Conformance Dashboard", "Tool & Fixture Management",
            "Production Planning & Scheduling", "Supplier Quality Dashboard", "Configuration Management",
            "First Article Inspection", "Production Cost Analytics", "Lean Manufacturing Metrics",
        ]),
        ("compliance_aero", "Regulatory & Certification", "compliance", [
            "FAA/EASA Compliance Dashboard", "Type Certification Tracking", "STC (Supplemental TC) Management",
            "Regulatory Filing Tracker", "Audit Finding Management", "SMS (Safety Management System)",
            "Quality Management System (AS9100)", "Environmental Compliance", "Export License Management",
            "Government Contract Compliance", "Change Management Process", "Continuous Improvement Tracker",
        ]),
    ]),

    # ── 14. GOVERNMENT & PUBLIC SECTOR ────────────────────────────────────

    ("government", "Government & Public Sector", "GOV", "#0ea5e9", [
        ("citizen", "Citizen Services", "collaboration", [
            "Service Request Dashboard", "Citizen Portal Analytics", "Case Management System",
            "Feedback & Complaint Tracking", "Permit & License Management", "Public Hearing Scheduler",
            "Vital Records Management", "Benefit Eligibility Engine", "Queue Management System",
            "Service Level Agreement Tracking", "Accessibility Compliance", "Multilingual Service Analytics",
        ]),
        ("finance_gov", "Public Finance", "financial", [
            "Budget Execution Dashboard", "Appropriation Tracking", "Procurement Analytics",
            "Grant Management System", "Revenue Collection Dashboard", "Expenditure Tracking",
            "Financial Audit Preparation", "Capital Project Funding", "Debt Management Analytics",
            "Revenue Forecasting", "Fund Balance Monitoring", "Treasury Management",
        ]),
        ("infrastructure_gov", "Public Infrastructure", "monitoring", [
            "Road Condition Monitoring", "Bridge Inspection Dashboard", "Public Transit Analytics",
            "Water Infrastructure Health", "Building Permit Pipeline", "Facilities Maintenance",
            "Asset Management System", "Capital Improvement Program", "Construction Progress Tracking",
            "Environmental Impact Monitoring", "Public Safety Infrastructure", "Smart City Integration",
        ]),
        ("defense_gov", "National Security", "security", [
            "Threat Intelligence Dashboard", "Border Security Analytics", "Critical Infrastructure Protection",
            "Emergency Management System", "Intelligence Fusion Dashboard", "Cybersecurity Operations",
            "Personnel Security Tracking", "Secure Communications Monitor", "Mission Critical Systems Health",
            "Force Protection Analytics", "WMD Detection Systems", "Counter-Intelligence Dashboard",
        ]),
        ("policy", "Policy & Legislation", "content", [
            "Bill Tracking System", "Legislative Calendar", "Committee Meeting Dashboard",
            "Public Comment Analysis", "Regulatory Impact Assessment", "Policy Research Portal",
            "Stakeholder Mapping", "Policy Implementation Tracking", "Compliance Monitoring",
            "Performance Metrics Dashboard", "Benchmark Comparison", "Policy Brief Generator",
        ]),
        ("election", "Election & Democracy", "management", [
            "Voter Registration Management", "Polling Station Dashboard", "Ballot Design & Testing",
            "Campaign Finance Tracking", "Election Results Dashboard", "Redistricting Analytics",
            "Voter Turnout Analytics", "Election Security Monitoring", "Absentee Ballot Tracking",
            "Poll Worker Management", "Voter Education Campaign Analytics", "Post-Election Audit Trail",
        ]),
    ]),

    # ── 15. LEGAL TECH ────────────────────────────────────────────────────

    ("legaltech", "Legal Technology", "LEG", "#64748b", [
        ("ediscovery", "eDiscovery & Investigations", "pipeline", [
            "Data Collection Dashboard", "Document Review Queue", "Predictive Coding Analytics",
            "Privilege Log Management", "Production Tracking", "Custodian Management",
            "Data Processing Analytics", "Review Cost Analytics", "Quality Control Sampling",
            "Investigation Timeline Builder", "Evidence Chain of Custody", "Cross-Border Data Transfer",
        ]),
        ("clm", "Contract Lifecycle Management", "workflow", [
            "Contract Repository Dashboard", "Clause Library Management", "Risk Clause Detection",
            "Approval Workflow Engine", "Renewal Calendar Analytics", "Obligation Tracking",
            "Performance Analytics", "Template Management", "Negotiation Tracking",
            "Counterparty Risk Scoring", "Contract Analytics Dashboard", "Integration Hub",
        ]),
        ("plm", "Practice Management", "management", [
            "Matter Lifecycle Dashboard", "Time & Billing Analytics", "Client Trust Accounting",
            "Document Management System", "Calendar & Deadline Management", "Conflict Check System",
            "Intake & Onboarding Workflow", "Profitability by Matter", "Staff Utilization Dashboard",
            "Client Communication Log", "Court Filing Integration", "Workflow Automation",
        ]),
        ("compliance_legal", "Legal Compliance", "compliance", [
            "Regulatory Change Monitor", "Policy Management Dashboard", "Training Compliance Tracker",
            "Audit Trail Analytics", "Risk Assessment Matrix", "Whistleblower Case Management",
            "Data Privacy Compliance", "Anti-Bribery Monitoring", "Sanctions Screening Dashboard",
            "Code of Ethics Tracking", "Third-Party Due Diligence", "Compliance Testing Analytics",
        ]),
        ("patent", "Intellectual Property", "management", [
            "Patent Portfolio Dashboard", "Trademark Management", "IP Filing Pipeline",
            "Prosecution Status Tracker", "IP Valuation Analytics", "Infringement Monitoring",
            "Licensing Revenue Dashboard", "IP Renewal Calendar", "Competitor IP Landscape",
            "Freedom-to-Operate Analysis", "IP Due Diligence Pipeline", "Trade Secret Registry",
        ]),
        ("arbitration", "Alternative Dispute Resolution", "workflow", [
            "Mediation Case Pipeline", "Arbitration Case Management", "Settlement Analytics",
            "Expert Witness Database", "Hearing Schedule Dashboard", "Cost Allocation Tracking",
            "Outcome Prediction Analytics", "Precedent Research Hub", "Document Exchange Platform",
            "Enforcement Tracking Dashboard", "Cross-Border Enforcement", "Post-Resolution Analytics",
        ]),
    ]),

    # ── 16. CYBERSECURITY ─────────────────────────────────────────────────

    ("cybersecurity", "Cybersecurity Operations", "SEC", "#dc2626", [
        ("soc", "Security Operations Center", "stream", [
            "SIEM Alert Dashboard", "Threat Detection Analytics", "Incident Response Tracker",
            "SOC Analyst Workbench", "Playbook Automation Dashboard", "Mean Time to Detect/Respond",
            "Threat Hunting Campaign Tracker", "Security Orchestration (SOAR)", "Vulnerability Alert Feed",
            "Correlation Rule Analytics", "Alert Triage Dashboard", "SOC Performance Metrics",
        ]),
        ("threat", "Threat Intelligence", "analytics", [
            "Threat Feed Aggregation", "IoC (Indicators of Compromise) Dashboard", "Threat Actor Profiles",
            "MITRE ATT&CK Mapping", "Dark Web Monitoring", "Brand Protection Analytics",
            "Phishing Campaign Tracking", "Malware Analysis Dashboard", "Attack Surface Monitoring",
            "Threat Landscape Reporting", "Vulnerability Intelligence", "Geopolitical Risk Assessment",
        ]),
        ("penetration", "Penetration Testing & Red Team", "pipeline", [
            "Engagement Pipeline Dashboard", "Vulnerability Findings Tracker", "Exploit Development Tracker",
            "Red Team Operations Dashboard", "Social Engineering Campaign", "Physical Security Assessment",
            "Remediation Tracking", "Risk Scoring Dashboard", "Penetration Test Reporting",
            "Continuous Attack Simulation", "Purple Team Exercise Tracker", "Attack Path Analysis",
        ]),
        ("identity", "Identity & Access Management", "automation", [
            "SSO & Federation Dashboard", "MFA Analytics", "Privileged Access Management",
            "Access Certification Campaigns", "Just-In-Time Access Provisioning", "Identity Governance Dashboard",
            "Password Policy Compliance", "Device Trust Analytics", "Zero Trust Architecture Dashboard",
            "Service Account Management", "API Key Lifecycle", "Identity Threat Detection",
        ]),
        ("compliance_sec", "Security Compliance", "compliance", [
            "SOC 2 Compliance Dashboard", "ISO 27001 Tracking", "NIST CSF Assessment",
            "PCI DSS Compliance Tracker", "GDPR Data Mapping", "HIPAA Security Assessment",
            "Compliance Automation (GRC)", "Policy Exception Management", "Risk Treatment Planning",
            "Third-Party Risk Assessment", "Audit Finding Management", "Compliance Metrics Dashboard",
        ]),
        ("cloud_sec", "Cloud Security Posture", "monitoring", [
            "CSPM Dashboard", "Cloud Asset Inventory", "Misconfiguration Alerts",
            "Cloud Workload Protection (CWPP)", "Container Security Analytics", "Serverless Security Monitoring",
            "Cloud IAM Analytics", "Data Loss Prevention (DLP)", "Cloud Network Security",
            "Multi-Cloud Security Unified", "Cloud Compliance Automation", "DevSecOps Pipeline Integration",
        ]),
    ]),

    # ── 17. AGRICULTURE & FOOD TECH ───────────────────────────────────────

    ("agriculture", "Agriculture & Food Tech", "AGR", "#84cc16", [
        ("precision", "Precision Agriculture", "stream", [
            "Crop Health Monitoring (NDVI)", "Soil Moisture Analytics", "Weather Station Dashboard",
            "Yield Prediction Model", "Variable Rate Application Map", "Drone Survey Analytics",
            "GPS Guidance & Auto-Steer", "Irrigation Optimization", "Pest & Disease Detection",
            "Growth Stage Monitoring", "Harvest Timing Optimization", "Soil Sampling Analytics",
        ]),
        ("livestock", "Livestock Management", "monitoring", [
            "Herd Health Dashboard", "Feed Conversion Analytics", "Breeding Management System",
            "Veterinary Treatment Tracking", "Weight Gain Monitoring", "Milk Production Analytics",
            "Animal Welfare Compliance", "Pasture Management", "Feed Inventory Tracking",
            "Livestock Location Tracking", "Disease Outbreak Monitoring", "Slaughter & Processing Analytics",
        ]),
        ("supply_ag", "Agricultural Supply Chain", "pipeline", [
            "Grain Elevator Management", "Commodity Trading Dashboard", "Storage & Inventory Tracking",
            "Transportation & Logistics", "Quality Testing & Grading", "Contract Farming Management",
            "Farmer Marketplace Analytics", "Input Supply Chain", "Harvest Logistics",
            "Market Price Intelligence", "Export Compliance Dashboard", "Traceability System",
        ]),
        ("food_tech", "Food Technology", "pipeline", [
            "Food Safety Monitoring (HACCP)", "Product Development Pipeline", "Quality Assurance Dashboard",
            "Nutritional Analysis Platform", "Food Packaging Optimization", "Shelf Life Testing Analytics",
            "Food Fraud Detection", "Allergen Management System", "Clean Label Compliance",
            "Plant-Based Innovation Tracker", "Fermentation Process Monitoring", "Lab Testing Pipeline",
        ]),
        ("ag_fintech", "Agricultural Finance", "financial", [
            "Farm Financial Dashboard", "Crop Insurance Analytics", "Agricultural Loan Pipeline",
            "Commodity Hedging Tracker", "Government Subsidy Management", "Input Cost Analytics",
            "Revenue Forecasting", "Farm Asset Management", "Sustainability Credit Trading",
            "Carbon Credit Dashboard", "Water Rights Trading Analytics", "Rural Credit Scoring",
        ]),
        ("sustainability_ag", "Sustainability & ESG", "analytics", [
            "Carbon Footprint Tracking", "Water Usage Analytics", "Biodiversity Impact Assessment",
            "Soil Health Monitoring", "Chemical Usage Tracking", "Regenerative Agriculture Metrics",
            "ESG Reporting Dashboard", "Sustainability Certification Tracker", "Environmental Compliance",
            "Supply Chain Sustainability Score", "Climate Resilience Planning", "Circular Economy Analytics",
        ]),
    ]),

    # ── 18. INSURANCE TECHNOLOGY (INSURTECH) ──────────────────────────────

    ("insurtech", "Insurance Technology", "INS", "#22d3ee", [
        ("underwriting", "Underwriting Automation", "pipeline", [
            "Risk Assessment Engine", "Policy Application Pipeline", "Quote Generation Dashboard",
            "Underwriting Rules Engine", "Third-Party Data Integration", "Risk Scoring Model",
            "Capacity & Binding Dashboard", "Treaty Management", "Underwriting Analytics",
            "Straight-Through Processing Rate", "Exception & Referral Tracking", "Underwriter Performance",
        ]),
        ("claims_ins", "Claims Management", "workflow", [
            "Claims Intake Dashboard", "Adjudication Workflow", "Claims Triage Analytics",
            "Fraud Detection Engine", "Subrogation Tracking", "Litigation Management",
            "Claims Reserve Analytics", "Payment Processing Dashboard", "Claimant Communication Hub",
            "Claims Leakage Analytics", "SIU (Special Investigation) Dashboard", "Claims Benchmarking",
        ]),
        ("distribution_ins", "Distribution & Agents", "collaboration", [
            "Agent Portal Dashboard", "Commission Tracking System", "Lead Management Pipeline",
            "Agent Performance Analytics", "Distribution Channel Mix", "Partner Onboarding Workflow",
            "Training & Certification Portal", "Marketing Campaign Analytics", "Cross-Sell Analytics",
            "Customer Acquisition Cost", "Agent Retention Dashboard", "Digital Distribution Analytics",
        ]),
        ("actuarial", "Actuarial & Analytics", "analytics", [
            "Loss Ratio Dashboard", "Reserve Analysis", "Pricing Model Analytics",
            "Catastrophe Model Results", "Experience Rating Dashboard", "Mortality & Morbidity Analytics",
            "Exposure & Premium Analytics", "Profitability by Segment", "Sensitivity Analysis Dashboard",
            "Capital Adequacy Modeling", "Economic Scenario Generator", "Regulatory Capital Analytics",
        ]),
        ("product_ins", "Product Development", "pipeline", [
            "Product Pipeline Dashboard", "Market Analysis Hub", "Product Configuration Engine",
            "Regulatory Filing Tracker", "Product Performance Analytics", "Customer Needs Analysis",
            "Competitive Product Benchmarking", "Product Lifecycle Management", "Bundle & Rider Analytics",
            "Product Launch Dashboard", "Customer Feedback Integration", "Product Profitability Analysis",
        ]),
        ("ins_compliance", "Insurance Compliance", "compliance", [
            "State Regulatory Compliance", "Rate Filing Tracker", "Market Conduct Monitoring",
            "Consumer Complaint Analytics", "Policy Form Compliance", "Suitability Assessment",
            "Fiduciary Compliance Dashboard", "Anti-Fraud Compliance", "Data Privacy (CCPA/CPRA)",
            "Climate Risk Disclosure", "Annual Statement Analytics", "Regulatory Examination Tracker",
        ]),
    ]),

    # ── 19. REAL ESTATE TECH (PROPTech) ──────────────────────────────────

    ("proptech", "Real Estate Technology (PropTech)", "PRO", "#a3a3a3", [
        ("listings", "Property Listings & Marketplace", "management", [
            "Listing Management Dashboard", "Property Search Analytics", "Valuation Engine (AVM)",
            "Market Comparable Analytics", "Listing Performance Tracker", "Agent Matching Engine",
            "Virtual Tour Analytics", "Photography Quality Score", "Listing Syndication Dashboard",
            "Price Recommendation Engine", "Days on Market Analytics", "Market Absorption Rate",
        ]),
        ("transaction", "Transaction Management", "workflow", [
            "Deal Pipeline Dashboard", "Document Generation Engine", "Title & Escrow Tracking",
            "Inspection Management", "Closing Checklist Dashboard", "Offer Analytics",
            "Contract-to-Close Timeline", "Earnest Money Tracking", "Vendor Coordination Hub",
            "Commission Calculation Engine", "Transaction Cost Analytics", "Post-Close Follow-Up",
        ]),
        ("property_mgmt", "Property Management", "management", [
            "Tenant Portal Dashboard", "Lease Administration System", "Rent Collection Analytics",
            "Maintenance Request Pipeline", "Vacancy Tracking Dashboard", "Tenant Screening Analytics",
            "CAM Reconciliation Dashboard", "Work Order Management", "Lease Renewal Tracking",
            "Utility Billing Analytics", "Reserve Fund Tracking", "Tenant Satisfaction Survey",
        ]),
        ("commercial_re", "Commercial Real Estate", "analytics", [
            "Occupancy Analytics Dashboard", "Tenant Mix Optimization", "Lease Expiration Dashboard",
            "NOI (Net Operating Income) Tracking", "Cap Rate Analytics", "Tenant Improvement Tracking",
            "Space Utilization Analytics", "Building Operating Cost Dashboard", "Tenant Risk Assessment",
            "Market Rent Analysis", "Property Valuation Dashboard", "Investment Return Analytics",
        ]),
        ("construction_re", "Construction & Development", "pipeline", [
            "Development Project Dashboard", "Permit Application Tracker", "Construction Progress Monitoring",
            "Budget vs. Actual Tracking", "Contractor Management Hub", "Material Procurement Pipeline",
            "Milestone & Timeline Tracker", "Inspection Scheduling", "Certificate of Occupancy Tracker",
            "Cost Engineering Analytics", "Change Order Management", "Land Acquisition Pipeline",
        ]),
        ("smart_building", "Smart Building & IoT", "stream", [
            "Building Management System (BMS)", "Energy Consumption Analytics", "HVAC Performance Dashboard",
            "Access Control Analytics", "Parking Management System", "Elevator Performance Monitoring",
            "Water Usage Analytics", "Indoor Air Quality Dashboard", "Occupancy Sensor Analytics",
            "Predictive Maintenance (IoT)", "Building Carbon Footprint", "Smart Grid Integration",
        ]),
    ]),

    # ── 20. SUSTAINABILITY & ESG ──────────────────────────────────────────

    ("sustainability", "Sustainability & ESG", "ESG", "#22c55e", [
        ("reporting", "ESG Reporting & Compliance", "management", [
            "ESG Data Collection Hub", "Sustainability Report Generator", "GRI Standards Dashboard",
            "TCFD Climate Disclosure", "SASB Materiality Map", "ESG Rating Tracker",
            "Stakeholder Engagement Dashboard", "SDG Impact Mapping", "ESG KPI Dashboard",
            "Third-Party ESG Verification", "ESG Benchmark Comparison", "ESG Data Quality Monitor",
        ]),
        ("carbon", "Carbon Management", "analytics", [
            "Carbon Footprint Calculator", "Scope 1/2/3 Emissions Tracker", "Carbon Reduction Roadmap",
            "Carbon Credit Trading Dashboard", "Carbon Offset Project Tracker", "Science-Based Target Tracker",
            "Carbon Price Forecasting", "Net-Zero Progress Dashboard", "Carbon Reporting Automation",
            "Carbon Intensity Analytics", "Internal Carbon Pricing", "Decarbonization Pathway Analytics",
        ]),
        ("circular", "Circular Economy", "pipeline", [
            "Material Flow Analytics", "Waste Stream Dashboard", "Recycling Rate Tracking",
            "Product Lifecycle Analytics", "Reverse Logistics Dashboard", "Waste-to-Energy Analytics",
            "Packaging Sustainability Score", "Extended Producer Responsibility", "Circular Design Metrics",
            "Material Recovery Analytics", "Product-as-a-Service Dashboard", "Take-Back Program Analytics",
        ]),
        ("energy_esg", "Energy Transition", "monitoring", [
            "Renewable Energy Mix Dashboard", "Energy Efficiency Analytics", "Power Purchase Agreement Tracker",
            "Energy Storage Analytics", "Microgrid Performance Dashboard", "Electric Vehicle Fleet Analytics",
            "Green Building Certification Tracker", "Energy Audit Pipeline", "Net Metering Dashboard",
            "Energy Market Analytics", "Demand Response Performance", "Green Hydrogen Dashboard",
        ]),
        ("social", "Social Impact", "collaboration", [
            "Social Impact Metrics Dashboard", "DEI (Diversity, Equity, Inclusion) Analytics", "Employee Wellbeing Dashboard",
            "Community Investment Tracker", "Human Rights Due Diligence", "Supply Chain Social Audit",
            "Living Wage Analysis", "Health & Safety Dashboard", "Social License to Operate",
            "Stakeholder Sentiment Analysis", "Social Return on Investment", "Impact Investment Analytics",
        ]),
        ("governance", "Corporate Governance", "management", [
            "Board Composition Dashboard", "Ethics & Compliance Program", "Anti-Corruption Analytics",
            "Whistleblower Case Management", "Political Contribution Tracking", "Lobbying Disclosure Dashboard",
            "Tax Transparency Analytics", "Executive Compensation Dashboard", "Shareholder Engagement Tracker",
            "Corporate Purpose Metrics", "ESG Integration in Investment", "Governance Risk Dashboard",
        ]),
    ]),

    # -- 21. DEVOPS & PLATFORM ENGINEERING --

    ("devops", "DevOps & Platform Engineering", "DEV", "#3b82f6", [
        ("cicd_pipeline", "CI/CD Pipeline", "pipeline", [
            "Multi-Stage Pipeline Visualization", "Parallel Execution Tracking", "Build Artifact Registry",
            "Canary Deployment Management", "Blue-Green Deployment Orchestration", "Feature Flag Management",
            "Pipeline as Code Editor", "Build Queue Management", "Dependency Cache Optimization",
            "Test Result Aggregation", "Flaky Test Detection", "Release Approval Workflows",
            "Secret Rotation Automation", "Deployment Freeze Management", "Multi-Cloud Deployment",
            "GitOps Sync Status", "Infrastructure Drift Detection",
        ]),
        ("containers", "Container Orchestration", "monitoring", [
            "Kubernetes Cluster Dashboard", "Node Health Monitoring", "Pod Lifecycle Visualization",
            "Restart Tracking", "Resource Quota Management", "Namespace Isolation",
            "HPA Configuration & Monitoring", "Ingress Traffic Routing", "Service Mesh Health",
            "mTLS Status", "Persistent Volume Claims", "CronJob Scheduler & History",
            "Helm Chart Repository", "Container Image Vulnerability Scanning", "Pod Disruption Budget",
            "Network Policy Visualization", "RBAC Audit Dashboard", "CRD Management",
            "Cluster Autoscaler Events",
        ]),
        ("iac", "Infrastructure as Code", "automation", [
            "Terraform State Management", "Terraform Drift Detection", "Ansible Playbook Execution",
            "Pulumi Stack Deployment", "CloudFormation Stack Management", "Module Registry & Versioning",
            "Plan/Apply Diff Visualization", "Resource Cost Estimation", "Multi-Environment Configuration",
            "Vault Secret Management", "State Locking & Conflict Resolution", "Import Existing Resources",
            "Compliance Policy Enforcement", "Custom Provider Dashboard", "Module Dependency Graph",
            "Rollback & State Recovery",
        ]),
        ("monitoring_do", "Monitoring & Observability", "monitoring", [
            "Distributed Tracing (Jaeger/Zipkin)", "Log Aggregation (Elasticsearch/Loki)", "Prometheus/Grafana Dashboards",
            "Alert Rule Management", "Escalation Policies", "SLO Tracking & Error Budgets",
            "Error Budget Consumption", "Uptime Monitoring & Synthetic Checks", "Performance Profiling (Flame Graphs)",
            "Real User Monitoring (RUM)", "Infrastructure Metrics", "Application Performance Monitoring",
            "Custom Metric Collection", "Alert Fatigue Management", "On-Call Schedule (PagerDuty)",
            "Post-Incident Review Tracking", "Capacity Planning & Trend Analysis",
        ]),
        ("security_do", "Security & Compliance", "security", [
            "Container Image Scanning", "Secret Scanning in Repos", "Dependency Vulnerability (SCA)",
            "SAST Integration", "DAST Scheduling", "License Compliance Checking",
            "SOC 2 Compliance Automation", "PCI DSS Scanning & Reporting", "GDPR Data Processing Audit",
            "Penetration Testing Coordination", "Security Incident Response", "Access Control Audit Logging",
            "Encryption Key Management", "Network Security Policy", "Threat Modeling Integration",
        ]),
        ("sre", "Site Reliability Engineering", "monitoring", [
            "Incident Management", "Blameless Postmortems", "Toil Measurement & Reduction",
            "Runbook Automation", "Chaos Engineering (Gremlin/Litmus)", "Game Day Simulation Scheduling",
            "SLI Dashboard", "Capacity Forecasting (ML)", "Cost Optimization Recommendations",
            "Performance Baseline Establishment", "Regression Detection Algorithms", "Anomaly Detection (ML)",
            "Root Cause Analysis Automation", "Dependency Health Mapping", "Failure Mode Analysis Tracking",
        ]),
        ("cloud_do", "Cloud Resource Management", "financial", [
            "Multi-Cloud Cost Optimization", "Reserved Instance Utilization", "Spot Instance Management",
            "Resource Tagging Compliance", "Right-Sizing Recommendations", "Unused Resource Identification",
            "Budget Alerts & Forecasting", "Cost Allocation by Team/Project", "Cloud Provider Comparison",
            "Carbon Footprint Tracking", "Network Egress Cost Optimization", "Storage Class Optimization",
            "Serverless Function Monitoring", "Managed Database Performance", "CDN Performance & Cost Analysis",
        ]),
        ("devex", "Developer Experience", "collaboration", [
            "Internal Developer Portal (Backstage)", "API Documentation Generation", "Local Dev Environment Automation",
            "Code Review Metrics & Analytics", "Developer Productivity (DORA)", "Knowledge Base Management",
            "Onboarding Checklist Automation", "Dev Environment Provisioning", "Code Generation Templates",
            "IDE Plugin Management", "Technical Debt Tracking", "Code Quality Gate Enforcement",
            "Documentation Coverage Tracking", "API Contract Testing", "Developer Satisfaction Surveys",
        ]),
    ]),

    # -- 22. SAAS PLATFORM MANAGEMENT --

    ("saas", "SaaS Platform Management", "SaaS", "#8b5cf6", [
        ("multi_tenant", "Multi-Tenant Architecture", "monitoring", [
            "Tenant Isolation Monitoring", "Per-Tenant Resource Usage", "Tenant-Specific Configuration",
            "Data Residency Compliance", "Tenant Onboarding Automation", "Tenant Offboarding & Data Retention",
            "Cross-Tenant Analytics (Privacy)", "Tenant Performance Benchmarking", "Custom Domain Management",
            "Tenant Feature Flags & Entitlements",
        ]),
        ("billing_sa", "Subscription & Billing", "financial", [
            "Subscription Plan Management", "Usage-Based Billing Metering", "Invoice Generation & Delivery",
            "Payment Gateway Integration (Stripe)", "Dunning Management", "Subscription Upgrade/Downgrade",
            "Trial Conversion Tracking", "Annual vs Monthly Plan Analytics", "Revenue Recognition (ASC 606)",
            "Churn Prediction & Intervention", "Cohort Analysis for Subscriptions", "Proration Calculations",
            "Multi-Currency Support", "Tax Calculation (Avalara/Vertex)", "Coupon & Discount Management",
        ]),
        ("features_sa", "Feature Management", "automation", [
            "Feature Flag Dashboard", "Targeting Rules Engine", "A/B Testing Framework",
            "Statistical Significance Calculator", "Progressive Feature Rollout", "Feature Usage per Plan Tier",
            "Feature Dependency Mapping", "Feature Deprecation Lifecycle", "Beta Program Management",
            "Customer Feedback per Feature", "Feature Request Voting & Prioritization", "Roadmap Visualization",
        ]),
        ("analytics_sa", "Tenant Analytics", "analytics", [
            "Per-Tenant Usage Dashboards", "Adoption Rate by Feature", "User Engagement Scoring",
            "Session Recording & Replay", "Funnel Analysis for Key Workflows", "Retention Cohort Analysis",
            "Net Promoter Score (NPS) Tracking", "Customer Health Scoring", "Expansion Revenue Identification",
            "Product Qualified Lead (PQL) Scoring",
        ]),
        ("api_mgmt", "API Management", "integration", [
            "API Rate Limiting per Tenant/Plan", "API Versioning & Deprecation", "Developer Portal & API Explorer",
            "SDK Generation for Multiple Languages", "Webhook Management & Delivery Tracking", "API Key Rotation & Management",
            "API Usage Analytics per Endpoint", "OpenAPI/Swagger Documentation", "API Gateway Configuration",
            "GraphQL Schema Management",
        ]),
        ("integrations_sa", "Integrations & Marketplace", "integration", [
            "Integration Marketplace Management", "OAuth App Approval Workflows", "SSO Integration (SAML/OIDC/SCIM)",
            "Partner Integration Onboarding", "Integration Health Monitoring", "Webhook Retry & Dead Letter Queue",
            "iPaaS Connector Management", "Custom Integration Builder", "Integration Usage Analytics",
            "Marketplace Revenue Sharing",
        ]),
        ("onboarding_sa", "Onboarding & Adoption", "collaboration", [
            "Self-Serve Onboarding Wizard Builder", "Product Tour & Walkthrough Creation", "In-App Messaging & Tooltips",
            "Onboarding Checklist Completion", "Time-to-Value Metrics", "User Activation Milestone Tracking",
            "Welcome Email Sequence Automation", "Documentation & Help Center", "Community Forum Integration",
            "Live Chat & Support Ticket Integration",
        ]),
        ("performance_sa", "Performance & Reliability", "monitoring", [
            "Multi-Tenant Performance Isolation", "SLA Monitoring per Tenant Tier", "Database Query Performance per Tenant",
            "Cache Hit Rates & Optimization", "CDN Performance by Region", "Service Degradation Impact Analysis",
            "Capacity Planning per Tenant Segment", "Database Connection Pool Management", "Background Job Queue Monitoring",
            "WebSocket Connection Management",
        ]),
        ("security_sa", "Security & Compliance", "security", [
            "Tenant Data Encryption (at rest/transit)", "SOC 2 Type II Compliance Dashboard", "HIPAA Compliance for Healthcare",
            "GDPR Data Processing Agreements", "Penetration Testing Coordination", "Security Incident Notification per Tenant",
            "Access Control Audit Logging", "Data Backup & Recovery per Tenant", "Compliance Certification Management",
            "Third-Party Security Assessment",
        ]),
    ]),

    # -- 23. CMS & CONTENT MANAGEMENT --

    ("cms", "CMS & Content Management", "CMS", "#f59e0b", [
        ("editorial", "Editorial Workflow", "workflow", [
            "Content Calendar Dashboard", "Draft Management Pipeline", "Editorial Review Workflow",
            "Publishing Queue & Scheduler", "Author Assignment Dashboard", "Content Version History",
            "Multi-Language Content Management", "Content Approval Chain", "Deadline Tracking",
            "Content Performance Preview", "SEO Readiness Checker", "Brand Voice Compliance",
        ]),
        ("digital", "Digital Experience Platform", "dashboard", [
            "Page Builder Dashboard", "Component Library Manager", "Layout & Theme Management",
            "Personalization Engine Dashboard", "A/B Testing Dashboard", "Content Performance Analytics",
            "User Journey Mapping", "Heatmap & Click Analytics", "Device & Browser Testing",
            "Accessibility Compliance Dashboard", "Performance Monitoring", "Content Delivery Analytics",
        ]),
        ("asset", "Digital Asset Management", "management", [
            "Asset Library Dashboard", "Image & Video Management", "Document Repository",
            "Metadata & Tagging System", "Asset Version Control", "Rights Management",
            "Storage Usage Analytics", "Search & Discovery", "Asset Pipeline Workflow",
            "Brand Asset Distribution", "Creative Brief Management", "Asset Performance Analytics",
        ]),
        ("headless", "Headless CMS & API", "integration", [
            "Content API Dashboard", "Webhook Management", "CDN Performance Analytics",
            "Content Delivery Pipeline", "Multi-Channel Publishing", "GraphQL Schema Management",
            "API Rate Limiting Dashboard", "Content Modeling Tools", "Preview & Staging Environment",
            "Developer Portal Analytics", "Integration Health Dashboard", "Version Control & Rollback",
        ]),
        ("ecommerce_cms", "E-Commerce Content", "pipeline", [
            "Product Content Management", "Category & Taxonomy Management", "Product Information Management",
            "Catalog Workflow Automation", "Pricing & Promotion Content", "Product Data Quality Dashboard",
            "Vendor Content Management", "Content Syndication Pipeline", "Product Review Management",
            "SEO Content Optimization", "Content Performance by SKU", "Inventory Content Sync",
        ]),
        ("social_cms", "Social & Community Content", "stream", [
            "User-Generated Content Moderation", "Community Engagement Dashboard", "Social Publishing Pipeline",
            "Comment & Discussion Management", "Content Curation Engine", "Trending Topics Dashboard",
            "Influencer Content Management", "Content Analytics Dashboard", "Viral Content Detection",
            "Content Policy Enforcement", "Community Health Metrics", "Content Recommendation Engine",
        ]),
    ]),

    # -- 24. BLOCKCHAIN & WEB3 --

    ("blockchain", "Blockchain & Web3", "B3C", "#8b5cf6", [
        ("defi", "Decentralized Finance (DeFi)", "stream", [
            "DEX Trading Analytics", "Liquidity Pool Dashboard", "Yield Farming Tracker",
            "TVL (Total Value Locked) Analytics", "Impermanent Loss Calculator", "Governance Proposal Dashboard",
            "Token Price Monitoring", "Smart Contract Interaction Analytics", "Gas Fee Optimization",
            "DeFi Risk Assessment", "Cross-Chain Bridge Analytics", "Flash Loan Monitoring",
        ]),
        ("nft", "NFT & Digital Assets", "management", [
            "NFT Marketplace Dashboard", "Collection Analytics", "Minting Activity Tracker",
            "Floor Price Monitoring", "Trait Rarity Analytics", "Wallet Portfolio Dashboard",
            "Market Trend Analysis", "Creator Royalty Tracking", "Smart Contract Audit Status",
            "Metadata Management", "IPFS Storage Analytics", "NFT Lending & Collateral",
        ]),
        ("dao", "DAO & Governance", "management", [
            "Proposal Voting Dashboard", "Token Holder Analytics", "Treasury Management",
            "Delegation & Voting Power", "Governance Participation Metrics", "Multi-Sig Wallet Management",
            "Budget Allocation Dashboard", "Sub-DAO Performance", "Governance Forum Analytics",
            "Quorum Tracking", "Voter Apathy Analysis", "Constitutional Compliance",
        ]),
        ("infra_bc", "Blockchain Infrastructure", "monitoring", [
            "Node Health Dashboard", "Network Throughput Analytics", "Block Time Monitoring",
            "Validator Performance", "Staking Analytics Dashboard", "Network Security Metrics",
            "Smart Contract Deployment Tracker", "Gas Price Oracle", "Mempool Analytics",
            "Chain Reorganization Monitor", "Fork Management Dashboard", "Upgrade Proposal Tracking",
        ]),
        ("security_bc", "Web3 Security", "security", [
            "Smart Contract Audit Dashboard", "Rug Pull Detection", "Phishing Site Monitoring",
            "Wallet Compromise Alerts", "Transaction Monitoring (AML)", "Bridge Security Analytics",
            "Oracle Manipulation Detection", "Governance Attack Prevention", "Incident Response Dashboard",
            "Bug Bounty Management", "Compliance Monitoring", "Threat Intelligence Feed",
        ]),
        ("enterprise_bc", "Enterprise Blockchain", "pipeline", [
            "Permissioned Network Management", "Consensus Configuration Dashboard", "Private Transaction Management",
            "On-Chain Identity & Credentials", "Supply Chain Provenance", "Tokenized Asset Management",
            "Regulatory Compliance Dashboard", "Integration with Legacy Systems", "Performance Benchmarking",
            "Governance Framework", "Audit Trail & Reporting", "Multi-Chain Orchestration",
        ]),
    ]),

    # -- 25. DATA ENGINEERING & MLOPS --

    ("data_engineering", "Data Engineering & MLOps", "DAT", "#06b6d4", [
        ("pipeline_d", "Data Pipeline Management", "pipeline", [
            "ETL/ELT Pipeline Dashboard", "Data Ingestion Monitor", "Transformation Analytics",
            "Schema Registry Management", "Data Quality Rules Engine", "Pipeline Error Tracking",
            "Data Lineage Visualization", "Schedule & Orchestration (Airflow)", "Backfill Management",
            "Pipeline Performance Analytics", "Data Contract Management", "Cost-per-Pipeline Analytics",
        ]),
        ("warehouse", "Data Warehouse & Lake", "monitoring", [
            "Query Performance Dashboard", "Storage Usage Analytics", "Partition Management",
            "Data Freshness Monitor", "Cost Optimization Dashboard", "Compute Resource Analytics",
            "Data Distribution Analytics", "Table Schema Evolution", "Materialized View Management",
            "Data Retention Policy Dashboard", "Cross-Region Replication", "Data Sampling Tools",
        ]),
        ("quality_d", "Data Quality & Governance", "management", [
            "Data Quality Scorecard", "Anomaly Detection Dashboard", "Data Profiling Analytics",
            "Master Data Management", "Reference Data Management", "Data Catalog Dashboard",
            "Data Stewardship Workflow", "GDPR Data Discovery", "PII Detection & Classification",
            "Data Access Governance", "Data Breach Response Dashboard", "Quality SLA Tracking",
        ]),
        ("mlops", "MLOps & Model Management", "automation", [
            "Model Training Dashboard", "Experiment Tracking (MLflow)", "Model Registry & Versioning",
            "Feature Store Management", "Model Monitoring & Drift", "A/B Testing for Models",
            "GPU Resource Management", "Model Deployment Pipeline", "Bias & Fairness Dashboard",
            "Model Explainability Dashboard", "Training Data Management", "Model Cost Analytics",
        ]),
        ("streaming", "Real-Time Streaming", "stream", [
            "Kafka Cluster Dashboard", "Stream Processing Monitor", "Event Queue Analytics",
            "Latency Monitoring Dashboard", "Throughput Analytics", "Consumer Lag Tracking",
            "Schema Evolution Management", "Dead Letter Queue Monitor", "Real-Time Aggregation Dashboard",
            "Complex Event Processing", "Stream Replication Status", "Backpressure Monitoring",
        ]),
        ("bi", "Business Intelligence & Analytics", "dashboard", [
            "Report Builder Dashboard", "Visualization Library", "Self-Service Analytics Portal",
            "Dashboard Performance Analytics", "User Adoption Metrics", "Query Cost Analytics",
            "Embedded Analytics Dashboard", "Mobile Analytics Dashboard", "Scheduled Report Management",
            "Data Storytelling Tools", "Collaborative Analytics", "Natural Language Query Interface",
        ]),
    ]),

    # -- 26. PROJECT MANAGEMENT & PPM --

    ("project_management", "Project Management & PPM", "PPM", "#3b82f6", [
        ("portfolio", "Project Portfolio Management", "dashboard", [
            "Portfolio Health Dashboard", "Resource Capacity Planning", "Strategic Alignment Scoring",
            "Investment Prioritization Matrix", "Benefits Realization Tracking", "Portfolio Risk Dashboard",
            "Stage Gate Process", "Program Performance Analytics", "Dependency Mapping Dashboard",
            "Budget Allocation by Portfolio", "Strategic Initiative Tracking", "Portfolio Balance Scorecard",
        ]),
        ("execution", "Project Execution", "management", [
            "Gantt Chart & Timeline Dashboard", "Task Management Board", "Resource Assignment Tracker",
            "Milestone & Deliverable Tracker", "Critical Path Analysis Dashboard", "Change Request Pipeline",
            "Risk Register & Mitigation", "Issue Tracking Dashboard", "Status Report Generator",
            "Team Collaboration Hub", "Document Management Center", "Project Calendar Dashboard",
        ]),
        ("agile", "Agile & Scrum", "workflow", [
            "Sprint Planning Dashboard", "Backlog Management Board", "Burndown/Burnup Charts",
            "Velocity Tracking Dashboard", "Sprint Review Analytics", "Retrospective Action Items",
            "Epic & Story Tracking", "Release Planning Dashboard", "WIP Limit Monitoring",
            "Cycle Time Analytics", "Team Happiness Dashboard", "Agile Maturity Assessment",
        ]),
        ("resource_pm", "Resource Management", "management", [
            "Resource Utilization Dashboard", "Skills Matrix & Matching", "Demand vs Supply Analytics",
            "Capacity Planning Forecast", "Time Tracking Dashboard", "Leave & Absence Management",
            "Contractor Management Dashboard", "Resource Cost Analytics", "Allocation Conflict Resolution",
            "Forecast vs Actual Report", "Resource Request Pipeline", "Cross-Project Resource Sharing",
        ]),
        ("pmo", "PMO & Governance", "compliance", [
            "PMO Metrics Dashboard", "Project Health Scorecard", "Methodology Compliance Tracking",
            "Lessons Learned Repository", "Project Audit Dashboard", "Benefits Realization Report",
            "Investment Review Board", "Project Categorization", "Quality Gate Management",
            "Communication Plan Dashboard", "Stakeholder Engagement Tracker", "PMO Service Catalog",
        ]),
        ("financial_pm", "Project Financials", "financial", [
            "Budget vs Actual Tracking", "Earned Value Analytics (EVM)", "Cost Forecasting Dashboard",
            "Cash Flow Projection", "Invoice & Payment Tracking", "Profitability by Project",
            "Revenue Recognition (ASC 606)", "Capital vs Operating Expense", "Financial Risk Dashboard",
            "Cross-Charge & Transfer Pricing", "Funding Source Tracking", "Financial Close Process",
        ]),
    ]),

    # -- 27. HUMAN RESOURCES & HCM --

    ("hr", "Human Resources & HCM", "HRM", "#ec4899", [
        ("recruiting", "Talent Acquisition", "pipeline", [
            "Job Posting Analytics Dashboard", "Candidate Pipeline Tracker", "Resume Screening Analytics",
            "Interview Scheduling Dashboard", "Offer Management Pipeline", "Onboarding Workflow Tracker",
            "Recruitment Marketing Analytics", "Diversity Recruitment Dashboard", "Campus Recruiting Tracker",
            "Referral Program Analytics", "Time-to-Hire Dashboard", "Cost-per-Hire Analytics",
        ]),
        ("performance", "Performance Management", "workflow", [
            "Performance Review Dashboard", "OKR & Goal Tracking", "360-Degree Feedback Analytics",
            "Performance Improvement Plans", "Recognition & Rewards Dashboard", "Skill Assessment Platform",
            "Career Development Path", "Succession Planning Dashboard", "Performance Calibration",
            "Continuous Feedback Analytics", "Manager Effectiveness Dashboard", "Employee Growth Tracking",
        ]),
        ("compensation", "Compensation & Benefits", "financial", [
            "Compensation Benchmarking Dashboard", "Pay Equity Analytics", "Total Rewards Statement",
            "Benefits Enrollment Analytics", "401(k)/Retirement Dashboard", "Stock Option Tracking",
            "Commission & Incentive Management", "Payroll Analytics Dashboard", "Compensation Budget Planning",
            "Benefits Cost Analytics", "Wellness Program Dashboard", "Leave Management Analytics",
        ]),
        ("workforce", "Workforce Planning", "analytics", [
            "Headcount Analytics Dashboard", "Turnover & Attrition Analytics", "Workforce Demographics Dashboard",
            "Succession Pipeline Analytics", "Skills Gap Analysis Dashboard", "Organizational Chart Builder",
            "Workforce Cost Analytics", "Hiring Forecast Model", "Employee Engagement Survey",
            "Retention Risk Dashboard", "Internal Mobility Analytics", "Diversity & Inclusion Metrics",
        ]),
        ("hris", "HR Information System", "management", [
            "Employee Database Dashboard", "Time & Attendance Tracking", "Leave Management System",
            "Employee Self-Service Portal", "Document Management (HR)", "Compliance & Policy Tracking",
            "Training & Development Portal", "Benefits Administration", "Employee Records Audit",
            "Org Structure Management", "Position Management Dashboard", "Employee Lifecycle Tracking",
        ]),
        ("culture", "Culture & Engagement", "collaboration", [
            "Employee Engagement Dashboard", "Pulse Survey Analytics", "Culture Assessment Tools",
            "Team Building Activity Tracker", "Internal Communication Analytics", "Employee Recognition Platform",
            "Onboarding Experience Survey", "Alumni Network Dashboard", "DEI Program Analytics",
            "Work-Life Balance Metrics", "Employee Net Promoter Score", "Wellness & Mental Health Dashboard",
        ]),
    ]),

    # -- 28. LEGAL DEPARTMENT & COMPLIANCE --

    ("legal", "Legal Department & Compliance", "LAW", "#64748b", [
        ("contracts", "Contract Management", "workflow", [
            "Contract Lifecycle Dashboard", "Contract Repository Analytics", "Renewal Tracking Dashboard",
            "Obligation Management", "Risk Clause Detection", "Approval Workflow Analytics",
            "Contract Performance Metrics", "Counterparty Management", "SLA Compliance Tracking",
            "Contract Analytics Dashboard", "Template Management", "Negotiation Tracking",
        ]),
        ("regulatory", "Regulatory Compliance", "compliance", [
            "Regulatory Change Monitor", "Compliance Calendar Dashboard", "Policy Management Portal",
            "Training Compliance Tracker", "Audit Finding Dashboard", "Risk Assessment Matrix",
            "Whistleblower Case Management", "Third-Party Due Diligence", "Compliance Testing Analytics",
            "Regulatory Reporting Pipeline", "Code of Conduct Tracking", "Conflict of Interest Disclosure",
        ]),
        ("privacy_l", "Privacy & Data Protection", "security", [
            "Data Processing Inventory", "Privacy Impact Assessments", "Data Subject Access Requests (DSAR)",
            "Consent Management Dashboard", "Breach Notification Management", "Vendor Privacy Assessments",
            "Privacy Training Management", "Data Retention Policy Dashboard", "Cross-Border Data Transfer",
            "Privacy Program Reporting", "CCPA/CPRA Compliance", "GDPR Compliance Dashboard",
        ]),
        ("ip", "Intellectual Property", "management", [
            "IP Portfolio Dashboard", "Patent Filing Pipeline", "Trademark Management",
            "IP Enforcement Tracker", "Licensing Revenue Dashboard", "IP Valuation Analytics",
            "Freedom-to-Operate Analysis", "IP Due Diligence Pipeline", "Trade Secret Registry",
            "IP Infringement Monitoring", "Competitor IP Landscape", "IP Maintenance Calendar",
        ]),
        ("litigation", "Litigation Management", "pipeline", [
            "Case Tracking Dashboard", "Litigation Cost Analytics", "Document Production Tracker",
            "E-Discovery Pipeline", "Expert Witness Database", "Settlement Analysis Dashboard",
            "Court Filing Tracker", "Litigation Hold Management", "Deposition Management",
            "Trial Preparation Dashboard", "Post-Litigation Analytics", "Outside Counsel Management",
        ]),
        ("ethics", "Ethics & Investigations", "workflow", [
            "Ethics Complaint Dashboard", "Investigation Case Management", "Conflict of Interest Tracking",
            "Anti-Bribery Compliance", "Code of Ethics Dashboard", "Ethics Training Analytics",
            "Investigation Timeline Builder", "Evidence Management", "Witness Interview Tracking",
            "Investigation Report Generator", "Remediation Tracking", "Ethics Program Metrics",
        ]),
    ]),

    # -- 29. CUSTOM INDUSTRY-SPECIFIC --

    ("industry_custom", "Custom Industry-Specific", "IND", "#14b8a6", [
        ("oil_gas", "Oil & Gas Upstream", "monitoring", [
            "Seismic Data Management", "Well Planning & Drilling Optimization", "Reservoir Simulation & Modeling",
            "Production Optimization", "Equipment Integrity Management", "HSE Compliance Monitoring",
            "Supply Chain Management", "Financial Modeling & Forecasting", "Regulatory Compliance",
            "Environmental Impact Assessment",
        ]),
        ("mining", "Mining & Metals", "monitoring", [
            "Mine Planning & Optimization", "Equipment Fleet Management", "Processing Plant Optimization",
            "Safety Monitoring & Compliance", "Environmental Management", "Supply Chain Optimization",
            "Financial Performance Tracking", "Regulatory Compliance", "Community Relations Management",
            "Sustainability Reporting",
        ]),
        ("automotive_ind", "Automotive Manufacturing", "pipeline", [
            "Production Line Optimization", "Quality Control & Defect Tracking", "Supply Chain Management",
            "Dealer Network Management", "Connected Vehicle Data", "Recall Management",
            "Warranty Management", "EV Battery Management", "Autonomous Vehicle Development",
            "Sustainability & Emissions Tracking",
        ]),
        ("aerospace_ind", "Aerospace & Aviation", "monitoring", [
            "Aircraft Maintenance Tracking", "Flight Operations Management", "Airline Route Optimization",
            "Passenger Experience Management", "Safety Management Systems", "Regulatory Compliance",
            "Supply Chain Management", "Fuel Optimization", "Crew Scheduling & Management",
            "Aircraft Configuration Management",
        ]),
        ("healthcare_payer", "Healthcare Payer", "financial", [
            "Claims Processing & Management", "Provider Network Management", "Member Enrollment & Eligibility",
            "Utilization Management", "Fraud, Waste & Abuse Detection", "Quality Improvement Programs",
            "Actuarial Analysis", "Regulatory Compliance", "Customer Service Management",
            "Analytics & Reporting",
        ]),
        ("insurance", "Insurance (P&C)", "financial", [
            "Policy Administration", "Claims Management", "Underwriting Automation",
            "Actuarial Modeling", "Reinsurance Management", "Agent & Broker Management",
            "Regulatory Compliance", "Fraud Detection", "Customer Engagement",
            "Analytics & Reporting",
        ]),
        ("real_estate_ind", "Real Estate", "management", [
            "Property Listing Management", "Transaction Management", "Client Relationship Management",
            "Market Analysis Tools", "Property Valuation", "Lease Administration",
            "Facility Management", "Investment Analysis", "Compliance & Regulatory",
            "Marketing & Lead Generation",
        ]),
        ("education_ind", "Education (K-12)", "content", [
            "Student Information Systems", "Learning Management Systems", "Attendance Tracking",
            "Grade Book Management", "Parent Communication", "Transportation Management",
            "Food Service Management", "Facility Management", "Staff Management",
            "Regulatory Compliance",
        ]),
        ("nonprofit", "Non-Profit", "collaboration", [
            "Donor Management", "Fundraising Campaign Management", "Volunteer Management",
            "Grant Management", "Program Impact Tracking", "Event Management",
            "Communication Tools", "Financial Management", "Compliance & Reporting",
            "Community Engagement",
        ]),
        ("agriculture_ind", "Agriculture (Commercial)", "monitoring", [
            "Crop Planning & Management", "Equipment Fleet Management", "Weather Monitoring & Forecasting",
            "Market Price Tracking", "Supply Chain Management", "Labor Management",
            "Financial Management", "Regulatory Compliance", "Sustainability Tracking",
            "Precision Agriculture Tools",
        ]),
    ]),

    # -- 21. DEVOPS & PLATFORM ENGINEERING --


    # -- 23. CRM & CUSTOMER DATA PLATFORM --
    ("crm", "CRM & Customer Data Platform", "CRM", "#10b981", [
        ("sales", "Sales Force Automation", "pipeline", [
            "Lead Capture (Multi-Channel)", "Lead Scoring with ML", "Lead Routing & Assignment Rules",
            "Opportunity Pipeline Management", "Sales Stage Progression Tracking", "Quote Generation & CPQ",
            "Territory Management & Alignment", "Sales Forecasting with AI", "Win/Loss Analysis & Conversion",
            "Activity Logging & Timeline Views", "Sales Playbooks & Sequence Automation", "Multi-Currency Deal Management",
            "Approval Workflows for Discounts", "Sales Contest & Gamification", "Revenue Attribution Modeling",
        ]),
        ("contacts", "Contact & Account Management", "management", [
            "360-Degree Customer View", "Contact Deduplication & Merging", "Account Hierarchy Management",
            "Relationship Mapping & Org Charts", "Communication History Aggregation", "Social Media Profile Linking",
            "Custom Field Management", "Tagging & Segmentation", "Import/Export with Validation",
            "GDPR Consent Management per Contact", "Do-Not-Contact List Management", "Contact Enrichment (3rd Party)",
            "Company News & Trigger Event Alerts", "Account Scoring & Prioritization", "Partner & Vendor Relationship Tracking",
        ]),
        ("marketing_crm", "Marketing Automation", "automation", [
            "Email Campaign Builder & Templates", "Drip Campaign & Nurture Sequences", "Landing Page Builder (A/B Testing)",
            "Form Builder with Progressive Profiling", "Social Media Scheduling & Analytics", "Content Management for Marketing",
            "Campaign Attribution Modeling", "Multi-Touch Attribution (Linear/Time-Decay)", "MQL Handoff to Sales",
            "Event & Webinar Management", "SMS & Push Notification Campaigns", "Direct Mail Campaign Tracking",
            "Influencer Marketing Management", "Brand Asset Management", "Marketing Calendar & Content Planning",
        ]),
        ("support", "Customer Service & Support", "collaboration", [
            "Ticket Management with SLA Tracking", "Omnichannel Support (Email/Chat/Phone)", "Knowledge Base Management & Analytics",
            "Customer Self-Service Portal", "Live Chat with Co-Browsing", "Chatbot Management & Training",
            "Case Escalation & Routing Rules", "Customer Satisfaction Surveys (CSAT)", "First Contact Resolution Tracking",
            "Average Handle Time Optimization", "Quality Assurance Scoring", "Agent Coaching & Feedback Tools",
            "Customer Effort Score Tracking", "Ticket Categorization & Prioritization", "SLA Breach Prediction & Prevention",
        ]),
        ("analytics_crm", "Analytics & Reporting", "analytics", [
            "Sales Dashboard with KPI Tracking", "Marketing ROI Analysis", "Customer Lifetime Value (CLV) Calculation",
            "Churn Prediction & Retention Analytics", "Pipeline Velocity Metrics", "Activity & Productivity Reports",
            "Revenue Forecasting with Confidence Intervals", "Cohort Analysis for Customer Segments", "Custom Report Builder with Scheduling",
            "Real-Time Analytics Dashboard", "Executive Summary Reports", "Team Performance Comparisons",
            "Win Rate Analysis by Segment", "Deal Size & Cycle Time Analytics", "Customer Acquisition Cost (CAC) Tracking",
        ]),
        ("workflows", "Workflow Automation", "automation", [
            "Visual Workflow Builder (Drag-and-Drop)", "If/Then/Else Conditional Logic", "Time-Based Trigger Automation",
            "Cross-Object Workflow Actions", "Approval Process Automation", "Email Alert & Task Creation",
            "Data Validation & Enrichment", "Duplicate Detection & Prevention", "Custom Notification Rules",
            "Integration Actions (API/Webhooks)", "Bulk Action Automation", "Scheduled Job Management",
            "Error Handling & Retry Logic", "Audit Trail for All Automation", "Version Control for Workflows",
        ]),
        ("collaboration_crm", "Collaboration & Communication", "collaboration", [
            "Internal Team Messaging", "Deal Collaboration Threads", "@Mentions & Notifications",
            "Document Sharing & Co-Editing", "Meeting Scheduling with Calendar Sync", "Video Conferencing Integration",
            "Voice Notes & Transcription", "Task Assignment & Tracking", "Shared Dashboards & Reports",
            "Cross-Department Collaboration Spaces", "Activity Feed & News Stream", "Mobile App for On-the-Go Access",
            "Offline Mode with Sync", "Voice-to-Text Note Taking", "Meeting Notes & Action Items",
        ]),
        ("customization", "Customization & Configuration", "content", [
            "Custom Objects & Fields", "Page Layout Customization", "Record Type Management",
            "Validation Rule Configuration", "Formula Field Builder", "Custom Report Types",
            "Dashboard Widget Library", "Application Menu Customization", "UI Theme & Branding",
            "Mobile Layout Customization", "Email Template Builder", "Letterhead & Document Templates",
            "Custom List Views & Filters", "Global Search Configuration", "Data Import Wizard",
        ]),
        ("integrations_crm", "Integration & Data Management", "integration", [
            "ERP Integration (SAP/Oracle/NetSuite)", "Accounting Software Sync (QuickBooks/Xero)", "Email Provider Integration (Gmail/Outlook)",
            "Calendar Sync (Google/Apple/Exchange)", "Social Media Platform Integration", "Customer Data Platform (CDP) Connection",
            "Data Cleansing & Standardization", "ETL Pipeline Management", "API Integration Management",
            "Single Sign-On (SSO) Configuration", "Data Backup & Recovery", "Sandbox Environment Management",
            "Change Set Deployment", "Data Migration Tools", "Real-Time Data Sync Monitoring",
        ]),
        ("ai_crm", "AI & Intelligence", "analytics", [
            "Predictive Lead Scoring", "Next Best Action Recommendations", "NLP for Email Processing",
            "Sentiment Analysis on Communications", "Conversation Intelligence & Transcription", "Deal Risk Assessment",
            "Customer Churn Prediction", "Product Recommendation Engine", "Sales Coaching AI",
            "Automated Data Entry & Enrichment", "Intelligent Task Prioritization", "Forecast Accuracy Improvement",
            "Document Intelligence & OCR", "AI-Powered Search & Discovery", "Smart Scheduling Assistant",
        ]),
    ]),

]

# Build lookup dictionaries
INDUSTRY_BY_ID = {ind[0]: ind for ind in INDUSTRIES_CONFIG}

def get_all_industries():
    """Return list of all industry summaries."""
    return [{"id": ind[0], "name": ind[1], "icon": ind[2], "color": ind[3],
             "categories": len(ind[4]),
             "features": sum(len(cat[3]) for cat in ind[4])}
            for ind in INDUSTRIES_CONFIG]

def get_industry(industry_id):
    """Return full industry config by ID."""
    ind = INDUSTRY_BY_ID.get(industry_id)
    if not ind:
        return None
    return {
        "id": ind[0], "name": ind[1], "icon": ind[2], "color": ind[3],
        "categories": {
            cat[0]: {"name": cat[1], "template": cat[2],
                     "features": {f.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "_").replace("&", "and").replace(",", "").replace(".", ""): {"name": f, "type": FEATURE_TEMPLATES.get(cat[2], FEATURE_TEMPLATES["management"])["feature_types"][i % len(FEATURE_TEMPLATES.get(cat[2], FEATURE_TEMPLATES["management"])["feature_types"])], "realtime": (i % 10) < int(FEATURE_TEMPLATES.get(cat[2], FEATURE_TEMPLATES["management"])["realtime_ratio"] * 10)}
                                  for i, f in enumerate(cat[3])}}
            for cat in ind[4]
        }
    }

def get_industry_feature_ids(industry_id):
    """Get all feature IDs for an industry."""
    ind = INDUSTRY_BY_ID.get(industry_id)
    if not ind:
        return []
    features = []
    for cat in ind[4]:
        for i, f in enumerate(cat[3]):
            fid = f.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "_").replace("&", "and").replace(",", "").replace(".", "")
            features.append({"category": cat[0], "id": fid, "name": f})
    return features

# Count total features
TOTAL_FEATURES = sum(sum(len(cat[3]) for cat in ind[4]) for ind in INDUSTRIES_CONFIG)
TOTAL_INDUSTRIES = len(INDUSTRIES_CONFIG)
