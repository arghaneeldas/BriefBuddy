# BriefBuddy engineering report

## Delivery assessment

The development build exercises a complete rule-based path from synthetic notes to a signed specification. Its strongest verified evidence is a set of FastAPI requests executed in process, with test-only storage. No hosted application, live model result, live database result or browser screenshot is claimed.

## Product and boundaries

Freelancers, analysts and small agencies often have to reconcile conflicting statements, vague quality targets and late changes. The objective is to identify decisions before implementation and preserve their source. A client or owner decides what enters scope. A viewer can inspect evidence. Agents only advise. The owner can ingest, edit, invite, generate and run reviews.

The application addresses discovery, validation, stakeholder review, change analysis, quality and accountability. It caps requests at 64 KiB, individual text at 10,000 characters, projects at 200 requirements and synchronous project saves at 12 MB of serialized JSON. It needs live load, accessibility and recovery testing before selecting service-level targets.

## Architecture decisions

- ADR 001. Keep the modular monolith. FastAPI serves a Vite build and a same-origin API. React, TypeScript, Tailwind and Lucide implement twelve workspace areas. The current controls use native elements with local styling. The planned shadcn/ui component migration remains open.
- ADR 002. MongoDB holds production data. The in-memory implementation is confined to tests. A project aggregate makes a version-checked replacement atomic across requirements, approvals and ledger events. Large version histories grow the document. Split history into a transactionally linked collection before increasing the cap.
- ADR 003. A deterministic path is available without provider credentials. Gemini extraction is optional and disabled by default. The seven stakeholder checks are independent rule evaluations with bounded discussion. They do not claim to be seven live model calls. Keep external AI disabled until DEC-OPEN-03 is resolved.
- ADR 004. The Compose deployment serves UI and backend together for origin-bound sessions. No cloud account, service tier, pricing or region was selected. No public data transfer was authorised for real clients.

## Data and API contract

The users collection uses an email key and a random reviewer ID. Sessions contain a cookie digest, reviewer ID and expiry. Projects use a random ID, membership map, indexed access list, sources, answers, requirement histories, section edits, archived versions, board sessions, changes and ledger. Jobs contain the requesting actor, expected version, validated action, checkpoint events and TTL. Redis transports only job IDs. Index creation runs at startup.

|Method and path|Contract|
|---|---|
|POST /api/auth/register or /api/auth/login|Email and password establish an eight-hour session|
|POST /api/logout|Remove session and cookie|
|GET or POST /api/projects|List accessible summaries or create with name, domain and level|
|GET /api/projects/{id}|Return snapshot, caller role, questions, quality and integrity result|
|POST /api/projects/{id}|Action, version and unique key plus action-specific text, target, status, filename or depends|
|POST /api/join|Project ID and single-use token|
|POST /api/projects/{id}/jobs|Owner queues board or synthetic analysis|
|GET /api/projects/{id}/jobs/{job}|Requesting owner reads progress|
|WS /api/projects/{id}/events|Authenticated version notifications and running queue counts|
|GET /api/projects/{id}/pdf|Specification download, or board=true for board history|

A missing session yields 401, a forbidden role 403 and a foreign project 404. Stale writes and key conflicts yield 409. Invalid data yields 422. Provider and queue failures may yield 503. See server/actions.py for exact action names and validation. Submitting the identical key and body returns current state without applying another mutation. A preview is read-only.

## Processing and provenance

