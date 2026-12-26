# Aangan Documentation Archive

This directory preserves historical audits, sprint reports, strategy drafts, and superseded checklists created during Aangan's development. None of these documents were deleted—tracked files were moved with `git mv` to preserve full Git history.

> **Source of truth:** For current, verified behavior, start with the canonical docs in [`docs/`](../) and the root [`README.md`](../../README.md). Archived documents reflect earlier commits and may contain outdated URLs, counts, or model/test statuses.

## Canonical Current Documentation

- [README.md](../../README.md) — Product landing page & quickstart
- [docs/PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) — Problem, core loop, scope & non-goals
- [docs/ARCHITECTURE.md](../ARCHITECTURE.md) — Architecture & Mermaid diagrams
- [docs/LOCAL_DEVELOPMENT.md](../LOCAL_DEVELOPMENT.md) — Local dev, env vars & tests
- [docs/SECURITY_AND_PRIVACY.md](../SECURITY_AND_PRIVACY.md) — Security controls, RLS & known risks
- [docs/AI_AND_SARVAM.md](../AI_AND_SARVAM.md) — Sarvam models, language status & safety gates
- [docs/DEMO_AND_JUDGING.md](../DEMO_AND_JUDGING.md) — Evaluation flow & demo status
- [docs/DEMO_VIDEO_SCRIPT.md](../DEMO_VIDEO_SCRIPT.md) — 2-minute demo video script
- [docs/ROADMAP.md](../ROADMAP.md) — Launch gates (Pilot, Beta, GA)
- [docs/RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md) — CI, Vercel, Supabase & rollback
- [docs/CONTRIBUTING.md](../CONTRIBUTING.md) — Engineering invariants & PR workflow

## Archived Documents (60 Files)

