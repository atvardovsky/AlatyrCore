# Subagent Delegation Flow

Use this optional overlay in `{PROJECT_NAME}` only when the
`subagent-delegation` module is enabled and the selected operation has a
bounded delegation candidate.

Start with task-scale overlay `delegation-preflight`. Select
`delegated-execution` only after capability and worker-context delivery are
verified and the work requires the governed tree tier.

## Target Sources

- Portable rule: `.ai/framework/subagent-delegation.md`
- Task decomposition policy: `.ai/assistant/task-decomposition.json`
- Task decomposition template:
  `.ai/assistant/templates/task-decomposition.md`
- Target policy: `.ai/assistant/delegation-policy.json`
- Role catalog: `.ai/assistant/workers/role-catalog.json`
- Orchestration prompt: `.ai/assistant/prompts/worker-orchestration.md`
- Capability index: `.ai/assistant/assistant-capabilities.json`
- Selected surface capability:
  `.ai/assistant/assistant-capabilities/{SELECTED_ASSISTANT_SURFACE}.json`
- Packet template: `.ai/assistant/templates/subagent-task-packet.md`
- Execution-plan template:
  `.ai/assistant/templates/worker-execution-plan.md`
- Execution-tree ledger template:
  `.ai/assistant/templates/delegation-execution-tree.json`
- Single depth-one read-only receipt:
  `.ai/assistant/templates/single-read-only-delegation-receipt.json`
- Result template: `.ai/assistant/templates/worker-result.md`
- Machine result template: `.ai/assistant/templates/worker-result.json`
- Branch envelope template:
  `.ai/assistant/templates/delegation-branch-envelope.json`
- Branch checkpoint template:
  `.ai/assistant/templates/delegation-branch-checkpoint.json`
- Parent operation or large-task packet: `{PARENT_OPERATION_OR_PACKET}`
- Target validation: `{TARGET_VALIDATION}`

## Activation Gate

1. Select the parent operation, task profile, changed facts, risk, source-of-
   truth owners, allowed actions, task decomposition, and primary critical-path
   next action first.
   Record the parent's current logical scope and authorized phases. A delegated
   packet can narrow but never broaden them.
2. Respect request preference `auto`, `allow`, `forbid`, or
   `require-supported`. `require-supported` still does not bypass capability,
   permission, approval, or safety gates.
3. Confirm the candidate has an implementation level that permits worker
   execution, is independently useful, non-blocking, locally verifiable, and
   disjoint from concurrent writes and semantic ownership.
4. Skip delegation when preparation, coordination, or review is likely to cost
   more than primary execution, unless the canonical executor-preference rule
   requires that part to use a worker or remain explicitly blocked. Never silently
   weaken `require-supported`; `forbid` and authorization still win.
   Treat the minimum independent-packet threshold as an activation gate, not a
   requested worker count.
5. Keep semantic, architecture, security, migration, approval, external-
   effect, and final-convergence work with the primary assistant.
6. Load only the capability index and selected surface record. Read the
   selected surface `surface_state` and `worker_context_mode`. Proceed only
   when the state is selected for the target and context delivery is
   `isolated-explicit` or `inherited-measured` with evidence. Proceed no
   further when context is inherited but unmeasured.
7. Proceed only when the state is
   selected for the target, not unsupported, and backed by current evidence.
   Unknown, stale, expired, or unverified state falls back to primary
   execution or explicit user review.
8. For new/requalified inspect-only routes, use `runtime-review` per
   `lifecycle-checkpoints.flow.md`. Unobservable work stays primary-owned
   subject to executor preference. A hold never refills the allocation.

## Capability And Role Selection

1. Reuse the verified selected capability record. Load the target decomposition
   policy, delegation policy, and role catalog only after preflight succeeds.
2. Select the surface's verified dispatch backend: `native`, `external`,
   `suggestion-only`, or `unsupported`. An external backend must reference an
   approved target AI-infrastructure dispatcher with provenance, permissions,
   privacy, approval, and failure behavior.
3. Confirm exact client/runtime, explicit or automatic delegation, project
   worker definitions, tool restrictions, write isolation, background/nested
   behavior, model override, parallelism, actual-model evidence, client
   version, verification, expiry, permissions, and target role binding.
4. Select `fast-focused-worker` only for small, focused, reversible, context-
   bounded work with objective local validation.
5. If the requested model is unavailable, unsupported, unknown, expired,
   rate-limited, or not selectable by the client, apply the recorded fallback.
   Never report a model as used without evidence.
6. Apply the canonical `subagent-delegation.md#economical-model-selection`
   contract. Resolve `worker-model-selection.json`, choose the least costly
   eligible verified model/effort, and hash-bind it in either receipt tier.
   Reconcile actual usage before accepting results; a hard ceiling cannot be
   verified from an unobserved inherited/default model.

## Evidence Tier

1. Use the lightweight single-worker receipt only for exactly one depth-one,
   inspect-only worker with no write scope, retry, child proposal, or semantic
   overlap.
2. Use the full execution-tree ledger for multiple workers, depth two, any
   write scope, retry, child proposal, or semantic overlap.
3. Both tiers must bind canonical policy and capability digests, measured
   context/result artifacts, structured findings, normalized stop reason, and
   primary convergence.
4. Enforce the same resolved target-policy and portable context, raw-result,
   and accepted-summary word ceilings in both tiers. Missing, unresolved, or
   exceeded limits fail closed; compact evidence never weakens an invariant.
