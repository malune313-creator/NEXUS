# WHALE FLIGHT ENGINE (WFE)

**Status:** Independent implementation — foundation phase  
**Compatibility target:** NEXUS v4.6.0-candidate  
**Normative protocol:** WF-1 to WF-6 in docs/PROTOCOL.md

WHALE FLIGHT is an independent, bounded constraint-adaptation and route-discovery engine. It supports diagnosis, evidence gathering, route exploration, experiment design, and learning. It is not a lifecycle, orchestrator, policy authority, risk engine, or execution controller.

## Core sequence
1. WF-1 — Map the Ocean → Ocean Map
2. WF-2 — Identify and Test the Boundary → Constraint Register
3. WF-3 — Preserve the Destination → Goal and Invariant Contract
4. WF-4 — Select a Constraint Relationship → Constraint Strategy Portfolio
5. WF-5 — Choose and Prepare the Leap → Selected Route / Ascent Experiment Contract
6. WF-6 — Execute, Return and Learn → Ascent Review and Recovery Record

The six-stage protocol and C1–C7 taxonomy are preserved from the prior WFE specification. The original source protocol is retained in this repository as a versioned project document.

## Implementation boundary
The first software increment provides deterministic record validation and hard-boundary checks. It does not autonomously invent or approve routes, execute experiments, access external systems, or claim that a candidate route is safe merely because its record passes validation.

## Current implementation
- src/whale_flight/: deterministic validation primitives
- tests/: offline unit tests
- docs/: protocol, architecture, delivery plan, validation strategy, state model, research, benchmark

## Install and run tests
From the repository root:

    python -m pip install -e ./whale-flight
    python -m unittest discover -s whale-flight/tests -v

## Readiness
Foundation only. Passing local record-validation tests does not establish reasoning quality, real-world effectiveness, integration, security assurance, or production readiness.

## Creative reasoning boundary

WFE uses a pluggable `ReasoningProvider` interface. The provider can be an LLM, a deterministic solver, or a human-assisted process, but no concrete provider is bundled or configured. A caller-supplied provider can be invoked through `explore_with_provider`, with proposal-only validation. The core constructs strategy-family exploration prompts, validates provider proposals, and retains hard-boundary enforcement. See `src/whale_flight/exploration.py` and `src/whale_flight/reasoning.py`.

## Research and evaluation

See `docs/WFE_DISTINCTIVENESS_BENCHMARK.md` for the proposed comparison against structured baseline problem-solving and TRIZ-informed methods. The benchmark has not been executed; WFE makes no superiority or uniqueness claim.


## Current engineering status

Package version: 0.3.0. The current CI baseline passes 72/72 tests, including
Draft 2020-12 schema conformance, provider-boundary adversarial tests, benchmark
corpus integrity, and SQLite persistence tests. The workflow has a monotonic
revision counter and expected-revision guard. Local SQLite persistence includes
transactional writes, an append-only event hash chain, concurrent-writer checks,
and verified local backups. Distributed storage, production adapters, live
reasoning providers, comparative benchmarking, and NEXUS runtime integration
remain out of scope for this prototype increment.


## Optional local persistence

The SQLiteRunStore adapter provides file-backed run persistence, transactional
expected-revision checks, and an append-only event hash chain. It does not provide
distributed storage, identity verification, authorization, encryption, or backups.
See [PERSISTENCE.md](docs/PERSISTENCE.md) before using it beyond local development.
