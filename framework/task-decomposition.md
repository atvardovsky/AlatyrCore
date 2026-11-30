---
alatyr_doc:
  id: framework.task-decomposition
  type: framework-rule-owner
  owns_rules:
    - ALATYR-DECOMPOSITION-001
  depends_on:
    - ALATYR-CONTEXT-001
    - ALATYR-SOURCE-001
    - ALATYR-RISK-001
    - ALATYR-APPROVAL-001
    - ALATYR-AUTHORIZATION-001
    - ALATYR-INTEGRITY-001
  applies_to:
    - docs-local
    - code-local
    - business-change
    - architecture-change
    - data-change
    - security-sensitive
    - ai-infrastructure
    - framework-upgrade
---
# Task Decomposition

Decompose non-trivial requests before analysis, modification, validation,
delegation or final evidence. Use one local task for small work. Decomposition
does not require workers: the primary executes when delegation is unavailable,
unsafe or uneconomical. The target owns areas, source owners, validation, worker
capabilities, level thresholds and evidence storage; this portable contract owns
decomposition shape and safety boundaries.

## Objective

Choose the smallest quality-preserving path: semantic responsibilities before
files; one primary strategy; bounded per-task context; explicit levels,
dependencies, owners, validation and allowed actions; primary or eligible worker
execution; primary-owned convergence. Reduce repeated loading without hiding
risk, skipping canonical owners, weakening approval or escalating discussion.

## Decomposition Sequence

For every non-trivial request:

1. Classify current user authorization, allowed actions, task profile, task
   scale, changed facts, project areas, and risk.
2. Select exactly one primary analysis strategy and any policy-required review
   passes. Create a bounded problem model with inspectable claims and proof
   obligations. Record incident family and lifecycle state when the task
   continues failed repair work; never record private reasoning or chain-of-
   thought.
3. Split the work by changed fact, canonical owner, contract, area,
   dependency, validation need, and support-surface synchronization.
4. Assign one implementation level to each subtask.
5. Record dependencies and reject cycles.
6. Select the executor: primary assistant, eligible worker role, suggestion-
   only handoff, or blocked.
7. Attach bounded context, explicit non-goals, assigned proof obligations,
   allowed files or surfaces, validation, and acceptance criteria.
8. Execute or dispatch only ready tasks.
9. Reconcile proof obligations, review passes, results, changed facts,
   approvals, validation, documentation, diagrams, support information, and
   residual risk in the primary operation.

For a small request, the decomposition result can be one task with one profile,
one local surface or direct neighbor set, and compact final evidence. Do not
create heavy operation packets when the one-task plan is enough.

At large-task initialization, inspect task/model/package bindings, approval
metadata, checkout orientation and whole-owner/fact review routes before heavy
execution. Repeat only after prerequisite changes. Readiness grants no
execution/diff authorization or acceptance; small tasks need no additional pass.

### Contract-Bound Work Parts

For behavior-changing module/interface work, classify `contract-sensitive-multipart`
and populate optional `contract_work` in the existing model, reusing task IDs.
Before implementation, bind each part's target-relative contracts/SHA-256, level,
executor/reason and distinct required positive/negative obligations. Review owner
responsibility, inputs/outputs/units, dependencies, state/effects, errors and
applicable deadline, ordering, retry, recovery and capacity contracts. Reference
them; do not copy them into packets. Missing/conflicting contracts require owner
decisions, never acceptance inferred from code.

Keep integration/end-to-end obligations separate. Use independent expected
results, actual internal boundaries and evidence that injected faults were reached.
Check coherent slices and the final frozen-result matrix. Component passes do
not discharge original outcomes; logical clocks do not prove real-clock load.
Declarations are not run evidence.

Current validation deduplicates bounded contract reads; overflow requires
decomposition, not omitted owners. Frozen history keeps historical bindings
unless selected for new completion. Small tasks need neither this field nor
additional bootstrap.

Workers reference existing receipt/tree paths and nodes, not containing-record
hashes. Primary convergence binds the completed model's operation/base/strategy/
digest; original worker input-context hashes remain immutable. This avoids hash
cycles. Canonical evidence validation checks scope, artifacts and assigned
obligations, not authenticated provider provenance or semantic correctness.
Use one operation-wide record; splitting records cannot reset cumulative delegation budgets.

## Analysis Strategy Contract

### Active Task Selection

