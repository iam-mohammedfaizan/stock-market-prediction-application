# Enterprise Stock Market Prediction Platform
## End-to-End Solution Plan (Build Approach) — DRAFT FOR REVIEW ONLY

> **Status:** DRAFT — AWAITING APPROVAL
> **Document type:** Solution architecture + delivery plan
> **Contains:** Architecture, project structure, execution roadmap, standards, acceptance criteria
> **Does NOT contain:** Any working code, application logic, or infrastructure implementation
> **Action required:** Review this document and confirm before any code or development begins.

---

## 1. Executive Summary

This document describes **how** the Enterprise Stock Market Prediction Platform will be built — the architecture, the technology decisions, the proposed repository structure, and the phase-by-phase execution plan. It is intentionally a **plan, not an implementation**. No code will be written until this plan is approved.

The platform lets users enter a stock symbol (AAPL, TSLA, MSFT, INFY, TCS, ...) and receive a **next 1-hour prediction** including current price, predicted price, confidence score, trend direction, buy/sell signals, risk score, and interactive charts. It is delivered as a cloud-native, secure, highly available system across a classic **3-Tier Architecture** plus a dedicated **ML Layer**, deployed on **AWS**, delivered through a full **DevOps lifecycle**.

### Delivery approach in one line
> Design-first and approval-gated: finalize architecture (this doc) → scaffold → build tier-by-tier → automate everything (IaC + CI/CD) → harden security → prove quality with tests/SLOs → ship runbooks.

---

## 2. Guiding Principles

| Principle | How it is applied |
|---|---|
| Clean Architecture | Dependency rule inward; domain independent of frameworks/DB; ports & adapters |
| Domain-Driven Design | Bounded contexts: Auth/User, Stock Data, Prediction, Portfolio, Notification |
| Microservices (pragmatic) | Independently deployable services behind an API Gateway/BFF; start modular, split where justified |
| 12-Factor App | Config via env/secrets, stateless containers, logs to stdout, disposability |
| API-First | OpenAPI 3.1 contracts authored before implementation |
| Infrastructure as Code | 100% Terraform; no manual console changes post-bootstrap |
| Security by Design | Zero-trust networking, least privilege IAM, encryption everywhere, OWASP Top 10 |
| Observability by Default | Metrics, logs, traces, and SLOs wired from day one |
| Everything as Code & Reviewed | Branch protection, PR reviews, automated gates |
| Reversible by Default | Blue/green or rolling deploys with automated rollback |

---

## 3. High-Level System Architecture

```text
                            ┌──────────────────────────────────────────────┐
                            │                END USERS / APPS               │
                            └───────────────────────┬──────────────────────┘
                                                    │ HTTPS
                                    ┌───────────────▼────────────────┐
                                    │  Route 53 → CloudFront (S3 SPA) │  Presentation Tier
                                    │  WAF + ACM TLS                  │
                                    └───────────────┬────────────────┘
                                                    │ REST /v1 (JSON, JWT)
                            ┌───────────────────────▼────────────────────────┐
                            │      Application Load Balancer (public)        │
                            └───────────────────────┬────────────────────────┘
                                                    │
          ┌─────────────────────────────────────────▼──────────────────────────────────────────┐
          │                        Business Tier — FastAPI on ECS Fargate                         │
          │  API Gateway/BFF → [Auth] [User] [Stock Data] [Prediction] [Portfolio] [Notification] │
          │  Cross-cutting: JWT/OAuth2, RBAC, rate limit, logging, tracing, caching              │
          └───────────────┬───────────────────────────────┬───────────────────────┬─────────────┘
                          │                               │                       │
                 ┌────────▼────────┐            ┌─────────▼─────────┐    ┌────────▼─────────┐
                 │  ML Inference    │            │  Feature Store     │    │  External Market  │
                 │ Service (FastAPI)│───────────▶│  (Redis+Postgres)  │    │  Data Provider    │
                 │  on ECS Fargate  │            └────────────────────┘    │  (REST/WebSocket) │
                 └────────┬────────┘                                       └───────────────────┘
                          │ MLflow Model Registry
          ┌───────────────▼───────────────────────────────────────────────────────────────────┐
          │                                  Data Tier                                         │
          │  Amazon RDS PostgreSQL (Multi-AZ)  •  ElastiCache Redis  •  TimescaleDB (market data)│
          │  S3 (raw data, model artifacts, backups)                                            │
          └─────────────────────────────────────────────────────────────────────────────────────┘

  Supporting: CloudWatch + Prometheus/Grafana + ELK (logs) • Secrets Manager • ECR • SageMaker (training)
```

