---
alatyr_doc:
  id: framework.subagent-delegation
  type: framework-rule-owner
  owns_rules:
    - ALATYR-DELEGATION-001
  depends_on:
    - ALATYR-CONTEXT-001
    - ALATYR-ADAPTER-001
    - ALATYR-APPROVAL-001
    - ALATYR-AUTHORIZATION-001
    - ALATYR-INTEGRITY-001
    - ALATYR-BRIDGE-001
    - ALATYR-DECOMPOSITION-001
  applies_to:
    - code-local
    - ai-infrastructure
---
# Subagent Delegation

This file defines how an installed Alatyr adapter may let a primary assistant
delegate tasks from the primary-owned decomposition plan to subagents or faster
models without transferring project authority or final responsibility.

Subagent delegation is optional and capability-gated. The target adapter owns
the delegation policy, supported assistant surfaces, verified model bindings,
parallelism limits, tool and write permissions, validation, and evidence.
Portable framework core does not require a vendor, model, client feature, or
paid service.

The word `subagent` names a portable worker role, not a product-specific API.
A supported assistant surface may execute the same packet through a native
worker, an approved external dispatcher such as a target tool, MCP server, or
wrapper, or a suggestion-only handoff. When none is supported, the primary
assistant continues locally unless explicit required delegation blocks that part.
Apply [executor preference precedence](task-decomposition.md#executor-selection)
before cost fallback. Contract-bound parts use the existing receipt/tree verifier,
not a second acceptance engine or a declaration that a worker ran.

An enabled target owns a portable worker layer made of a delegation policy,
role catalog, orchestration prompt, task graph, execution-tree ledger, bounded
packet, primary-approved branch envelope, normalized result, branch checkpoint,
and primary convergence record. Provider-native agents, managed workers,
external dispatchers, and suggestion-only handoffs are thin execution
bindings to that layer. They do not become policy or project-knowledge owners.

## Responsibility Boundary

The primary assistant remains the operation orchestrator. It owns:

- request interpretation, task profile, changed-fact and risk classification
- source-of-truth, business-rule, architecture, and approval decisions
- the critical-path next action and workstream dependencies
- subagent packet review, result integration, cross-workstream reconciliation
- final logical integrity review, target validation, and completion evidence

A delegate is an execution surface, not a project owner, approver, decision
authority, or automatically enrolled team actor. Delegation does not broaden
allowed actions, tool permissions, network access, approval scope, or changed
files.

Separate dispatch authority from dispatch transport. The primary owns every
branch envelope and all project decisions. A verified branch coordinator may
use provider-native nested transport only for read-only children inside that
immutable, hash-bound envelope. It cannot expand depth, actions, tools, paths,
semantic scope, coverage, context, result, retry, validation, or expiry limits.
Any requested expansion returns to the primary as a proposal.

Delegation also does not broaden current user authorization. A worker inherits
only the parent scope and authorized action phases. It must not commit, push,
publish, deploy, or perform live external effects unless the newest parent
request explicitly authorizes that phase and the primary assistant rechecks it
before integration or execution.

## Activation Gate

Evaluate delegation only after selecting the main operation and task profile.
Use it when all applicable conditions are satisfied:

- the primary assistant has identified its immediate critical-path action
- a sidecar or workstream is independently useful and does not block that next
  action
- the packet has one coherent goal, bounded context, and explicit non-goals
- read/write surfaces are disjoint from concurrent packets, or the packet is
  read-only
- acceptance criteria and validation are local and objective
- required capability, model-access, permission, and freshness evidence exists
- the primary assistant can review and converge the result before completion

Do not delegate merely because a client supports subagents. Skip delegation
when packet preparation, result review, or synchronization is likely to cost
more than doing the work locally.

## Capability-First Evidence Tier

Resolve worker capability before loading task graphs, role catalogs, packet
templates, or recursive evidence contracts. Load the capability index and only
the selected assistant-surface record. The record must state how worker context
is delivered:

- `isolated-explicit`: the worker receives only the explicit bounded packet
- `inherited-measured`: inherited context is permitted only when it is measured
  and included in evidence
- `inherited-unmeasured`: keep work local because the delegated context cost and
  scope cannot be proven
- `unsupported` or `unknown`: keep work local or request runtime verification

After successful preflight, use the smallest evidence tier that preserves
reviewability:

- one depth-one, inspect-only worker with no retry, child proposal, overlap, or
  write scope uses the lightweight single-worker receipt
- multiple workers, depth two, any write scope, retry, child proposal, or
  semantic overlap use the full execution-tree ledger

Both tiers bind the policy and capability evidence by digest, measure context
and result artifacts, constrain findings to assigned owners, surfaces, and
proof obligations, and require primary convergence. A lightweight receipt is
an evidence optimization, not a weaker authorization or review path.

Both tiers use the same supported analysis strategies and model-digest rules.
Schema-2 lightweight receipts record worker `result.validation` separately
from primary convergence validation: success requires worker evidence and
acceptance requires primary evidence. Schema-1 receipts remain historical or
migration-limited, not current acceptance; never fabricate missing evidence.

Evidence-tier optimization must preserve policy-limit parity. Both the compact
receipt and the full execution-tree ledger must resolve the same target policy
limits, reject missing or unresolved limits, preserve portable ceilings, and
compare measured context, raw-result, and accepted-summary words against the
applicable limits. Compact evidence may omit redundant ledger representation;
it must not omit an invariant or its enforcement.

Also enforce a character ceiling of 12 times each resolved word allocation,
including aggregate context, raw results, primary summaries and recursive
branch limits. This independent dense-text bound is not a tokenizer estimate.
It preserves existing record shapes and cannot replace word limits. Measure
the complete visible artifacts before applying either ceiling; minified data,
long identifiers and Unicode cannot evade it through whitespace counting.

Before dispatch, measure the actual visible packet, including prompt, supplied
bootstrap, metadata and selected content, not only file estimates. Freeze that
payload and reserve capacity for conditional expansion and other workers.
Recheck cumulative measurements before supplying an expansion. An insufficient
packet requests bounded context or stops; it must not guess. Verify observed
context against the allocation afterward. Post-result rejection cannot recover
spent context, and portable preflight never implies a provider-native cutoff.

## Task Planning Contract

Keep candidate inventory, selected work and simultaneous execution separate.
Plan selected independent work in bounded waves, constrained by both policy
and verified runtime parallelism. Total delegates, parent children, retries
and context remain cumulative across waves. A wave plan launches nothing:
recheck current capability, scope, budgets and completed packet IDs before
dispatch, without automatically selecting additional candidates.

Before dispatch, the primary assistant creates or reuses the target
task-decomposition plan. Each worker-eligible task records one implementation
level, one bounded goal, dependencies, changed facts, expected write scope,
required context, objective acceptance, validation, selected role, and current
status.

Use the following portable statuses: `PLANNED`, `BLOCKED`, `READY`, `RUNNING`,
`REVIEW_REQUIRED`, `DONE`, `FAILED`, and `CANCELLED`. Only the primary
assistant may mark a task ready. A task is ready only when:

- every dependency is complete or explicitly not applicable
- its semantic owner and parent authorization are already known
- required context fits the packet budget
- its write scope is disjoint from concurrent work, or it is read-only
- acceptance and validation can be evaluated without a new project decision

Reject dependency cycles. Keep tasks with shared semantic ownership in one
primary-owned convergence stream even when their mechanical work is separate.
Do not turn the task graph into an autonomous scheduler: dispatch still passes
through capability, authorization, approval, and cost gates.

## Delegation Tree And Stop Contract

The primary assistant owns the complete delegation tree and every branch
authorization. In `propose-only` mode, a worker returns child proposals for
primary dispatch. In `primary-preauthorized-read-only` mode, a verified branch
coordinator may instantiate depth-two read-only children within a primary-
issued envelope. It never gains authorization or decision authority. New
scope, overlap, failed validation, stale context, malformed evidence, or budget
pressure ends the branch and returns control to the primary.

The execution-tree ledger is the required synchronization surface for enabled
recursive delegation. It binds current-scope authorization, base revision,
recorded execution time, canonical JSON policy digest, hash-bound capability evidence,
aggregate worker budget, parent-child edges, packet and result IDs, semantic
scope, changed fact IDs, canonical owners, surface references, relationship
references, overlap decisions, child proposals, branch envelopes and
checkpoints, measured result and accepted-summary artifacts, stop reasons,
cancellation, and primary convergence evidence. A
valid packet or result is not sufficient when the tree violates budget,
coverage, semantic-overlap, authorization, or convergence rules.

Use depth `0` for the primary plan and depth `1` for ordinary workers. The
portable default maximum worker depth is `1`; a target may permit depth `2`
only through an explicit policy value not above the portable hard maximum of
`2`. Deeper delegation is invalid. The target policy also sets hard limits for
total delegates, children per parent, aggregate delegated context, total
retries, and parallel delegates. The minimum independent-packet threshold is
an activation condition, not a default fan-out target.

Give every packet a unique coverage key. Reject concurrent or descendant
packets whose coverage duplicates or overlaps work already assigned unless the
primary records a specific reconciliation reason. Stop expansion as soon as
acceptance criteria and required evidence are covered; do not seek additional
workers merely because budget remains.

Every completed, blocked, rejected, or undispatched branch records one
normalized stop reason: scope covered, evidence sufficient, coordination cost
exceeds benefit, maximum depth reached, worker/context/result/retry or primary-
context budget reached, checkpoint required or invalid, context or evidence
digest mismatch, branch-envelope violation, validation regression, semantic
decision required, overlapping scope, primary critical path, capability
unavailable, user restricted, or cancelled by the primary assistant.
Evidence saturation requires assigned local proof obligations as well as
acceptance and required evidence. Missing stop evidence or uncovered assigned
obligations is a failed delegation record, not permission to continue.

## Worker Role Catalog

The target role catalog owns reusable semantic roles such as explorer,
implementer, test runner, documentation worker, reviewer, and fast focused
worker. A role defines its purpose, action ceiling, write mode, packet limits,
required output, and prohibited responsibilities. It does not name a portable
vendor model.

Per-surface capability records bind enabled role IDs to a native profile,
approved external route, inherited model, explicit verified model, or client
default. Installation and update may create provider-native worker definitions
only after verifying that the selected target client supports project-owned
definitions. Those definitions must remain thin: point to the target policy,
role prompt, packet, result, and validation instead of duplicating them.

Do not install speculative native worker files for unsupported or unknown
surfaces. Record suggestion-only or sequential-primary fallback instead.

## Fast Focused Worker

A target may define a `fast-focused-worker` role for latency-sensitive work.
Use that role only for tasks that are small, focused, reversible, context-
bounded, and mechanically verifiable. Typical candidates include:

- one narrow interface or presentation adjustment
- a bounded test, fixture, link, inventory, or documentation update
- a mechanical edit whose design and semantic decision are already settled
- an independent read-only search or evidence collection task

The target must verify the actual model binding on the selected assistant
surface. A model name in source documentation is not capability evidence.
Record why the fast role fits, what it may touch, and which validation it must
run. Fast execution is not proof of lower billing cost or sufficient quality.

## Non-Delegable Work

Keep the following with the primary assistant or a stronger explicitly
verified decision role:

- unresolved requirements, business rules, semantic invariants, or ownership
- architecture selection, source-of-truth conflict resolution, or approval
- security, credentials, permissions, destructive actions, production access,
  spend, migrations, backfills, or external side effects
- broad refactors, shared generated artifacts, or overlapping write scopes
- final integration, global logical integrity review, and completion claims
- work whose validation depends on unstated project knowledge

If risk, scope, ambiguity, permissions, or dependencies expand after dispatch,
stop or discard the delegated result and return the work to the primary
assistant. Do not ask a delegate to resolve the boundary that made delegation
unsafe.

## Capability Negotiation

Before dispatch:

1. Confirm the module is enabled and the operation does not forbid delegation.
2. Load the target delegation policy and only the selected assistant-
   capability record.
3. Select one verified dispatch backend: native worker, approved external
   dispatcher, suggestion-only handoff, or unsupported/local fallback.
4. Confirm exact client product/runtime, explicit or automatic delegation,
   project worker-definition support and paths, tool restrictions, write
   isolation, background and nested behavior, model override, parallelism,
   actual-model evidence, client version, verification time, and freshness.
   For an external dispatcher, also resolve its target AI-infrastructure item,
   provenance, permissions, approval, privacy, and failure behavior.
5. Resolve an enabled target-owned role and its per-surface binding. Treat
   unavailable, unsupported, unknown, expired, or rate-limited bindings as a
   fallback condition.
6. Confirm allowed actions, tools, context, write scope, approval, privacy,
   validation, and maximum concurrency.
   Include target-bound runtime resource claims, not only file ownership.
   Apply the resource conflict rules in `testing-guidance.md`; shared databases,
   fixture data, ports and generated outputs may conflict across worktrees.
   Coordinate or isolate them before dispatch, without treating presence as a lock.

If model selection is unavailable, the target may inherit the primary model,
use a verified client default, suggest delegation without executing it, or
continue locally. Never silently claim that a requested model was used.

### Economical Model Selection

Adopted `model_selection: required` binds each ready/running/completed worker
to `model_selection: {path, sha256}` in either receipt tier; the primary node
uses null. Resolve `.ai/assistant/templates/worker-model-selection.json` with
the packet/node IDs and the enclosing capability digest before dispatch.
Classify the bounded task as `mechanical`, `bounded-code` or `semantic`.
Enumerate available target-authorized model/effort options, verified selection
modes, task eligibility and relative `cost_rank` (0..10000). Choose the lowest
eligible rank. A higher rank needs a concrete evidence-backed exclusion of
cheaper eligible options, not a preference or a model's reputation.

Optional `max_cost_rank` bounds selection. Record `observed` identity/effort
separately; verified observations must match the choice. Unavailable reporting
stays unverified, never guessed. A running/completed hard-ceiling assignment
requires verified observation; otherwise stop or select a reviewed fallback.
Update the reference digest after observation. Full-tree and lightweight paths
share this resolver; legacy `procedural` policy makes no enforced cost claim.

The read-only `plan-worker-model` helper selects among declared options. It
does not dispatch, change client settings, authenticate telemetry, discover an
exhaustive market, or establish prices, quality or savings. Target owners must
review suitability and cost evidence; do not remove necessary reasoning to
obtain a cheaper choice. Unsupported providers keep explicit fallback and
unverified status, not fabricated parity.

Do not infer capability parity between assistant products. The same strategy
applies through the shared packet and convergence contract, while execution
mechanics remain target-verified for each surface.

Verify start/resume versus messaging through selected capability
`assignment_protocol.operation_roles` and `evidence_ref`, without provider-parity
assumptions. Require acknowledgement or bound completion, not queued messages;
immediate completion need not expose RUNNING. Reconcile uncertain writers before
retry. Adopted `dispatch_verification: required` checks receipt/node `dispatch`
identity, attempt, operation/state/time and event reference, rejecting message-only
or reused assignments. Default `procedural` retains primary checks. Observations
grant neither authentication, native interception nor authority.

## Delegation Packet

Every dispatched task uses a bounded target packet that records:

- packet, parent-packet, operation, workstream, and parent-assistant identifiers
- depth, remaining worker and context budget, and a unique coverage key
- goal, non-goals, expected output, and local acceptance criteria
- semantic scope, changed facts, canonical owner references, surface
  references, relationship references, and overlap decision
- parent context-packet digest, context delta, and required or excluded context
- allowed actions, tools, files, surfaces, and prohibited actions
- selected assistant surface, role, model binding, and capability evidence
- dependency state, concurrency/write-isolation decision, and fallback
- validation to run and the result/evidence shape to return
- result and accepted-summary budgets
- child proposals or one primary-approved read-only branch envelope

Do not send the full project context by default. Do not split one semantic fact
across independent delegates unless one primary-owned workstream performs
reconciliation.

## Normalized Result Contract

Every backend returns or is normalized into the target worker-result contract.
It records task and packet identity, observed base revision, status, actual
surface/role/model or unverified status, touched surfaces, commands/tools,
validation, acceptance criteria, scope violations, semantic or architecture
deviations, unexpected repository state, authorization concerns, unresolved
findings, follow-up, residual risk, depth, coverage key, semantic scope,
changed fact IDs, canonical owner references, surface references, relationship
references, overlap decision, execution-tree node status, child proposals, and
a normalized stop reason.

Machine results expose findings as structured records with a stable finding
ID, severity, summary, canonical-owner and surface references, evidence
references, assigned proof-obligation IDs, and recommendation. Free-form prose
may explain a finding, but it cannot replace these routing fields. This lets
the primary assistant merge and deduplicate evidence without loading every raw
worker transcript.

The execution node binds the delivered context to a measured UTF-8 artifact;
its recorded context words must match that artifact. The machine result records
observed raw-result and accepted-summary words and characters, content SHA-256
values, input-context identity, tools used, child-result digests, evidence
references, and a deterministic subtree digest. Tool IDs must remain inside a
recursive branch envelope's allowed-tool selectors. Raw payloads remain lazy
references. Routine parent context receives only the accepted summary. A digest
proves identity and integrity, not correctness or comprehension.

Result input-context identity must equal that worker's measured delivered
artifact, including at depth two. Envelope/checkpoint context identity is a
separate optional coordinator baseline; when present it binds to the
coordinator's measured context. It need not equal any child's final delivery.
Null baseline never waives the child's measured input identity. Result hashing
uses one sorted compact UTF-8 JSON contract with unescaped Unicode; packet and
preflight digest formats remain distinct.

Distinguish selector containment from concrete-path matching. A child may
retain an identical valid selector, choose a permitted concrete path, or narrow
below a literal-directory `/**` prefix. Reject other unproven glob narrowing;
today's file list is not proof of containment. Project surfaces must satisfy
every applicable ancestor scope. Evidence artifact paths belong to their
contained artifact namespace, not the project's surface selector namespace.
Convergence review and residual-risk fields must be typed nonblank evidence,
not null presence markers.

A recursive branch also emits a hash-bound checkpoint covering its envelope,
accepted and rejected child results, completed coverage, compact conclusion,
context identity, canonical JSON digests of accepted child evidence manifests
and validation, unresolved escalation, next action, and stop reason. The
newest accepted checkpoint plus delta replaces older branch prose when work
resumes. Load raw child evidence only for a named conflict, scope concern,
failed validation, semantic decision, or final-review requirement.

Provider-native prose is not accepted directly as completion evidence. The
primary assistant must normalize it first. A missing identity, stale baseline,
out-of-scope write, unsupported model claim, or omitted required validation is
a rejection or rework condition.

## Retry And Conflict Handling

### Parent-Scoped Communication

Keep canonical project knowledge, independent-session working state and worker
groups separate. A group contains one parent and its direct children; a nested
coordinator participates in two distinct groups, never a merged namespace.
Workers submit proposals through verified native transport. The primary alone
publishes the existing ledger; group progress is derived from nodes, not another
status registry. A child sends to its parent; the parent explicitly relays a
reviewed, recipient-scoped update to siblings. No automatic cross-session or
cross-branch knowledge promotion.

Optional execution-tree `communication` binds session/tree UUIDs, local
repository/worktree identities, monotonic generation, state and bounded groups.
Updates carry unique IDs, sender/recipients, kind, bounded summary and exact
source references; findings require hashed source evidence. Preserve blockers
and contradictions in their canonical task obligations, not only disposable
updates. Keep raw conversations, secrets and private reasoning out. Validate
membership and source scope before delivery; recheck selected hashes and the
retained snapshot digest at material boundaries. Do not infer current identity
or acknowledge changes by copying fields from an unreviewed incoming record.

An optional canonical-source helper provides identity, scoped inspection and
compare-and-swap publication of an existing ignored ledger. Otherwise use a
verified target equivalent; no universal runtime command is required.
Initial channel adoption requires current primary-owned runtime-write
authorization. Publication advances one generation, preserves noncommunication
fields, uses an atomic replacement under a cooperative lock, and rejects stale
snapshots and terminal channels/primaries. It cannot alter progress or scope.
Concurrent uncooperative filesystem writers and independent clones are outside
that lock. Namespaces and reported sender IDs are not authentication or OS
isolation. Communication grants neither action authority nor acceptance.

Snapshot reads provide no push notification or proof of agent comprehension.
Use verified host messages for updates; otherwise checkpoint, pause and provide
a refreshed bounded packet before dependent work. Treat cancellation as a stop
signal, never a grant; late results require primary review and cannot reopen
closed work. Charge delivered updates against existing cumulative context
budgets. Overflow requires partition/review, never silent duty truncation.
The optional helper bounds each complete wire view to 32 KiB and unique source
hydration to 8 MiB per verification pass. Publication checks every prospective
recipient view, permits explicit stale/oversized-state repair, and forbids
mutable-ledger self-bindings. Current routing/identity must still validate;
repair cannot bypass terminal state, scope or authorization.

Retry only when the target policy allows it, the parent scope and authorization
are unchanged, and the failure is transient or has one bounded local repair.
Do not retry authorization, capability, approval, scope, dependency, semantic,
or architecture failures. Do not repeat an identical failing attempt without
new evidence.

Reject concurrent overlapping writes. Return contradictory results to the
primary assistant rather than asking workers to vote. Revalidate a result
against current repository state before integration when its baseline is
stale. Reject scope violations even when their output appears useful; create a
new primary-owned plan and authorization gate if that work is still desired.

## Dispatch And Convergence

Refill selected ready work at completion, resource release or dependency change,
within remaining policy/runtime/context, CPU/RAM and primary-review budgets.
Use existing plan priority; branch-local blocks or oversized items must not stop
unrelated eligible work. Unknown shared activity still requires coordination.

Returns stay `REVIEW_REQUIRED` until primary review accepts current source-bound
local evidence. Only accepted prerequisites unlock dependents; retries need
explicit selection within cumulative limits. Recheck plan, scope, capability and
resources before dispatch/integration. Proposals grant no reservation, permission
or authentication; source-check scheduling remains separate from target/native
execution.

Dispatch independent packets in parallel only when their write sets and
semantic owners do not overlap. Keep urgent blocking work on the primary
critical path unless delegation materially shortens that path and introduces
no coordination uncertainty.

After a delegate returns, the primary assistant must:

1. Verify packet identity, hash the recorded capability-evidence artifact,
   verify actual model/capability evidence when available,
   execution-tree node status, touched surfaces, commands run, and unresolved
   findings.
2. Reject out-of-scope, unsupported, unvalidated, or conflicting output.
3. Review the patch or evidence against current repository state.
4. Verify measured context, result, and summary artifacts, recursive envelope
   and checkpoint digests, and direct versus indirect result coverage.
5. Update the execution-tree ledger with accepted, rejected, cancelled, or
   undispatched branches and their stop reasons.
6. Run or repeat target validation required by combined risk.
7. Reconcile changed facts, approvals, companion surfaces, and workstreams.
8. Record primary convergence over delegated outputs, semantic-overlap
   decisions, aggregate budget use, validation, residual risk, and rejected
   child proposals.
9. Report delegated and locally completed work without overstating model,
   quality, latency, or cost evidence.

At dispatch/convergence, reconcile newest intent, not only the packet goal.
Preserve worker-original [request-bound work](task-state-delivery.md#request-bound-work)
bindings; review changed context, never retag stale results. Retain unaffected evidence.

A delegate result is evidence for primary review, not operation completion.

Provider-native nested delegation never grants autonomous recursion. A target
may use verified nested transport only when policy permits depth `2` and the
primary has issued the exact branch envelope. Every child packet narrows its
parent's context and remains inspect-only with no write scope.

## Cost And Performance Evidence

Optional compact handoffs may derive measured artifact references and candidate
node bookkeeping from prepared results. They remain incomplete, review-required
drafts, not accepted nodes or satisfaction of primary obligations. Keep timing
observations outside canonical result hashing: missing is unobserved, never
zero. Validate finite nonnegative values and retain their provenance limits.
Measure preparation, worker execution, primary review and rework separately;
do not let timing observations alter quality gates or authorize work.

The target policy may optimize for latency, context volume, or measured cost,
but should keep those goals separate. Record:

- why delegation was expected to help
- packet preparation and review overhead when measured
- model or role actually used, or that it could not be verified
- validation/rework outcome
- aggregate worker context and raw-result words
- accepted-summary words actually ingested by the primary
- whether hierarchical compaction avoided loading descendant raw outputs
- observed latency or cost only when comparable evidence exists

Do not claim percentage savings from model labels or parallelism alone.

## Rejection Criteria

Reject or revise delegation that:

- delegates the primary assistant's immediate blocking action without a clear
  wall-clock benefit
- assigns overlapping writes or one unresolved invariant to parallel agents
- lets a delegate choose its own permissions, approval scope, or project facts
- hard-codes an unverified vendor model as a portable requirement
- treats a fast model as appropriate for architecture, security, or semantic
  decisions because it is available
- omits a fallback for unavailable or failed subagents
- accepts delegated output without primary review and final convergence
- claims cost or quality improvement without measured evidence

`approval-records.md` permits exact non-authorizing reviewed shared-workspace
notices; capability stays `shared-workspace`, disjoint-write/concurrency checks
mandatory. Reviews/packets cannot prove native filesystem isolation;
unknown capabilities stay unknown.