Register authorized non-trivial work in the bounded active-task index: task,
scale, phase, hash-bound runtime model and ended-work closure. Validate model,
projection, strategy, obligations and reviews with or without a package. Open
duties may remain during execution, never completed-task acceptance.

Validation takes task ID and independently classified scale; records cannot
self-downgrade. An empty index cannot prove no work exists. Without write authorization,
inspect-only registration may stay host-native/in-memory; report unavailable
machine verification. Eligible small tasks default inline without models or
durable receipts.

Keep at most 128 current/recent headers. Changed-scope checks load active,
selected or changed receipts; full checks may inspect all registered entries,
not arbitrary ignored history. Active tasks retain live models/projections;
reviewed cross-worktree handoffs follow
[session continuity](session-continuity.md#worktree-prerequisites-and-active-handoffs)
without historical freshness exemptions.
Explicitly reviewed active handoffs may bind closed `artifact_manifest`s:
original model path/hash, each consumed ignored artifact's logical path/hash,
and exact retainable copies in that task/model-digest namespace. Preserve
model/projection bytes, captured probe inputs, outcomes, obligations and authority.
Verify every copy and extant original; reject missing/extra/conflicting/unsafe/
oversized mappings; verify nonignored inputs normally. Only that nonselected
archived active model may use these locations. Selected work requires original
runtime evidence and explicit rehydration. Manifests waive no freshness,
completion, execution or privacy requirement; ordinary authoring and closed/package
witnesses gain no implicit artifact aliases.
Closed non-small tasks retain sanitized hash-bound model/projection witnesses
in durable task-evidence storage, bound from closure with original model digest
and task/operation/fact lineage. Historical validation uses frozen witnesses,
not ignored runtime files; historical schemas never establish new acceptance.
Retention requires privacy review, excluding secrets, raw chats and private
reasoning. Preserve ended work before retiring headers; never auto-delete
evidence. Registration and closure grant no authorization.

For long incidents, derive a header-only frontier retaining every active ancestor
and failed gate, not just leaves. Missing lineage, cycles or duplicate IDs make
it unknown. Navigation cannot retire tasks, resolve gates, infer shared causality
or narrow validation. Load retained models for named decisions, dependencies or
conflicts only.

Author active state from a separate draft: validate the model, derive its compact
projection and synchronize selected registration in one conflict-checked local
operation. Preserve unresolved duties and other tasks; reject closed-task rewrites.
Synchronization creates neither evidence nor acceptance and needs no per-checkpoint
full support rebuild.

Completion binds current task ID and independently selected class through
finalization, upgrade verification and canonical validation. Require explicit
task acceptance, including applicable original-case acceptance. General health
or current-change scope alone cannot prove closure. Read-only health needs no
invented task binding.

Closure separates implementation, evidence finalization and publication. Complete
implementation may have provisional/blocked evidence. Current-task acceptance
requires final evidence with reproducible repository binding. Publication is
optional, separately authorized; task status/final snapshots imply no commit/push.
Publication claims require a hash-bound local observation receipt: task/operation
identity, immutable observed remote-tracking revision and valid timestamp. It
verifies local observation, not current live remote state or publication authority.

Use the [engineering-evidence](engineering-evidence.md) capture disposition.
Record knowledge review as reviewed, deferred, or not-required with a reason;
do not manufacture a promotion when an existing owner already serves the task.
Recurrence discovery uses registered task/package headers and verified closure
bindings. Family, failed-gate, and owner matches are review signals, not causal
proof. Missing registration, stale bindings, or exhausted limits mean incomplete
discovery, not no recurrence. Keep scratchpads out of durable records.

An analysis strategy structures evidence for the current problem. It grants no
authority, does not replace a task profile, and cannot enable Debug Mode. Use
exactly one primary strategy:

- `direct-local`: settled, local, non-semantic work; the small-task default
- `invariant-first`: business, data, state, ownership, or semantic change
- `hypothesis-driven`: uncertain defect cause or observed behavior
- `architecture-comparison`: architecture patterns, boundaries, or options
- `evidence-synthesis`: broad audit or conflicting distributed evidence
- `exploratory-design`: unclear goals, constraints, requirements, or owners

`adversarial-review` is a review pass, never a primary strategy. Require it for
security, protected, destructive, public-contract, approval-sensitive, or
similarly high-impact work.

For non-trivial work, load the compact strategy index and only the selected
descriptor. Do not load every descriptor. `direct-local` stays inline and
loads no strategy catalog for eligible small tasks. If selection is ambiguous,
remain read-only and use `exploratory-design` until the missing facts or
authority are resolved.

The problem model records objective, non-goals, facts, assumptions, unknowns,
changed facts, invariants, hypotheses or alternatives when relevant, proof
obligations, counterexamples, unresolved decisions, and evidence references.
These are inspectable conclusions and verification duties, not private
reasoning or chain-of-thought. A required obligation must pass, be explicitly
waived by authorized policy, or remain visibly failed or blocked; unresolved
required obligations prohibit completion.

The model also carries a compact incident contract. The first bounded defect
repair may use `new`; its first correction uses `continuation`; the second
corrective iteration and later use `systemic-repair`. Escaped defects, failed
required gates, recurring corrections, and systemic repairs require an
explicit lifecycle model with terminal outcomes, boundaries, transitions, and
conservation rules. Keep this evidence in the active projection so a resumed
assistant cannot silently return to isolated-file reasoning.

Current problem-model schema 7 requires each restoring behavior delta to carry
`repair`: kind (`settled-correction`, `incident-repair`, or
`reviewed-non-defect`), concrete reason, original `source_refs`, accepted
`invariant_ids`, and required `proof_obligation_ids`. The delta's `after`
states the expected restored behavior. Reuse source finding IDs. Unrelated
settled corrections may share a non-incident batch; do not invent a common
incident family or competing hypotheses for a settled cause. Completion needs
passed, evidenced restoration obligations, not waived/open proof.
Uncertain/systemic repairs retain incident identity, original case and review;
classification never removes captured obligations. Frozen model schemas 4/5/6
remain historical witnesses, not proof of schema-7 current-task acceptance.
Task publication retains a sticky `repair_review_required` header. Validators
compare available same-task baseline headers and durable witnesses; a missing
legacy incident disposition requires reconciliation, not assumed absence.
Selected-task completion requires an explicit comparison base for this check;
health inspection without a selected completion claim does not.

When a task changes a validator, checker, schema, gate, generated projection,
or another machine-enforced contract, add `machine-enforced-contract` risk and
activate semantic enforcement closure. Each normative requirement binds its
canonical source, enforcement references, positive evidence, retained
counterexample IDs, and required proof-obligation IDs. Such work always
requires `adversarial-review`; the reviewer derives a weaker counterexample
from the normative source instead of treating the author's fixture as an
independent oracle.

Limit problem models to 65,536 canonical serialized bytes, 6,000 structured
words and schema-bounded collections/strings. Overflow requires digest-linked
successors or disjoint task-bound models, never truncated unresolved obligations
or required evidence.

Every non-trivial model has a deterministic active projection bound to its full
model digest. Limit payloads to 16,384 bytes and 1,200 words; retain task scope,
repository binding, changed facts, current assumptions, invariants, strategy-specific
claims, reviews, obligations, unresolved decisions and latest transition.
Routine execution/continuity loads projections; full history requires a named
conflict, stale/invalid projection or transition update.

Installed model/projection authoring templates, with neutral placeholder
substitutions, must materialize into current canonical schema-valid instances.
Matching filenames/versions cannot excuse drift in required fields, limits or enums.

Strategy transitions are historical evidence. Their assumption and obligation
references must resolve, but a referenced assumption may remain invalidated and
a reopened obligation may later pass. Current completion is decided from the
obligation's current state and evidence, not frozen by an earlier transition.

### Evidence-Guided Analysis

Schema 7 requires `analysis_evidence` for hypothesis-driven work, not small
settled tasks. Probes bind obligations/uncertainties, methods, action kinds,
supporting/refuting predictions, input hashes and results. Unrun, inconclusive
or stale evidence proves no cause. Execution requires authorization; hashes
prove identity, not authenticity or causality.

Before implementation, freeze required diagnostic inputs in approved evidence
paths; rerun changed live-input checks. History cannot prove current validity.
Retain source/test copies in target-reviewed inert formats (`test_case.py.snapshot`);
verify actual discovery configuration. After packaging rerun affected prescribed
validation without hiding failures through narrower scope; structural/hash checks
cannot execute it.

Artifact verification accepts 4 MiB per unique path and 16 MiB total. Reads use
remaining allowance, permitting one overflow-probe byte. Reuse duplicate-path
digests; stop on unreadable or oversized input.

Evidence `updates` revise conclusions without switching strategy. Preserve
captured questions, revision effects and challenges; resolve with bound new
evidence. Projection 5 retains pending revisions, relevant rejected explanations
and unresolved duties. Publication verifies artifacts transactionally;
historical witnesses do not establish current-task acceptance.

Passed rich reviews bind `review_challenges` to original/normative sources,
counterexamples, obligations and artifacts. Derive challenges from requirements,
not passing fixtures; reviewer labels prove no independence.

Digest-bound advice retains readiness, required work and unknown costs. Prefer
lower-impact checks; reassess recurrence. Primary review judges relevance, not
prediction count. At equal duty/risk, prefer unrun probes before retry review;
retain prior-result identity. Supporting/refuting observations must differ;
justified repeats remain allowed. Advice grants no authorization, acceptance,
scheduling authority or proven optimality.

At material evidence/scope, worker or continuity boundaries, re-anchor current
intent, authorization, owners and unresolved duties. Name the next obligation,
question and proof condition; distinguish ready/blocked/unknown work. Invalidate
stale readiness and advice together. Use optional
[execution focus](task-state-delivery.md#execution-focus) when installed,
otherwise use the bound active projection manually.

## Implementation Levels

Implementation levels describe how deep a subtask may go. They are action
ceilings, not permission grants.

Level `L0`: discussion only.
Use for questions, tradeoff discussion, brainstorming, or clarification.
Allowed actions: read-only.
Executor: primary assistant unless the target explicitly permits read-only
review workers.
Quality gate: no repository edits.

Level `L1`: read-only analysis.
Use for inspection, evidence collection, issue review, inventory, status, or
recommendations.
Allowed actions: read-only.
Executor: primary assistant or read-only worker.
Quality gate: report evidence and uncertainty; do not modify files.

Level `L2`: documentation or support update.
Use for bounded docs, adapter support information, prompts, gates, diagrams,
or generated-reference updates when the underlying project fact is already
owned elsewhere.
Allowed actions: docs-only or adapter-only as selected by current scope.
Executor: primary assistant, documentation worker, or fast focused worker when
the target policy permits it.
Quality gate: no invented facts; reconcile with canonical owners.

Level `L3`: tests or validation.
Use for adding or running tests, checkers, fixtures, or validation evidence
when product behavior is already understood or being characterized.
Allowed actions: read-only or code-and-tests according to current scope.
Executor: primary assistant, test worker, reviewer, or fast focused worker
when local acceptance is objective.
Quality gate: do not change expectations to hide a defect or bypass the
selected contract.

Level `L4`: bounded implementation.
Use for a local code change with settled design, known owners, bounded write
scope, and objective validation.
Allowed actions: code-and-tests.
Executor: primary assistant or implementer; fast focused worker only for small,
reversible, mechanically verifiable tasks.
Quality gate: validate locally and update required companion surfaces.

Level `L5`: coherent change package.
Use when code, tests, docs, diagrams, support information, approvals, or
multiple project surfaces must move together as one semantic result.
Allowed actions: docs-only, adapter-only, code-and-tests, or full-with-
approval according to current scope.
Executor: primary assistant owns convergence; workers may handle bounded
sidecars only.
Quality gate: one global logical integrity review over the combined repair set.

Level `L6`: architecture or business decision.
Use for accepted behavior changes, architectural intent, source-of-truth
conflict resolution, data ownership, public contracts, security posture, or
other semantic authority decisions.
Allowed actions: read-only until the target decision owner and required
approval are explicit.
Executor: primary assistant only. Related evidence collection can be split
into separate `L1` read-only subtasks, but workers must not own the `L6`
decision task.
Quality gate: route accepted facts to canonical owners before implementation.

Level `L7`: protected external or publication action.
Use for commit, push, deploy, destructive action, live external effect,
credential, permission, spend, production dependency, migration, or release.
Allowed actions: only the explicitly authorized current phase and approval
scope.
Executor: primary assistant only.
Quality gate: recheck newest user authorization immediately before action.

## Executor Selection

Choose the least costly executor that can satisfy the subtask's implementation
level and validation without increasing total coordination cost.

Honor explicit delegation preferences before applying cost fallback. A target
or current request's `require-supported` requires a worker for each represented
eligible L1-L4 part; unavailable capability blocks that part and requests direction,
not silent primary substitution. `forbid`, authorization and safety still win;
conflicting preferences require reconciliation. Keep independent authorized work
moving. L5 convergence remains primary-owned with existing bounded sidecars.
Reuse bounded workers in dependency-ordered waves without increasing budgets.
`auto` retains cost-aware local execution; declarations never prove dispatch.
Do not collapse distinct delegable parts or relabel levels to evade required delegation.

Primary execution is preferred when:

- the plan has one ready task
- the task owns a semantic, approval, architecture, or conflict decision
- worker setup, packet creation, review, or merge cost exceeds expected gain
- current capability evidence is missing, stale, expired, or unavailable
- write scopes overlap or dependencies are unresolved

Worker execution may be proposed or used only when the target delegation
module, policy, role catalog, and selected assistant capability record permit
it. A worker receives a task packet after the primary assistant assigns the
implementation level, context, scope, dependencies, proof obligations, and
validation. Workers may satisfy assigned local obligations but cannot select
the global strategy or accept, waive, or close primary-owned obligations.

When a worker identifies useful descendant work, it returns a bounded child
proposal unless the primary has issued a hash-bound, read-only branch envelope.
Inside that envelope, a verified branch coordinator may use nested transport
for depth-two inspection while the primary retains authority and convergence.
Apply the target delegation-tree depth, total-worker, child, context, result,
summary, retry, parallelism, coverage, and stop limits. The minimum number of
independent candidates is an activation threshold, not a desired worker count.

## Quality Guard

Escalate the level or return work to the primary assistant when:

- a changed semantic fact appears
- source-of-truth ownership is missing, disputed, or contradicted
- approval, authorization, safety, security, data, architecture, public
  contract, or live-external scope appears
- validation fails or does not prove the changed contract
- a repair repeats, escapes, or invalidates a previously passed local gate
- a worker reports a scope violation, stale baseline, unexpected repository
  state, or architecture deviation
- a new dependency or relationship appears during the task

Escalation should load only the new owner, relationship, policy, or validation
surface that triggered it. Do not respond to escalation by loading the whole
adapter or project.

## Evidence

For material work, final evidence should include:

- decomposition policy and template revision
- selected strategy, selection evidence, bounded problem model, active-
  projection digest and measurements, incident/lifecycle state, and required
  reviews
- task IDs, implementation levels, and executor decisions
- proof-obligation assignment and final acceptance status
- dependencies and readiness/blocker state
- context selected and intentionally omitted for each task
- worker packet/result IDs and execution-tree ledger when delegation was used
- delegation-tree depth, semantic coverage, overlap decisions, budget use,
  branch envelopes, accepted checkpoints, child proposals, cancellation, and
  stop reasons
- measured raw-result words and accepted-summary words loaded by the primary
- validation and acceptance evidence per task
- primary convergence result and residual risk
- learning-outcome classification, evidence, proposed owner, and promotion
  state when the task exposes a reusable project or AI-infrastructure lesson

A learning-outcome classification is routing evidence only. It does not update
project knowledge, architecture, skills, prompts, gates, checkers, or flows and
does not grant promotion authority; use the owning lifecycle and approval
contract before any such change.

Do not claim cost, latency, or quality improvement without comparable
measurement. A decomposition plan is evidence of process structure; it is not
proof that an assistant understood or followed every rule.

## Rejection Criteria

Reject or revise decomposition that:

- splits by files before identifying changed facts and owners
- marks dependent or overlapping semantic work as independent
- assigns architecture, business, approval, commit, publish, or live-external
  authority to a worker
- chooses a faster worker for a task whose risk requires stronger reasoning
- hides missing context behind a low implementation level
- runs full orchestration for a small one-task request without a concrete
  benefit
- accepts local worker success as final operation completion
- selects multiple primary strategies or bulk-loads strategies for a small task
- records private reasoning or unsupported conclusions as project evidence
- claims completion with an open, failed, blocked, or unevidenced required
  proof obligation or review
- treats the second corrective iteration as a new isolated task or omits the
  whole-lifecycle model after systemic escalation

Reviewed historical closure/publication notices follow `approval-records.md`:
preserve blocked/provisional outcomes/publication observations; no task closure,
required-proof satisfaction or current-task acceptance exemption. Remote-tracking
ref movement cannot rewrite publication receipts.
