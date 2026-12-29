# Agent Instructions

This file is host-preloaded.

## Bootstrap

Load `.ai/assistant/bootstrap-index.json`. Code: source; intent/impact:
owners. Minimal routes/gates. Failure: canonical owner. Repair/audit/conflict
only: `.ai/assistant/entry-packet.json`. Match indexes only.
Recovery: `.ai/README.md`. Enabled `session_presence`: at entry, before
overlap, at scope change/completion.

## Authority

Project facts: `.ai/project` (target-only names); rules: `.ai/framework`;
routes: `.ai/assistant`. Aids never govern.

Source-linked brief/request; small: inline.
Before continuing/reply: `ALATYR-AUTHORIZATION-001` via
`.ai/assistant/policies/action-authorization.json`.
Phases: `inspect`, `modify`, `commit`, `publish`, `live-external`.
Discussion/plan/issue return/ambiguity: inspect-only.
Implementation does not imply commit; commit does not imply push.
Briefs grant no authority; newest request wins.

Request/phase/pre-mutation: `session-context` (coalesce).
Drift/loss: `session-continuity` (`ALATYR-CONTINUITY-001`).
Changed/unverified client: `lifecycle-checkpoints` prewrite.
Recheck scope; summaries/packets never authorize.

Protected architecture, behavior, security, permissions, dependencies,
destructive/live/production actions, spend, imports, or weaker gates need
plan-and-diff-bound approval.

## Work

Delay/failure/waste: diagnose before retry. Fix, measure, log. Keep gates.

Semantic change: name facts; re-derive invariants; read owners/dependents.
Sync code/tests/contracts/docs/diagrams/gates/risk; trace gaps.
Never infer acceptance.

For every code or test change: Project Contour Sync Decision:
`updated`, `not-required`, `blocked`, or `unverified`. Give fact IDs, checked
owners/surfaces, proof and per-fact `not-required` reasons.
`.ai/project/contour.md`: orientation/routing only.
`blocked`/`unverified` blocks completion.

Nontrivial: `.ai/assistant/task-decomposition.json`; one strategy, bounded
model/projection/obligations. History if needed; small: `direct-local`.
Prove worker capability. Primary owns decisions, authority, integration,
acceptance and validation.

## Evidence

Report routing/owners/facts, support impact/integrity/validation,
project-contour sync, authorization/approval, expansion, workers, residual
risk, and `durable_engineering_evidence` as `captured/skipped/blocked`.