### Tier mapping

| Tier | Responsibility | Primary tech |
|---|---|---|
| **Tier 1 — Presentation** | UI, client state, charts, auth flows | React + TypeScript, MUI, Redux Toolkit, Chart.js/Recharts |
| **Tier 2 — Business** | APIs, domain logic, orchestration, auth | Python FastAPI, JWT/OAuth2, RBAC, Redis caching |
| **ML Layer** | Feature engineering, training, registry, inference | LSTM, GRU, XGBoost, RandomForest, Ensemble, MLflow |
| **Tier 3 — Data** | Persistence, cache, time-series | PostgreSQL, Redis, TimescaleDB, S3 |

---

## 4. How I Will Build It — Phased Execution Roadmap

Each phase has a **gate** (acceptance criteria). The next phase starts only after the gate passes. No code is produced until Phase 0 approval.

### Phase 0 — Approval & Foundations (CURRENT GATE)
- Finalize this plan; capture decisions/open questions (Section 16).
- Confirm external market data provider, AWS account/region strategy, domain, and cost envelope.
- Define API contract style, coding standards, branch protections, and definition of done.
- **Gate:** You approve this document + decisions confirmed.

### Phase 1 — Repository & Platform Skeleton
- Create monorepo (or polyrepo) structure (Section 5) with empty module boundaries.
- Tooling baseline: linters/formatters, pre-commit, editorconfig, base CI, licenses, CODEOWNERS.
- Author OpenAPI contracts (no logic), DB schema DDL drafts, ER model, ADR set.
- **Gate:** Structure + contracts reviewed; CI skeleton green.

### Phase 2 — Data Tier (Tier 3)
- PostgreSQL schema for Users, Stocks, Predictions, Transactions, Portfolios, MarketData, AuditLogs.
- TimescaleDB hypertables, retention/compression policies, indexes, backup/restore runbook.
- Redis key strategy and TTLs; migration tooling (Alembic/Flyway-style).
- **Gate:** Migrations apply cleanly to ephemeral DB; seed + backup/restore verified.

### Phase 3 — Business Tier (Tier 2)
- FastAPI services and endpoints (Section 7) behind `/v1`, OpenAPI docs, JWT + refresh, RBAC.
- Stock data integration, caching, rate limiting, structured logging, error model.
- Portfolio, notification, and market-trends services.
- **Gate:** API tests green; contract matches OpenAPI; security checks pass.

### Phase 4 — ML Layer
- Ingestion → cleaning → feature engineering (RSI, MACD, EMA, SMA, Bollinger, sentiment).
- Train/validate LSTM, GRU, XGBoost, RandomForest; build ensemble; 1-hour horizon.
- MLflow tracking + registry, feature store, versioned inference service, drift/accuracy monitoring hooks.
- **Gate:** Reproducible training run; model registered with metrics; inference service returns calibrated confidence.

### Phase 5 — Presentation Tier (Tier 1)
- React/TS app: login, dashboard, search, prediction view, trends, portfolio, history, alerts, admin.
- Redux Toolkit state, MUI design system, charting, error/loading states, a11y basics.
- **Gate:** E2E happy paths pass against staging API; Lighthouse/a11y thresholds met.

