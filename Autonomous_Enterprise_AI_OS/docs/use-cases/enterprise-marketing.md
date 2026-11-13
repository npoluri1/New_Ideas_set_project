# Use Case: Enterprise Marketing Campaign Optimization

## Scenario
A large enterprise marketing team needs to plan, execute, and optimize a multi-channel campaign across email, LinkedIn, Twitter, and display ads with a $250K budget.

## Step 1: Submit Objective
```bash
curl -X POST http://localhost:8080/api/v1/os/objectives \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Plan and execute Q2 product launch campaign across email, LinkedIn, Twitter, and display",
    "priority": 1,
    "context": {
      "budget": 250000,
      "channels": ["email", "linkedin", "twitter", "display"],
      "target_audience": "enterprise decision-makers 30-55",
      "tone": "professional-authoritative",
      "kpis": ["impressions", "ctr", "conversions", "roi", "pipeline_generated"],
      "timeline": "2026-04-01 to 2026-06-30"
    }
  }'
```

## Step 2: AI OS Processes
1. **Orchestrator Agent** decomposes into: planning, audience segmentation, content creation, channel execution, budget optimization, compliance review
2. **Planning Agent** creates Gantt schedule with resource allocation and risk assessment
3. **Execution Agents** (parallel): Content writes copy, Audience segmenter identifies targets, Budget optimizer allocates spend
4. **Monitoring Agent** tracks real-time metrics from Kafka analytics stream
5. **Governance Agent** validates GDPR compliance, masks PII, generates audit trail

## Step 3: Check Status
```bash
curl http://localhost:8080/api/v1/os/objectives/task-1234
```

## Step 4: Result
The AI OS returns a complete campaign plan with:
- Channel-specific budget allocation
- Content calendar with draft copy
- Audience segments with predicted LTV
- Real-time analytics dashboard
- Compliance approval with audit trail
- ROI projections with confidence intervals

## Value Delivered
- 80% reduction in campaign planning time (weeks → hours)
- Dynamic budget reallocation based on real-time performance
- Automatic compliance checking across 15+ regulations
- Complete audit trail for regulatory reporting
- Self-optimizing campaigns that improve CTR by 35% average
