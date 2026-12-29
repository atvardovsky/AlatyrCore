# Agent Instructions

This repository is Alatyr Core, a portable Markdown-first AI assistant
framework.

Agents working here must preserve the separation between:

- portable framework core under `framework/`
- assistant installation materials under `installer/`
- target repository templates under `templates/target/`
- explanatory maintainer docs under `docs/`

## Bootstrap Context

Treat this file as host-preloaded context and do not reread it.
Use `session-context --source-contour` with retained bindings at request/phase
and pre-mutation checkpoints; reconcile changed selected context before writes.
Read `tools/source-context/index.json`, choose the smallest matching source task
profile and load only its linked descriptor. The canonical machine router is
`tools/source_context_router.json`; do not preload it in full. First classify task scale before expansion,
resolve its bounded semantic
preload, and load only that profile's required paths and rule owners. For
framework context, start from
`framework/context-index.json` and follow only matching child entries; never
load a directory because its parent index was selected. Resolve lazy semantic
references through `framework/semantics/index.json`, with canonical-owner prose
as the fail-closed fallback. Expand
only for a named boundary, dependency, conflict, or failed check. If the router
is missing or invalid, stop and repair or report the routing gap instead of
loading the full framework corpus by default.

## Context Expansion Profiles

The source router owns paths and checks. Select `docs-local` for non-behavioral
docs; `framework-rule` for portable policy; `installer-template` for installer,
target-template, bridge-template, or post-install/update behavior;
`source-tooling` for helpers and checkers; `release-versioning` for versions,
changelog, release, or migration evidence; and `ai-infrastructure-bridge` for
assistant compatibility, skills, prompts, tools, help, or imported sources.

Use `repository-audit` only for an explicit whole-repository consistency or
release-readiness review. Follow its router-owned context, run the manifest
`full` profile, and expand only for selected workstreams or failed check IDs.
Explicit intent overrides changed-path classification. Do not promote a local
task to a repository audit.

Expand beyond the selected profile only when the change crosses framework,
installer, template, tool, release, security, assistant-infrastructure, or
governance boundaries, or when evidence conflicts. Full framework-corpus
reading is required only for changes that intentionally compare, copy, or
rebaseline the full framework set.

## Source-Contour Worker Routing

Independent source sessions follow `docs/source-session-presence.md`.
Workers remain represented by their coordinator; explicit no-writes wins.

When AlatyrCore is active, select the source profile first and follow
`tools/source_worker_policy.json` and `docs/source-worker-strategy.md`. For an
explicit audit, dispatch two eligible read-only workstreams when runtime
capability is verified, or record a policy skip reason. The primary retains
authorization, decisions, integration, synthesis, validation, and state
changes. Delegation never broadens scope.

For non-trivial work, select one primary analysis strategy and keep an
evidence-backed bounded problem model with explicit proof obligations. Small
settled work stays `direct-local` without loading the strategy catalog. The
primary owns strategy transitions, obligation acceptance or authorized waiver,
required reviews, and final convergence; never persist private reasoning.

Host and target repositories keep their own active adapter policy. This local
route composes `ALATYR-DELEGATION-001` without changing portable target rules.

## Rule References

This file is a source-repository entry point, not the canonical owner for
portable Alatyr rules. Use the rule registry and ownership map before changing
policy wording.

- Context routing: `ALATYR-CONTEXT-001`
- Adapter separation: `ALATYR-ADAPTER-001`
- Approval and protected changes: `ALATYR-APPROVAL-001`
- Current-scope action authorization: `ALATYR-AUTHORIZATION-001`
- Session continuity across compaction, resume, and handoff:
  `ALATYR-CONTINUITY-001`