### Phase 6 — Containerization & Local Orchestration
- Multi-stage Dockerfiles (frontend, backend, ML), non-root, minimal base images, healthchecks.
- `docker-compose` for full local stack (app + Postgres/Timescale + Redis + MLflow).
- **Gate:** `docker compose up` yields a working stack; images scanned and within size budget.

### Phase 7 — Infrastructure as Code (Terraform)
- Modules: network, ecs, rds, redis, s3, cloudfront, monitoring (+ iam, alb, waf, secrets).
- Environments: dev/staging/prod; remote state (S3+DynamoDB lock); plan in CI, apply gated.
- **Gate:** `terraform plan` clean per env; drift detection; documented bootstrap.

### Phase 8 — CI/CD & Release Engineering
- GitHub Actions pipeline: checkout → lint → unit → integration → security scan → build → push ECR → deploy ECS → smoke → rollback (Section 11).
- Branching strategy, release tagging, migration gating, blue/green or rolling deploy.
- **Gate:** One-click deploy to staging and prod; failed smoke auto-rolls back.

### Phase 9 — Kubernetes/EKS Option
- K8s manifests: Deployments, Services, Ingress, HPA, ConfigMaps, Secrets, PDB, probes.
- Helm/Kustomize overlays; parity with ECS option documented.
- **Gate:** Deploy to EKS dev cluster; HPA scales under load; ingress TLS works.

### Phase 10 — Observability, Security Hardening & Quality Proof
- Prometheus/Grafana dashboards, ELK pipelines, alerts, SLOs; load/perf tests (Locust).
- Security: WAF rules, OWASP Top 10 review, secrets rotation, encryption verification, threat model.
- Coverage ≥ **85%** enforced in CI; pen-test checklist.
- **Gate:** Dashboards live; coverage gate passes; security checklist signed off; runbook validated via game-day.

---

## 5. Proposed Repository / Project Structure

> Monorepo by default (simpler cross-cutting changes, atomic PRs). Can be split into polyrepo later without architecture change. **This is a target structure — no files are created yet.**

```text
enterprise-stock-prediction/
├── README.md
├── SOLUTION_PLAN.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── CHANGELOG.md
├── LICENSE
├── .editorconfig / .gitignore / .pre-commit-config.yaml
├── .github/
│   ├── workflows/            # ci.yml, cd.yml, security.yml, nightly.yml
│   ├── CODEOWNERS
│   └── PULL_REQUEST_TEMPLATE.md
├── docs/
│   ├── architecture/         # C4 + diagrams (drawio/plantuml/mermaid), ADRs
│   ├── api/                  # OpenAPI, Postman collections
│   ├── db/                   # ER diagram, schema docs, backup strategy
│   ├── guides/               # deployment, monitoring, security, runbook
│   └── adr/                  # Architecture Decision Records
├── frontend/                 # Tier 1
│   ├── src/{app,components,features,pages,hooks,services,store,theme,utils,types}
│   ├── public/  tests/  e2e/  Dockerfile  nginx.conf  package.json  tsconfig.json
├── backend/                  # Tier 2 (FastAPI)
│   ├── app/{api/v1,core,domain,services,repositories,models,schemas,middleware,integrations,workers}
│   ├── tests/{unit,integration,api}  alembic/  Dockerfile  pyproject.toml  openapi.yaml
├── ml/                       # ML Layer
│   ├── src/{data,features,models(training),ensemble,inference,registry,monitoring}
│   ├── pipelines/  notebooks/  configs/  tests/  Dockerfile  pyproject.toml  mlflow/
├── database/                 # Tier 3
│   ├── postgres/{schema,migrations,seeds,indexes}
│   ├── timescale/{hypertables,policies}
│   └── backup/  er-diagram/
├── infrastructure/
│   ├── terraform/{modules,environments/{dev,staging,prod},bootstrap}
│   └── kubernetes/{base,overlays,helm,monitoring,ingress}
├── docker/  docker-compose.yml  docker-compose.prod.yml
├── monitoring/
│   ├── prometheus/  grafana/dashboards  elk/{logstash,filebeat,kibana}  alerts/
├── tests/
│   ├── load/ (locust)  performance/  e2e/  security/
├── scripts/                  # bootstrap, migrate, seed, smoke, rollback helpers
└── .env.example
```