| File | Category | Superseded By | Rationale |
| :--- | :--- | :--- | :--- |
| [AANGAN_ACCESSIBILITY_REPORT.md](AANGAN_ACCESSIBILITY_REPORT.md) | QA & UX | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Point-in-time accessibility QA snapshot |
| [AANGAN_ANIMATION_GUIDELINES.md](AANGAN_ANIMATION_GUIDELINES.md) | Design | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | UI motion spec; keep for reference |
| [AANGAN_DEPLOYMENT_RUNBOOK.md](AANGAN_DEPLOYMENT_RUNBOOK.md) | Ops & Deploy | [RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md) | Superseded by concise canonical ops doc |
| [AANGAN_DESIGN_SYSTEM.md](AANGAN_DESIGN_SYSTEM.md) | Design | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Color/type design tokens reference |
| [AANGAN_FINAL_BLOCKERS.md](AANGAN_FINAL_BLOCKERS.md) | Release Status | [ROADMAP.md](../ROADMAP.md) | Historical pre-3e4ee93 blocker list |
| [AANGAN_FINAL_COMPLETION_REPORT.md](AANGAN_FINAL_COMPLETION_REPORT.md) | Release Status | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Pre-3e4ee93 completion snapshot |
| [AANGAN_FINAL_QA_REPORT.md](AANGAN_FINAL_QA_REPORT.md) | QA & UX | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Historical QA pass snapshot |
| [AANGAN_FRONTEND_UX_AUDIT.md](AANGAN_FRONTEND_UX_AUDIT.md) | QA & UX | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Historical UX audit snapshot |
| [AANGAN_INDEPENDENT_REVIEW.md](AANGAN_INDEPENDENT_REVIEW.md) | Audit | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Independent review of e7f0a6f (pre-3e4ee93) *(previously untracked)* |
| [AANGAN_ITERATIVE_IMPROVEMENT_REPORT.md](AANGAN_ITERATIVE_IMPROVEMENT_REPORT.md) | Release Status | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Historical improvement sprint log |
| [AANGAN_PERFORMANCE_REPORT.md](AANGAN_PERFORMANCE_REPORT.md) | Performance | [RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md) | Historical performance snapshot |
| [AANGAN_PHYSICAL_DEVICE_QA.md](AANGAN_PHYSICAL_DEVICE_QA.md) | QA & UX | [ROADMAP.md](../ROADMAP.md) | Pending physical Android test protocol |
| [AANGAN_PILOT_OPERATIONS_PLAYBOOK.md](AANGAN_PILOT_OPERATIONS_PLAYBOOK.md) | Pilot & Strategy | [ROADMAP.md](../ROADMAP.md) | Future pilot operations playbook |
| [AANGAN_PILOT_READINESS.md](AANGAN_PILOT_READINESS.md) | Pilot & Strategy | [ROADMAP.md](../ROADMAP.md) | Historical pilot readiness snapshot |
| [AANGAN_RELEASE_READINESS.md](AANGAN_RELEASE_READINESS.md) | Release Status | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Superseded readiness matrix |
| [AANGAN_VOICE_QUALITY_REPORT.md](AANGAN_VOICE_QUALITY_REPORT.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Voice evaluation protocol (not executed) |
| [ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md) | QA & UX | [ROADMAP.md](../ROADMAP.md) | Manual Android QA checklist (pending) |
| [AUDIT_REPORT.md](AUDIT_REPORT.md) | Audit | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Post-MVP engineering audit |
| [AUTH_RECOVERY_IMPLEMENTATION.md](AUTH_RECOVERY_IMPLEMENTATION.md) | Security & Auth | [SECURITY_AND_PRIVACY.md](../SECURITY_AND_PRIVACY.md) | Historical password recovery build note |
| [COMPETITOR_ANALYSIS.md](COMPETITOR_ANALYSIS.md) | Pilot & Strategy | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Internal market research |
| [CUSTOMER_RESEARCH.md](CUSTOMER_RESEARCH.md) | Pilot & Strategy | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Problem validation research notes |
| [DEMO_GUIDE.md](DEMO_GUIDE.md) | Demo | [DEMO_AND_JUDGING.md](../DEMO_AND_JUDGING.md) | Superseded by DEMO_AND_JUDGING.md & DEMO_VIDEO_SCRIPT.md |
| [EXECUTIVE_VERDICT.md](EXECUTIVE_VERDICT.md) | Pilot & Strategy | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Early founder/investor verdict snapshot |
| [FAMILY_PILOT_PROTOCOL.md](FAMILY_PILOT_PROTOCOL.md) | Pilot & Strategy | [ROADMAP.md](../ROADMAP.md) | 2–4 week family pilot protocol |
| [FINAL_DIFF_REVIEW.md](FINAL_DIFF_REVIEW.md) | Audit | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Historical diff review |
| [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md) | Release Status | [PUBLIC_RELEASE_CHECKLIST.md](../../PUBLIC_RELEASE_CHECKLIST.md) | Superseded pre-public checklist |
| [FINAL_RELEASE_REVIEW.md](FINAL_RELEASE_REVIEW.md) | Audit | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Review of commit 219e18a (pre-3e4ee93) |
| [GO_TO_MARKET_STRATEGY.md](GO_TO_MARKET_STRATEGY.md) | Pilot & Strategy | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Internal GTM strategy notes |
| [KINSHIP_ENGINE_AUDIT.md](KINSHIP_ENGINE_AUDIT.md) | Audit | [ARCHITECTURE.md](../ARCHITECTURE.md) | Kinship engine verification snapshot |
| [LIVE_INTEGRATION_REPORT.md](LIVE_INTEGRATION_REPORT.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Earlier live integration check |
| [LOCAL_SUPABASE_DEV.md](LOCAL_SUPABASE_DEV.md) | Ops & Deploy | [LOCAL_DEVELOPMENT.md](../LOCAL_DEVELOPMENT.md) | Superseded by consolidated LOCAL_DEVELOPMENT.md |
| [MARKETING_ASSETS.md](MARKETING_ASSETS.md) | Pilot & Strategy | [README.md](../../README.md) | Internal copy drafts |
| [MOBILE_USABILITY_AUDIT.md](MOBILE_USABILITY_AUDIT.md) | QA & UX | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Historical mobile UX audit |
| [P0_P1_REMEDIATION_PLAN.md](P0_P1_REMEDIATION_PLAN.md) | Audit | [ROADMAP.md](../ROADMAP.md) | Historical remediation tracker |
| [PERFORMANCE_BENCHMARK.md](PERFORMANCE_BENCHMARK.md) | Performance | [RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md) | Historical region/latency analysis |
| [PERSONA_SCENARIOS.md](PERSONA_SCENARIOS.md) | QA & UX | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Synthetic persona scenario notes |
| [PRICING_AND_BUSINESS_MODEL.md](PRICING_AND_BUSINESS_MODEL.md) | Pilot & Strategy | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Internal pricing hypotheses |
| [PRODUCT_ROADMAP.md](PRODUCT_ROADMAP.md) | Pilot & Strategy | [ROADMAP.md](../ROADMAP.md) | Superseded 30/60/90-day roadmap |
| [PRODUCT_STRATEGY.md](PRODUCT_STRATEGY.md) | Pilot & Strategy | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Internal strategy notes |
| [PRODUCT_UX_AUDIT.md](PRODUCT_UX_AUDIT.md) | QA & UX | [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md) | Earlier P0–P3 UX audit |
| [PROJECT_STATUS.md](PROJECT_STATUS.md) | Release Status | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Superseded status snapshot |
| [REGRESSION_TEST_REPORT.md](REGRESSION_TEST_REPORT.md) | QA & UX | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Historical regression run |
| [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) | Release Status | [PUBLIC_RELEASE_CHECKLIST.md](../../PUBLIC_RELEASE_CHECKLIST.md) | Early hackathon release checklist |
| [RELEASE_READINESS.md](RELEASE_READINESS.md) | Release Status | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Superseded readiness note |
| [RUST_MIGRATION_PLAN.md](RUST_MIGRATION_PLAN.md) | Architecture | [ARCHITECTURE.md](../ARCHITECTURE.md) | Deferred plan (FastAPI is sole backend) |
| [SARVAM_ADVERSARIAL_TEST_RESULTS.md](SARVAM_ADVERSARIAL_TEST_RESULTS.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Historical adversarial test log |
| [SARVAM_COST_AND_PERFORMANCE.md](SARVAM_COST_AND_PERFORMANCE.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Estimated cost notes (confirm in console) |
| [SARVAM_INTEGRATION_AUDIT.md](SARVAM_INTEGRATION_AUDIT.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Historical Sarvam audit *(previously untracked)* |
| [SARVAM_OPTIMISATION_RESULTS.md](SARVAM_OPTIMISATION_RESULTS.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Historical Sarvam benchmark *(previously untracked)* |
| [SARVAM_PRODUCT_OPPORTUNITIES.md](SARVAM_PRODUCT_OPPORTUNITIES.md) | AI & Voice | [ROADMAP.md](../ROADMAP.md) | Future Sarvam feature ideas |
| [SARVAM_RELEASE_READINESS.md](SARVAM_RELEASE_READINESS.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Historical Sarvam readiness note *(previously untracked)* |
| [SARVAM_RELIABILITY_IMPLEMENTATION.md](SARVAM_RELIABILITY_IMPLEMENTATION.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Historical Sarvam reliability note *(previously untracked)* |
| [SARVAM_REMEDIATION_REPORT.md](SARVAM_REMEDIATION_REPORT.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | SR-01–SR-10 remediation log |
| [SARVAM_SECURITY_AND_CONCURRENCY_REVIEW.md](SARVAM_SECURITY_AND_CONCURRENCY_REVIEW.md) | AI & Voice | [SECURITY_AND_PRIVACY.md](../SECURITY_AND_PRIVACY.md) | Independent Sarvam concurrency review *(previously untracked)* |
| [SARVAM_UPDATED_RELEASE_READINESS.md](SARVAM_UPDATED_RELEASE_READINESS.md) | AI & Voice | [AI_AND_SARVAM.md](../AI_AND_SARVAM.md) | Superseded Sarvam readiness update |
| [SECURITY_AUDIT.md](SECURITY_AUDIT.md) | Security & Auth | [SECURITY_AND_PRIVACY.md](../SECURITY_AND_PRIVACY.md) | Historical security audit snapshot |
| [SECURITY_REVIEW.md](SECURITY_REVIEW.md) | Security & Auth | [SECURITY_AND_PRIVACY.md](../SECURITY_AND_PRIVACY.md) | Point-in-time working-tree security review |
| [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md) | Ops & Deploy | [RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md) | Historical staging deploy summary |
| [UPDATED_PRODUCT_BACKLOG.md](UPDATED_PRODUCT_BACKLOG.md) | Pilot & Strategy | [ROADMAP.md](../ROADMAP.md) | Historical backlog snapshot |
| [VERIFIED_RELEASE_REPORT.md](VERIFIED_RELEASE_REPORT.md) | Release Status | [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md) | Verified report for earlier commit a3234cb |