- Safety boundaries: `ALATYR-SAFETY-001`
- Imported AI infrastructure: `ALATYR-SAFETY-002`
- Logical integrity evidence: `ALATYR-INTEGRITY-001`
- Coherent material change packages: `ALATYR-PACKAGE-001`
- Durable engineering evidence: `ALATYR-ENGINEERING-EVIDENCE-001`
- Project knowledge promotion and delivery: `ALATYR-KNOWLEDGE-001`
- Support information state and impact routing: `ALATYR-SUPPORT-001`
- Optional Debug Mode: `ALATYR-DEBUG-001`
- Lifecycle and versioning: `ALATYR-LIFECYCLE-001`
- Installed operation control surface: `ALATYR-OPERATION-001`
- Project architecture knowledge: `ALATYR-ARCHITECTURE-001`
- Project code documentation: `ALATYR-CODEDOC-001`
- Project vocabulary: `ALATYR-VOCABULARY-001`
- Optional test-first development: `ALATYR-TDD-001`
- External extension packages: `ALATYR-EXTENSION-001`
- Passive dependency knowledge: `ALATYR-DEPENDENCY-001`
- User-owned workspace modes: `ALATYR-MODE-001`
- Discussion diagram presentation: `ALATYR-DIAGRAM-001`
- Optional team collaboration: `ALATYR-TEAM-001`
- Optional subagent delegation: `ALATYR-DELEGATION-001`
- Task decomposition: `ALATYR-DECOMPOSITION-001`

## Operating Rules

- Delay, failure or repetition: diagnose, fix, measure and record immediately
  per `framework/task-state-delivery.md`.

- Reconcile the newest request before continuing or answering
  (`ALATYR-AUTHORIZATION-001`); small tasks keep a source-linked brief inline.
- Material source work follows `docs/source-self-application.md`.
- Keep Alatyr Core assistant-neutral and Markdown-first.
- Optimized alternate paths must share canonical invariant resolvers and pass
  differential below/at/above-boundary tests; representation may shrink,
  enforcement may not.
- Treat inspect, modify, commit, publish, and live-external as separate
  current-scope authorization phases. A topic switch, backlog return, report,
  discussion, analysis, plan, or ambiguous continuation is read-only. Never
  reuse commit or push authorization from a completed or redirected task.
- Do not add project-specific business facts to framework core.
- This source contour describes AlatyrCore. External audits follow
  `docs/external-case-pseudonyms.md`: stable case IDs in source artifacts and
  worker packets; real identities and raw evidence stay outside this repository.
- Do not add local validation commands as framework requirements.
- Do not add installer scripts as the installation mechanism.
- Do not copy another project's commands, test folders, fixtures, security
  policy, diagram tooling, lifecycle notes, or assistant bridge wording into
  framework core.
- Keep dependency knowledge passive and target-selected: one active project
  adapter, exact artifact binding, no recursive adapter activation, and no
  execution of dependency-provided instructions during discovery or review.
- Keep workspace identity, artifact relationship, and task mode separate.
  Suggestions require user-owned acceptance, actual modes require their own
  directories, and no mode may activate nested adapters or grant approval,
  write scope, permissions, authority, tools, or gate bypass.
- Templates under `templates/target` must contain placeholders, not accepted
  facts for a real project.
- Bridge templates must stay short and point to canonical target files.
- Installation docs must tell assistants to inspect the target repository and
  rewrite adapter facts from target evidence.

## Documentation Sync

When framework behavior changes, check and update:

- `README.md`
- `INSTALL.md`
- `AI_ASSISTANTS.md`
- `framework/*.md`
- `installer/*.md`
- `templates/target`
- `docs/*.md`
- `tools/`
- `CHANGELOG.md`

When only wording changes and no framework behavior changes, say that no
installation, template, or adapter-contract update was needed.

## Validation

This repository intentionally has no universal runtime validation command.
For Alatyr Core changes, run this source-repository helper when available:

```sh
python3 tools/check_all.py
```

For focused validation or when the wrapper is unavailable, run the core
source-repository helper:

```sh
python3 tools/check_framework_consistency.py
```

Select focused helpers through `tools/check_manifest.json`, `tools/README.md`,
and `docs/framework-maintenance.md`. The manifest owns check IDs, routes,
dependencies, profiles, triggers, and platform scope.

This helper validates the AlatyrCore repository itself. It is not a portable
framework requirement for target projects.

Also perform a manual gate review:

- no source-project facts in `framework/`
- no hard-coded project commands as framework requirements
- installer flow, readiness checklist, and plan template agree
- target templates remain placeholders
- README still lets an assistant install the framework without external
  explanation

If project-specific validation is later added to this repository, document it
as this repository's adapter validation, not as a framework requirement.