---

## 6. Tier 1 — Presentation Layer Plan

| Area | Plan |
|---|---|
| Framework | React + TypeScript (Vite), strict TS |
| UI | Material UI design system; responsive; dark/light; a11y (WCAG 2.1 AA target) |
| State | Redux Toolkit + RTK Query for server state; feature-sliced modules |
| Charts | Recharts for trends/predictions; confidence bands; candlesticks |
| Routing | Role-guarded routes (user vs admin) |
| Auth | OIDC/JWT flow, silent refresh, secure token handling (no tokens in localStorage for prod; prefer httpOnly cookie/BFF) |
| Screens | Login, Dashboard, Search, Prediction View, Market Trends, Portfolio, Prediction History, Alerts, Admin Panel |
| Quality | ESLint + Prettier, Jest/RTL unit tests, Playwright E2E, coverage gate, bundle budget |
| Delivery | S3 static hosting + CloudFront + WAF; cache-busting/versioned assets |

---

## 7. Tier 2 — Business Layer Plan

### Services (bounded contexts)
Auth/User · Stock Data · Prediction · Portfolio · Notification — orchestrated via a BFF/API layer.

### API surface (versioned under `/v1`)

| Method | Path | Purpose | Auth |
|---|---|---|---|
| POST | `/v1/predict` | Create/return 1-hour prediction for a symbol | User |
| GET | `/v1/stocks/{symbol}` | Quote + indicators for symbol | User |
| GET | `/v1/predictions` | List prediction history (filters, pagination) | User |
| POST | `/v1/portfolio` | Add/manage portfolio holding | User |
| GET | `/v1/market-trends` | Aggregate market/sector trends | User |
| GET | `/v1/health` | Liveness/readiness | Public (restricted) |

Plus admin endpoints (user management, audit) under RBAC; auth endpoints (`/v1/auth/login`, `/refresh`, `/logout`).

### Cross-cutting requirements
- **OpenAPI 3.1** auto-generated + served at `/docs`, `/redoc`; contract tests in CI.
- **JWT auth** (access + refresh, rotation), **OAuth2** (authorization code + PKCE) integration.
- **RBAC**: roles `admin`, `analyst`, `user`; permission checks per route.
- **API versioning** via URL path (`/v1`); deprecation policy documented.
- **Rate limiting** per-IP/per-user (Redis token bucket); quotas; 429 semantics.
- **Logging**: structured JSON, correlation/trace IDs, no PII/secrets.
- **Caching**: Redis for quotes/indicators/predictions with short TTLs + stampede protection.
- **Resilience**: timeouts, retries with backoff, circuit breakers to external API.

---

## 8. ML Layer Plan

### Pipeline
`Data Collection → Data Cleaning → Feature Engineering → Training → Validation → Model Registry → Inference`

- **Data sources:** market data provider (REST/WebSocket), historical OHLCV, sentiment feed.
- **Features:** historical price, trading volume, **RSI, MACD, EMA, SMA, Bollinger Bands**, market sentiment.
- **Models:** LSTM, GRU (sequences); XGBoost, RandomForest (tabular); **Ensemble** (stacking/weighted blend).
- **Horizon:** next **1 hour** (configurable for extension to intraday/next-day).
- **Outputs:** predicted price, probability, calibrated **confidence score**, **trend classification** (Bullish/Bearish/Sideways), **risk score**.
- **Platform:** **MLflow** tracking + **Model Registry** + versioning; **Feature Store** (Redis online + Postgres/parquet offline).
- **Inference:** dedicated FastAPI service loading registered model versions; A/B and shadow support; latency budget.
- **Monitoring:** accuracy/drift (PSI), data-quality checks, scheduled retraining, model lineage.
- **Reproducibility:** pinned deps, seeded runs, dataset versioning, artifact storage in S3.