1. Capture text or UTF-8 TXT/Markdown notes. The browser reads text and submits the filename and body. The application stores no original binary. A sentence splitter normalises duplicate candidates, checks a short ambiguity vocabulary and detects a limited class of negated statements. It cannot interpret every paraphrase. Keep the original source visible for manual review.
2. The optional LangGraph path passes source IDs and content to the central Gemini gateway. Pydantic rejects unknown fields. The auditor requires each quote to occur in its claimed source. This proves the excerpt exists, not that the interpretation follows. The feature requires both a deployment setting and explicit confirmation of synthetic input. No real client data is permitted. Provider cost accounting, a circuit breaker, injection evaluation and durable graph checkpoints remain incomplete.
3. Discovery prioritises unclear or contradictory candidates and then domain questions. Seven templates cover commerce, booking, SaaS, mobile, portfolio, enterprise and other. Payment, slot holds, offline edits and SSO can trigger follow-ups. Existing answers suppress repeat prompts. The system can still ask about a fact present only in unstructured text. Each answer links to the original question, actor and timestamp.
4. Proposal generation computes 24 sections. Scope is based on confirmed requirements. Delivery assumptions come from explicit answers. Editing archives the previous draft and clears sign-off. Objectives, overview, architecture, technical recommendations, client responsibilities and definition of done carry forward. Other sections regenerate from data, with old edits retained in archived snapshots.
5. The Boardroom accepts a detached Pydantic snapshot. Project management examines schedule and success. Architecture examines integrations and domain constraints. Finance examines budget and value. Privacy checks the data answer. QA checks criteria. UX checks user roles. The client check covers undecided work. Seven independent reviews precede one challenge, response and re-evaluation per reviewer. A supervisor consolidates the verdict. The session has 29 events and a proposal digest. With a configured queue and explicit synthetic confirmation, server/assisted.py adds seven independent Gemini calls and seven peer responses through a two-node LangGraph graph. The gateway retries a transient failure once. The worker saves evidence-checked checkpoints, counts reported tokens and can only downgrade a rule verdict. This provider path has not run live. The citation validator is unit tested. A queued job can reuse saved independent findings on re-entry. Some checks only assess evidence presence. A human must examine meaning and can override advisory concerns after resolving hard gates.
6. Dependency edges point to prerequisites. Reverse traversal identifies all affected dependants and rejects cycles. Simulation reports changed links and review scope without inventing cost or dates. Applied changes return dependants to review. The interactive map shows prerequisites, direct dependants and indirect scope impact. Estimates and rich graph interaction remain open.
7. Each active requirement receives an editable criterion and linked positive and access-control checks. These templates need domain-specific review. The counter measures reviewed criteria. It does not measure executed coverage.
8. Approval requires a reviewed current draft, no open questions, a confirmed item, disposition of pending items and reviewed criteria. An action history records prior hashes and snapshot digests. A malicious database administrator could rewrite the entire chain. External anchoring and durable retention are open. ReportLab emits a draft or approved specification and a separate Boardroom PDF. The installed font determines Unicode coverage.

## Security and operational limits

Passwords use salted scrypt. Session cookies are HttpOnly and SameSite Strict, with Secure under an HTTPS origin. Origin and JSON checks guard writes. Membership is checked server-side and version matching rejects competing updates. The login limiter is process-local. New bearer invitation codes expire after 24 hours. Owners may revoke pending codes, including legacy codes that lack expiry. Use synthetic addresses only. Explicitly review account recovery, email verification, member removal, encryption, logging, retention, secret rotation, proxy trust and distributed rate limiting before public exposure.

Use disposable private services for the first live run. Set APP_ORIGIN to the exact public HTTPS origin behind a trusted TLS proxy, use authenticated managed MongoDB and Redis with network restrictions, and run the API and worker from the same image. Require backups, restore testing, monitoring, worker retries, restart tests and a rollback exercise. Retain the previous image and a verified data snapshot. Revert the image on a failed smoke check without overwriting production data. Reassess current pricing, contractual terms and processing region before choosing a vendor. No deployment or billing change was made.

## Verification evidence and gaps

The thirteen test methods in tests/test_flow.py cover synthetic registration, login, logout, external-origin rejection, role enforcement, project isolation, evidence rejection, conflicts, replay, content and ledger tampering, input limits, offline dependencies, dependency traversal, booking and commerce. Both scenarios reach sign-off through HTTP-shaped ASGI requests. In the commerce run, 11 confirmed items reached version 43. The first review requested revision and the next was ready for human review. The test actor recorded approval. The reports in examples are generated outputs.

The TypeScript build passed from a clean installation using cached packages. The local runtime blocked network sockets. MongoDB, Redis, ARQ, LangGraph, Gemini, WebSocket reconnection, the Docker images, CI and the hosted workflow remain unverified. Chromium failed to start in this runtime, so there are no visual QA screenshots. The Playwright test is supplied for a browser-capable environment. Test cold starts, mobile navigation, keyboard focus, contrast and screen reader behaviour there. Do not infer production readiness from the isolated tests.

## References

The supplied BriefBuddy master execution prompt and the 15-page BriefBuddy Hackathon Proposal informed the scope. The implementation contract lives in server/actions.py, server/main.py and server/boardroom.py. The executable demonstrations are in tests/test_flow.py and tests/live.py. The remaining validation plan is in STATUS.md.