5. Escalate from the receipt to the full ledger as soon as any full-tree
   condition appears. Do not retrofit missing tree evidence after execution.

## Task Graph And Readiness

1. Instantiate `.ai/assistant/templates/worker-execution-plan.md` into a
   target-approved operation evidence path or inline completion evidence before
   dispatch. Do not write live execution state into the reusable template.
2. Use `PLANNED`, `BLOCKED`, `READY`, `RUNNING`, `REVIEW_REQUIRED`, `DONE`,
   `FAILED`, or `CANCELLED`. Only the primary assistant marks readiness.
3. Reject dependency cycles and concurrent overlapping writes. Keep shared
   semantic owners in a primary-owned convergence task.
4. Mark a task `READY` only after dependencies, context, scope, role,
   acceptance, validation, capability, and authorization are resolved.
5. Keep `L6` and `L7` work primary-only. Split evidence collection into
   separate `L1` subtasks when useful.
6. Apply target limits for depth, delegates, children, context, results,
   summaries, retries, and parallel work. The primary owns branch authorization.
   A verified coordinator may use nested transport for read-only depth-two
   children inside a hash-bound primary envelope; otherwise return proposals.
   Bind the ledger to the canonical JSON digest of the resolved policy, bind
   the envelope to the measured capability-evidence artifact digest, and
   compare its expiry with the execution ledger's recorded timestamp.
7. Assign one unique coverage key per packet and stop at evidence saturation.
   Reject duplicate or overlapping coverage unless the primary records a
   bounded reconciliation reason.

## Packet And Dispatch

Apply the canonical assignment protocol and adopted receipt/node observation:
messages do not establish execution; reconcile uncertain writers before retry.
Planning or a later-batch discussion never authorizes edits. Before each launch,
continuation or expansion, recheck the exact packet, current action ceiling,
cumulative worker limits and current admitted allocation. Reuse the existing
admission/cooperation controls where supported; previews reserve nothing.

1. Create one packet per delegate by instantiating
   `.ai/assistant/templates/subagent-task-packet.md` into a target-approved
   operation evidence path or inline completion evidence.
2. Inherit context by packet digest and send only the delta. Include required
   and excluded context, files, actions, tools, dependencies, acceptance,
   validation, result budget, summary budget, and return format.
3. Keep the primary agent on the immediate critical path. Dispatch only
   independent sidecars or workstreams that materially reduce wall-clock time.
4. Use parallel dispatch only for disjoint write scopes. Stop a packet when
   risk, ambiguity, permissions, dependencies, or scope expand.
   Also stop at the depth, worker, context, or retry limit and record the
   normalized stop reason.
5. Provider-native worker definitions are thin target bindings. Generate or
   update them only for a verified supported surface and record their paths in
   that surface's capability record.

## Result Review And Convergence

For ongoing communication, apply
`.ai/framework/subagent-delegation.md#parent-scoped-communication`. Use the existing
ledger's optional `communication` only after explicit adoption. Independent
sessions never share working state implicitly; nested parents use separate
groups. Native transport remains capability-dependent; otherwise checkpoint and
refresh the bounded packet. Channel views are not acceptance or permissions.

1. Normalize the return through the machine result and human view; record the
   measured input-context, raw, and accepted-summary artifacts, SHA-256 identity, actual
   surface, role, model or unverified status, base
   revision, files touched, machine-readable tool IDs, validation, structured
   findings with owner/surface/evidence/proof-obligation references, boundary
   evidence, and residual risk.
2. Reject output outside packet scope or output that changed a prohibited
   fact, action, permission, or surface.
3. Review the result against current repository state; do not assume the
   delegate's fork, context, or baseline is current.
   At candidate freeze, compare relevant peer corrections with exact selected
   peer/candidate hashes. Record applied, rejected or deferred dispositions in
   existing evidence; preserve unresolved material corrections. Recheck that
   bounded snapshot before consuming its proof. Importing an earlier patch does
   not establish reconciliation with a later peer revision.
4. Run or repeat target validation required by combined risk.
5. Reconcile changed facts, approvals, companion surfaces, and workstreams in
   the primary operation or large-task packet.
6. Record the combined Project Contour Sync Decision in primary convergence;
   no worker result independently establishes project documentation freshness.
7. The primary assistant performs final logical integrity review and reports
   completion. Delegate-local success is not final success. The primary
   rechecks the newest user instruction before integrating writes, committing,
   publishing, or performing a live external action.
8. Retry only target-declared transient or locally repairable failures. Reject
   scope violations, return contradictions to the primary, and revalidate
   stale results against current repository state.
9. Review child proposals as new primary-owned decisions. For recursive work,
   verify the branch envelope and checkpoint, including accepted/rejected child
   partitioning; a worker cannot expand either.
   Load accepted summaries in routine primary context and raw child evidence
   only for a named review trigger.

## Final Evidence

Report:

- activation decision and expected benefit
- parent decomposition plan, selected implementation levels, and ready tasks
- packets dispatched or skipped and why
- assistant surface, selected role, requested model, actual model or
  unverified status, and capability freshness
- context, actions, tools, write scope, and isolation
- delegate validation and primary review result
- fallback, rejected output, rework, and residual risk
- tree depth and context/result/primary-summary budget use, coverage keys,
  branch envelopes/checkpoints, child proposals, and stop reasons
- measured latency or cost only when comparable evidence was captured

## Rejection Criteria

Reject or revise delegation that overlaps writes, delegates unresolved project
decisions, broadens permissions or approval, accepts unvalidated output,
silently substitutes models, or skips primary convergence.
