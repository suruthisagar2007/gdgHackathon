# Tessa_v2.0_HackathON

Vaigai-Sense is an AI-powered Digital Twin for Madurai’s drainage network. Using Graph Neural Networks & weather APIs, it predicts sewage overflows 24 hours in advance without expensive hardware. It maps high-risk "choke points" in areas like Sellur to provide a proactive desilting roadmap, stopping raw sewage from reaching the Vaigai River.

## Vaigai-Sense Project Requirements (A to Z)

### A. Architecture & Scope
- Define the digital twin boundaries: drains, manholes, pumping stations, outfalls, treatment plants, and river interaction zones.
- Specify 24-hour forecast horizon with hourly update cycles.
- Identify use cases: overflow prediction, choke-point risk ranking, desilting planning, and emergency alerts.

### B. Baseline Data Collection
- Collect ward-level and street-level drainage maps (GIS shapefiles or GeoJSON).
- Gather historical desilting logs, complaint records, overflow incidents, and maintenance tickets.
- Build a baseline inventory of node attributes (diameter, depth, material, age, connectivity).

### C. Connectivity & Graph Modeling
- Convert drainage topology into a graph (nodes: junctions/manholes; edges: pipe segments/flow paths).
- Validate graph connectivity and resolve disconnected or duplicate segments.
- Store directionality and capacity constraints for realistic flow propagation.

### D. Data Governance
- Define data ownership across municipal teams, vendors, and project operators.
- Establish ingestion standards (schema, frequency, validation rules).
- Set data retention and archival policies.

### E. Environmental & Weather Inputs
- Integrate weather API feeds (rainfall intensity, cumulative precipitation, humidity, wind, alerts).
- Add optional upstream catchment indicators and local rain-gauge corrections.
- Implement fallback strategy for missing or delayed weather data.

### F. Feature Engineering
- Prepare time-series features: lagged rainfall, recent overflow events, cleaning recency, seasonal trends.
- Build graph-structural features: degree, centrality, downstream dependency, bottleneck influence.
- Include socio-spatial risk features: population density, market zones, and sensitive institutions.

### G. GNN Model Requirements
- Select suitable GNN class (GCN/GAT/GraphSAGE/temporal GNN) for spatio-temporal forecasting.
- Support multi-step prediction up to 24 hours ahead.
- Output calibrated risk probability and severity level per node/edge.

### H. Hardware & Deployment Constraints
- Ensure solution runs with minimal sensor dependency (using existing records and weather data first).
- Support deployment on commodity cloud VMs or municipal datacenter infrastructure.
- Document CPU/GPU requirements for training and inference.

### I. Integration Interfaces
- Provide REST/GraphQL APIs for forecast retrieval, alert subscriptions, and maintenance planning.
- Enable import/export with existing municipal systems (ticketing, GIS, dashboard tools).
- Add webhook support for downstream alerting channels.

### J. Jurisdiction & Compliance
- Align with local government IT security norms and procurement requirements.
- Comply with India data protection and municipal data-sharing rules.
- Maintain auditable logs for decision support and policy review.

### K. KPI & Success Metrics
- Define prediction KPIs: precision/recall, F1, AUROC, lead-time reliability.
- Define civic KPIs: reduction in overflow incidents, reduced response time, desilting efficiency gains.
- Define environmental KPIs: reduced untreated discharge into Vaigai River.

### L. Labeling & Ground Truth
- Standardize incident labeling for overflow/no-overflow and severity classes.
- Build verified historical training labels from municipal records + field validation.
- Create ongoing feedback loop from field teams to improve labels.

### M. Monitoring & Observability
- Monitor data drift, model drift, and API uptime.
- Track prediction confidence, false alarms, and missed events by zone.
- Add dashboard for operational metrics and model-health indicators.

### N. Notification & Alerting
- Configure risk-tier alerts (low/medium/high/critical).
- Send proactive alerts to sanitation teams with location, ETA-to-overflow, and recommended action.
- Support SMS/WhatsApp/email/push channels depending on municipal workflow.

### O. Operations Workflow
- Define SOPs for pre-monsoon, monsoon, and emergency operation modes.
- Attach recommended desilting playbooks for each risk tier.
- Include escalation matrix for unresolved high-risk choke points.

### P. Performance Requirements
- Target inference latency (e.g., <5 minutes for full-city refresh).
- Ensure daily data ingestion and hourly forecast updates.
- Maintain high availability for dashboard and API during heavy rainfall periods.

### Q. Quality Assurance
- Implement data-quality checks: null rates, schema mismatch, geospatial consistency.
- Add model QA checks: backtesting, threshold tuning, calibration testing.
- Validate geospatial outputs against known hotspots like Sellur.

### R. Reliability & Resilience
- Add retry logic and caching for third-party API failures.
- Maintain backup forecast mode using historical climatology if weather API is down.
- Define disaster recovery and business continuity procedures.

### S. Security Requirements
- Enforce role-based access control for operators, analysts, and admins.
- Encrypt data in transit and at rest.
- Maintain security audits, vulnerability scanning, and key rotation practices.

### T. Testing Strategy
- Unit tests for data pipelines, feature transformers, and model wrappers.
- Integration tests for API workflows and dashboard map layers.
- Simulation tests for extreme rainfall scenarios and drainage stress cases.

### U. User Experience & Dashboard
- Provide map-first UI with color-coded choke-point risk and forecast timeline.
- Add filters by ward, street, risk tier, and infrastructure type.
- Show explainability hints (top contributing factors) for each prediction.

### V. Validation with Field Teams
- Run pilot validation in high-risk neighborhoods (e.g., Sellur).
- Compare predictions with real-time on-ground observations.
- Incorporate sanitation engineer feedback before citywide rollout.

### W. Workflow Automation
- Auto-generate daily desilting priority lists.
- Auto-create maintenance tickets for critical choke points.
- Auto-close or downgrade risks when follow-up confirms mitigation.

### X. eXplainability & Trust
- Provide interpretable summaries for why each location is flagged.
- Log feature-attribution snapshots for post-incident analysis.
- Include confidence bands and uncertainty-aware messaging.

### Y. Year-round Sustainability
- Plan annual model retraining and pre-monsoon recalibration.
- Budget for API subscriptions, compute, and support staff.
- Build municipal capacity through training and documentation.

### Z. Zero-Discharge Goal Alignment
- Tie prioritization logic to minimizing sewage entry into Vaigai River.
- Track prevented overflow volume estimates and river-impact indicators.
- Publish periodic impact reports for governance and public transparency.