---

## 9. Tier 3 — Database Layer Plan

### Entities
`Users`, `Stocks`, `Predictions`, `Transactions`, `Portfolios`, `MarketData`, `AuditLogs` (+ supporting: Holdings, Alerts, RefreshTokens, ModelVersions).

### Storage strategy
| Concern | Store | Notes |
|---|---|---|
| Transactional/OLTP | **PostgreSQL** (RDS Multi-AZ) | Users, portfolios, predictions, transactions, audit |
| Cache | **Redis (ElastiCache)** | Quotes, sessions, rate-limit counters, online features |
| Time-series | **TimescaleDB** | MarketData hypertables, continuous aggregates, compression/retention |
| Objects/artifacts | **S3** | Raw data, model artifacts, backups |

### Deliverables
- **ER diagram** (Mermaid + draw.io) with relationships and cardinality.
- **Schema DDL** with constraints, FKs, enums, timestamps, soft-delete, tenancy fields.
- **Indexing strategy**: PK/FK, composite indexes for query patterns, partial indexes, Timescale hypertable indexes; explain-plan validation.
- **Backup strategy**: automated RDS snapshots + PITR, S3 lifecycle, encryption, periodic restore drills, RTO/RPO targets.
- **Migrations**: versioned, reversible, gated in CI/CD.

---

## 10. Cloud Architecture (AWS) Plan

| Capability | Service(s) |
|---|---|
| Frontend hosting | S3 + CloudFront + ACM + WAF |
| Backend compute | ECS Fargate (behind ALB), Auto Scaling |
| Container registry | ECR (immutable tags, scan-on-push) |
| Database | RDS PostgreSQL Multi-AZ (+ Timescale extension) |
| Cache | ElastiCache Redis (Multi-AZ) |
| Object storage | S3 (data + artifacts + backups) |
| ML | SageMaker (training/endpoints optional) + MLflow |
| Monitoring | CloudWatch (+ Prometheus/Grafana) |
| Secrets | Secrets Manager (+ KMS) |
| Networking | VPC, public/private subnets, NAT Gateways, Security Groups, NACLs |
| Load balancing | Application Load Balancer (TLS, health checks) |
| DNS | Route 53 |

### Resiliency & scale
- **Multi-AZ** across stateless compute, DB, cache; **Auto Scaling** on CPU/RPS/latency.
- **High Availability** via multi-AZ + health-checked targets + rolling/blue-green.
- **Disaster Recovery**: cross-region backups, IaC redeploy, documented **RTO/RPO**, DR runbook.
- **Cost controls**: right-sizing, Fargate savings plans, S3 lifecycle, budget alarms.

---

## 11. DevOps Plan

### Source control
GitHub; **branching:** `main`, `develop`, `feature/*`, `release/*`, `hotfix/*`; protected branches + required reviews + status checks.

### CI/CD (GitHub Actions) — stages
1. Code checkout (shallow, cached)
2. Lint (frontend/backend/ml)
3. Unit tests (+ coverage gate ≥85%)
4. Integration tests (ephemeral DB/Redis via services)
5. Security scan (SAST, dependency, secrets, container scan)
6. Docker build (multi-arch, SBOM)
7. Push to ECR (immutable, signed)
8. Deploy to ECS (blue/green or rolling; migration gate)
9. Smoke tests (health + critical paths)
10. Rollback (automatic on smoke/health failure; manual runbook)

### Environments
`dev` → `staging` (prod-like) → `prod`; separate AWS accounts/state; approval gates for prod.

