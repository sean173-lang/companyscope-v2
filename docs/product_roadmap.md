# CompanyScope 2.0 product roadmap

This roadmap describes intended product sequencing. It is not a claim that later capabilities are already implemented.

## Phase 1 — Project foundation

- Establish repository rules, application boundaries, secure configuration patterns, and local developer commands.
- Provide a FastAPI health endpoint with structured operational logs and safe error responses.
- Provide an accessible, responsive Obsidian frontend with real backend connectivity status and truthful empty states.
- Add automated health endpoint coverage and frontend type/build checks.

## Phase 2A — Database foundation

- Define SQLAlchemy models, versioned Alembic migration, workspace-scoped relational constraints, and optional PostgreSQL connectivity.
- Prepare Supabase-oriented RLS policies, separate migration/application roles, sanitized database health, and persistence repositories/services.
- Implement deterministic snapshot comparison and unit coverage.
- Hosted Supabase is running PostgreSQL 17 with revision `20261127_01` applied. The Secure Integration Center adds verified JWT workspace access and a new usage-accounting revision; its live PostgreSQL authorization checks still require isolated integration-test verification.

## Phase 2B — Identity, workspace, and operational persistence

- Define Supabase Auth session handling, workspace membership, and role-based access.
- Design PostgreSQL schema and migrations for organizations, companies, snapshots, research jobs, sources, claims, and usage records.
- Enforce tenant isolation in backend operations and database policy boundaries.
- Add audit events and retention/deletion behavior appropriate for confidential legal research.

## Phase 2C — Secure Integration Center

- Configure provider keys only in backend server environments and expose sanitized, workspace-scoped status and usage.
- Verify Supabase JWT signatures before setting transaction-local user context.
- Add explicit confirmation for provider connection checks and avoid retries for quota-consuming calls.
- Keep company-data endpoints disabled until tenant isolation tests pass against PostgreSQL.

## Phase 3 — Research and evidence

- Implement German and UK company research through isolated OpenRegister and Companies House adapters.
- Add source normalization, provenance, timestamps, freshness, and immutable research snapshots.
- Generate evidence-backed reports with OpenAI and claim-level semantic evidence verification.
- Instrument traces and evaluation datasets with LangSmith; track latency, failures, and spend.

## Phase 4 — Monitoring and platform operations

- Add scheduled change detection, intelligent caching, configurable freshness policies, and n8n integration.
- Stream actual backend job events to the frontend with clear progress, retry, and failure states.
- Add secure API credential management and workspace usage, expenditure, and performance analytics.

## Phase 5 — Relationship intelligence and product polish

- Add interactive corporate relationship graphs and report navigation.
- Refine responsive behavior, keyboard workflows, accessibility, reduced motion, and premium animation.
- Evaluate the optional waiting-room game SNAKE, ESQ. — The Billable Hour as a separate, nonessential experience.

## Phase gates

Before using real client research, complete authentication and workspace isolation, review database access policies, define privacy/retention controls, and verify that logs and observability do not capture secrets or unnecessary sensitive content. Integrations should remain disabled until their credentials and data handling have been reviewed.
