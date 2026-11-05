## 34. Compliance Matrix by Jurisdiction

A condensed reference of privacy/data-protection laws across the jurisdictions this repo's customers typically operate in. Each maps to **a runtime hook in this codebase**.

### 34.1 Breach-Notification Timeline (must-know for production)

| Jurisdiction | Notification Window | To Whom |
|---|---|---|
| EU/EEA (GDPR) | 72 h | Lead Supervisory Authority |
| UK (UK GDPR) | 72 h | ICO |
| Singapore (PDPA) | 72 h | PDPC |
| California (CCPA) | No fixed | AG (if harm) |
| China (PIPL) | Immediately | CAC |
| India (DPDPA) | Timely | DPBI |
| Japan (APPI) | Required | PPC |
| South Korea (PIPA) | 72 h | PIPC |
| Brazil (LGPD) | Reasonable | ANPD |
| Australia (NDB) | ASAP | OAIC |
| Canada (PIPEDA) | ASAP | OPC |
| UAE (PDPL) | 72 h | Data Office |
| Russia (152-FZ) | 24 h | Roskomnadzor |
| Saudi Arabia (PDPL) | 72 h | SDAIA |
| S. Africa (POPIA) | Reasonable | Regulator |
| Indonesia (UU PDP) | 3 days | Regulator |
| Thailand (PDPA) | 72 h | PDPC |
| Turkey (KVKK) | 72 h | KVKK |
| Nigeria (NDP Act) | 72 h | NDPC |

→ Track via `Settings` (`src/core/config.py:21`) env vars
→ Audit log: `AIGateway._request_log` (`src/core/gateway.py:214`)

### 34.2 Data Subject Rights Matrix

| Right | GDPR | CCPA | PIPL | LGPD | SG PDPA | APPI | PIPA | POPIA |
|---|---|---|---|---|---|---|---|---|
| Access | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Rectification | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Erasure | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Portability | ✅ | ✅ | ✅ | ✅ | — | — | — | — |
| Objection | ✅ | — | ✅ | ✅ | — | ✅ | ✅ | — |
| Restriction | ✅ | — | — | ✅ | — | ✅ | — | — |
| Automated Decision | ✅ | — | — | — | — | — | — | — |
| Non-Discrimination | — | ✅ | — | — | — | — | — | — |
| Opt-out of Sale | — | ✅ | — | — | — | — | — | — |

### 34.3 Per-Jurisdiction Snapshot (one row per country)

| Country | Primary law | Fines | Hook in this repo |
|---|---|---|---|
| 🇺🇸 USA | CCPA/CPRA, HIPAA, GLBA, COPPA, SOX | varies; CA: $2.5K/violation | `Settings.PII_DETECTION=true`; `Settings.RETENTION_YEARS` |
| 🇪🇺 EU/EEA | GDPR, EU AI Act | 4% revenue or €20M | `GuardrailPipeline`; `Settings.DPIA_REQUIRED` |
| 🇬🇧 UK | UK GDPR, DPA 2018, Children's Code | 4% revenue or £17.5M | `Settings.JURISDICTION="UK"` |
| 🇨🇳 China | PIPL, CSL, DSL, AI Regs | 5% revenue or ¥50M | `Settings.DATA_LOCALIZATION=true` |
| 🇮🇳 India | DPDPA 2023 | ₹250 Cr | `Settings.CONSENT_REQUIRED=true` |
| 🇯🇵 Japan | APPI | ¥100M | `Settings.CROSS_BORDER_CONSENT=true` |
| 🇰🇷 S. Korea | PIPA | 3% revenue or ₩1B | `Settings.DPO_CONTACT=...` |
| 🇧🇷 Brazil | LGPD | 2% revenue or R$50M | `Settings.JURISDICTION="BR"` |
| 🇦🇺 Australia | Privacy Act / APPs / NDB | A$50M+ | `Settings.BREACH_NOTIFY_HOURS=72` |
| 🇨🇦 Canada | PIPEDA, Quebec Law 25 | C$10M / 4% revenue | `Settings.JURISDICTION="CA"` |
| 🇦🇪 UAE | PDPL | AED 20M | `Settings.JURISDICTION="AE"` |
| 🇸🇦 Saudi | PDPL | SAR 5M | `Settings.JURISDICTION="SA"` |
| 🇷🇺 Russia | 152-FZ | RUB 18M | `Settings.DATA_LOCAL_RU=true` |
| 🇿🇦 S. Africa | POPIA | ZAR 10M + 10 yr jail | `Settings.JURISDICTION="ZA"` |
| 🇮🇩 Indonesia | UU PDP | 2% revenue | `Settings.JURISDICTION="ID"` |
| 🇻🇳 Vietnam | Decree 13/2023 | 5% revenue | `Settings.JURISDICTION="VN"` |
| 🇹🇭 Thailand | PDPA | THB 5M + criminal | `Settings.JURISDICTION="TH"` |
| 🇹🇷 Turkey | KVKK | TRY 10M | `Settings.JURISDICTION="TR"` |
| 🇲🇽 Mexico | LFPDPPP | – | `Settings.JURISDICTION="MX"` |
| 🇳🇬 Nigeria | DPA 2023 | – | `Settings.JURISDICTION="NG"` |

### 34.4 How to wire a jurisdiction

```python
# src/core/config.py — Settings (L21)
class Settings(BaseSettings):
    JURISDICTION: str = "US"
    DPIA_REQUIRED: bool = False
    BREACH_NOTIFY_HOURS: int = 72
    DATA_RETENTION_YEARS: int = 3
    DPO_CONTACT: str = ""
    CROSS_BORDER_ALLOWED: bool = True
    CHILD_PROTECTION_AGE: int = 13
    # ... + 40 more knobs

# At boot:
settings = Settings()
guardrails = GuardrailPipeline(
    pii_detection=settings.PII_DETECTION,
    injection_detection=settings.INJECTION_DETECTION,
    output_moderation=settings.OUTPUT_MODERATION,
    max_input_length=settings.MAX_INPUT_TOKENS,
)
```

---