### IaC (Terraform)
Modules: `network`, `ecs`, `rds`, `redis`, `s3`, `cloudfront`, `monitoring` (+ `iam`, `alb`, `waf`, `secrets`). Remote state S3 + DynamoDB lock; `fmt/validate/tflint/plan` in CI; applies gated per env.

---

## 12. Containerization & Local Dev
- **Dockerfiles:** frontend (multi-stage build → nginx), backend (slim Python, non-root, gunicorn/uvicorn), ML service (slim, model baked or side-loaded).
- Hardening: non-root user, read-only FS where possible, pinned digests, healthchecks, `.dockerignore`, image scanning.
- **docker-compose:** app + backend + ML + Postgres/Timescale + Redis + MLflow for one-command local parity.

---

## 13. Kubernetes / EKS Option
- **Manifests:** Deployments, Services, Ingress (ALB/Nginx), **HPA**, ConfigMaps, Secrets (external-secrets), PDB, liveness/readiness/startup probes, resource requests/limits, NetworkPolicies.
- **Packaging:** Helm/Kustomize overlays per env; parity with ECS documented; GitOps-ready.

---

## 14. Observability Plan

| Signal | Tooling | What we track |
|---|---|---|
| Metrics | Prometheus + Grafana; CloudWatch | API latency (p50/p95/p99), request count, error rate, CPU, memory, model accuracy |
| Logs | ELK (Elastic/Logstash/Filebeat/Kibana) | Structured app/audit logs, correlation IDs |
| Traces | OpenTelemetry → backend | Request fan-out across services |
| Alerts | Alertmanager + CloudWatch alarms | SLO burn, error budget, saturation, model drift |
| Dashboards | Grafana (RED/USE + ML) | Service health, prediction quality, capacity |

**SLO targets (initial):** API availability 99.9%, p95 predict latency < 500 ms (excl. upstream), error rate < 1%; documented error budgets.

---

## 15. Security Architecture Plan

- **AuthN/AuthZ:** JWT (short-lived) + refresh rotation, **OAuth2/OIDC**, RBAC least privilege.
- **Transport:** HTTPS/TLS everywhere, HSTS, secure cookies, mTLS between services (optional).
- **Edge:** **AWS WAF** (managed + custom rules), rate limiting, bot/DDoS mitigation (Shield).
- **OWASP Top 10:** input validation, output encoding, parameterized queries, CSRF/XSS/SQLi defenses, security headers, dependency scanning.
- **Secrets:** AWS Secrets Manager + KMS; no secrets in code/images; rotation.
- **Encryption:** at rest (RDS/S3/ElastiCache/KMS) and in transit (TLS).
- **Identity:** least-privilege IAM roles/task roles; IRSA for EKS; audit via CloudTrail.
- **Supply chain:** image signing/SBOM, pinned deps, secret scanning, SAST in CI.
- **Threat model** + security architecture diagram documented.

---

## 16. Testing & Quality Plan

| Type | Tooling | Scope |
|---|---|---|
| Unit | Pytest, Jest/RTL, JUnit (where relevant) | Domain logic, components, utils |
| Integration | Pytest + test DB/Redis | Repos, services, ML pipeline |
| API/Contract | Pytest + OpenAPI schema checks | Endpoints, auth, RBAC, errors |
| E2E | Playwright | Critical user journeys |
| Load/Perf | **Locust** (+ k6 optional) | Throughput, latency, scaling |
| Security | SAST/DAST/dependency/secret/container scans | CI gates |

- **Coverage:** minimum **85%** enforced in CI (fail under threshold).
- **Quality gates:** lint clean, type-check clean, no high/critical vulns, contracts valid, smoke pass.

---

## 17. Documentation Deliverables Plan

1. Complete Project Structure (this doc + repo)
2. Frontend source (to be built post-approval)
3. Backend source
4. ML source
5. Database scripts + ER diagram
6. Terraform code
7. Docker files
8. Kubernetes YAMLs
9. GitHub Actions pipeline
10. Architecture diagrams (C4, deployment, data flow, security)
11. API documentation (OpenAPI + guides)
12. Deployment guide
13. Monitoring guide
14. Security guide
15. Operations runbook (incident, rollback, DR, on-call)

---

## 18. Non-Functional Targets

| Attribute | Target |
|---|---|
| Availability | 99.9% (initial), path to 99.95% |
| API p95 latency | < 500 ms (excl. upstream market API) |
| Predict endpoint | < 1.5 s end-to-end including inference |
| Scalability | Horizontal auto-scaling; stateless services |
| Durability | RDS PITR, S3 versioning, cross-region backups |
| RTO / RPO | RTO ≤ 1 h / RPO ≤ 15 min (proposed; confirm) |
| Security | OWASP Top 10 mitigated, encrypted at rest/in transit |
| Test coverage | ≥ 85% |
| Accessibility | WCAG 2.1 AA target |

---

## 19. Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Third-party market API limits/downtime | Stale quotes | Caching, fallback provider, circuit breaker, degraded mode |
| Prediction accuracy/financial-advice risk | Trust/legal | Confidence + risk scores, disclaimers, backtesting, model monitoring |
| Cost overrun (AWS) | Budget | Budget alarms, right-sizing, savings plans, lifecycle policies |
| Secrets leakage | Critical | Secrets Manager, scanning, rotation, least privilege |
| Model drift | Degraded quality | Drift detection, scheduled retraining, registry rollback |
| Scope size | Delay | Phased gates, MVP-first per tier, incremental delivery |

---

## 20. Decisions Needed From You (Approval Checklist)

Please confirm/adjust before implementation:

1. **Approve this plan** to begin Phase 1 (scaffolding) — yes/no.
2. **Repo strategy:** monorepo (recommended) vs polyrepo.
3. **Market data provider** (e.g., Alpha Vantage / Finnhub / Polygon / yfinance for dev) + free vs paid tier.
4. **Sentiment source** (news API / social) and whether sentiment is MVP or Phase 4+.
5. **Cloud target:** AWS only (ECS primary) with **EKS as option** — confirm both required.
6. **Auth provider:** build in-house JWT vs managed (Cognito/Auth0/Keycloak). Recommend managed or Keycloak-in-container for cost.
7. **Deployment scope:** full AWS provisioning now, or start with local Docker Compose + Terraform plans (no live apply) to control cost.
8. **Region(s)** and **RTO/RPO** targets (proposed: single region Multi-AZ, RTO 1h / RPO 15m).
9. **Timeline/milestones** and whether you want all phases or an MVP cut (I recommend MVP = Phases 1–5 first).
10. **Licensing/ownership** and **compliance** constraints (financial disclaimer, GDPR if EU users).

---

## 21. Definition of Done (per workstream)
- Code reviewed + approved; lint/type/format clean.
- Tests written and passing; coverage ≥ 85%.
- OpenAPI/docs updated; ADR recorded for significant decisions.
- Security scans clean (no high/critical); secrets externalized.
- IaC updated and `plan` reviewed; observability wired.
- Deployable to staging via pipeline; smoke tests pass; runbook updated.

---

## 22. Proposed Initial Milestones (indicative)
| Milestone | Scope |
|---|---|
| M1 | Plan approved + skeleton + contracts + CI baseline |
| M2 | Data tier + business tier APIs working against dev data |
| M3 | ML models + inference + prediction outputs |
| M4 | Frontend end-to-end + containerized local stack |
| M5 | Terraform + CI/CD + staging deploy |
| M6 | EKS option + observability + security hardening + quality proof + docs/runbook |

---

> ### ⛔ No development will occur until you confirm.
> Reply with answers to Section 20 (or simply "Approved — proceed with recommended defaults") and I will begin **Phase 1 scaffolding only**, continuing gate-by-gate.
