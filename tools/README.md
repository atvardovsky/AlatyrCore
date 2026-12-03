# Alatyr Core Tools

## Explicit Historical Maintenance

`validate-target`/`verify-upgrade`/`finalize-support` accept
`--reviewed-warning-dispositions <target-relative-index.json>` for full/full only.
Exact config `reviewed_warning_dispositions`: partial checks preserve behavior,
disclose nonapplication; CLI rejects partial modes.
Mandatory reporting/retention/move boundaries: [canonical owner](../framework/approval-records.md#exact-historical-storage-and-reviewed-notices);
[review schema](../schemas/reviewed-warning-dispositions.schema.json).

## Optional Code And Knowledge Evidence

Project constraints permitting, narrow code questions need only host search/direct
reads, not Alatyr commands. Optional bounded selection:

```sh
python3 tools/alatyr.py project-lookup --target /path/to/target-repo --question "What does this function do?" --source src/app/service.py --start-line 10 --end-line 30
python3 tools/alatyr.py project-lookup --target /path/to/target-repo --question "Why is this boundary required?" --purpose project-intent --fact-type "architecture decision"
```

Examples are illustrative. `observed-code`: explicit sources only.
`project-intent`/`change-impact`: one exact registry fact/canonical owner files,
existing owner/impact review required. Directory/glob owners need explicit bounded
selection; decision-owner names are not paths. Deferred mapping/accepted
authority/unknown freshness stay independent; no silent adapter repairs.

Optional `--architecture-item ID` checks one derived item's existing source-review
bindings; current digests are not semantic approval. `--navigation-report PATH`
accepts normalized captured evidence from available host tools, installing/launching
no LSP/plugin/command/service. Report shape; `query` must match the exact question:

```json
{"schema_version":1,"report_kind":"code-navigation-evidence","query":"Who references this symbol?","backend":"actual-host-tool","match_kind":"symbol-reference","coverage":"selected-files","source_bindings":[{"path":"src/app/service.py","sha256":"<actual lowercase SHA-256>"}],"matches":[{"path":"src/app/service.py","line":12}],"limitations":[]}
```

Textual candidates use `text-match`; symbol references stay tool-reported,
not independently resolved. Matches require current hashes/real locations within
explicit sources; no matches cannot prove absent callers. Other providers may
normalize existing native results to this passive boundary; unsupported tools
fall back to ordinary reads.

The installed delegate exposes the same canonical implementation:

```sh
python .ai/assistant/tools/alatyr_delegate.py project-lookup --target . --framework-source /path/to/AlatyrCore -- --question "What does this function do?" --source src/app/service.py
```

Limits: 8 selected/owner files, 200 question words/2000 characters, 24 KiB and
4000 words of selected content, 64 KiB final serialized report, and the shared
evidence-reader ceilings below. Ranges require one source and include both
endpoints. Whole-file hashes bind excerpts; bounds fail rather than truncate.
Navigation has at most 8 source bindings, 128 unique locations and 8 bounded
limitations. JSON duplicate members and single-option duplicates are rejected.
Output is stdout only. `ready-for-inspection` and `expansion-required` are routing
states, not answers, correctness, action authorization or target acceptance.
Measurements describe selected unique inputs/content, not total physical I/O,
host context, delivered tokens, latency or billing.
These helper ceilings never override lower target/worker budgets or mandatory
constraints. Its output is not a canonical ready context-plan packet.

These source helpers inspect a target without installing or changing its
adapter. They add no bootstrap files, hooks, packages or graph database.
Paths below are examples, not facts about this repository.

```sh
python3 tools/alatyr.py code-relationships --target /path/to/target-repo --source src/app/service.py --source src/app/rules.py --source-root src
python3 tools/alatyr.py project-understanding --target /path/to/target-repo
python3 tools/alatyr.py project-understanding --target /path/to/target-repo --report /path/to/captured-result.json
```

Use `python` on Windows. Both commands write JSON to stdout only.
`code-relationships` requires an existing consistency map, uses its canonical
loader/traversal and compares explicit Python files with code bindings. Dotted
symbol selectors name local function/class definitions, such as `Service.run`.
Choose the actual Python import root with `--source-root`; ordinary files and
package `__init__.py` files must have distinct import identities. External,
unselected and unresolved imports remain visible; runtime dispatch, dynamic
imports, re-export semantics and non-Python source are not resolved. Matching
imports do not establish current architecture review. Review hints are not
publishable candidate records: use the existing provenance and owner process.
An accepted dependency without an import is not reported as disproven.
Exit 1 means review findings or blocked input, not an automatic architecture
violation. Exit 0 covers selected bindings only, never final target acceptance.

Limits: 128 explicit source files, 512 map nodes, 100,000 AST nodes per file,
4,096 result rows and 1 MiB serialized report. Shared evidence reads allow at
most 256 unique regular files, 1 MiB per file and 8 MiB total, including graph
inputs. All selected bytes are rechecked before delivery. Overflows fail rather
than truncate; split the review without dropping required owner context.

`project-understanding` prepares six provider-neutral questions without
launching an agent. Run them in a fresh target-only session through the existing
conformance executor/manual-import lifecycle; retain actual client, exposure
and isolation evidence. The result shape binds the scenario, all exposed files
and per-answer sources by SHA-256. The checker rejects missing questions, stale
or missing sources, uncited accepted claims and incomplete contradiction pairs.
Unknown answers need reasons. It checks at most 128 bindings per source list,
within the shared evidence ceilings. A successful result is explicitly
`structurally-valid-review-required`: assess meaning against a separately held
target-specific oracle. It does not verify hidden context, agent provenance,
semantic truth or billing/token benefit. No paid model call is automatic.

Use `--scenario project-lookup` to prepare/check the six narrow-question,
authority, stale/deferred-coverage, contradiction, caller-coverage and
authorization-transition cases. The default six-question scenario is unchanged.
Each scenario has a distinct content hash; evidence from one cannot validate the
other. Qualify actual answers in the existing conformance lifecycle against a
separately retained oracle. Synthetic result-shape tests are not agent runs.

Canonical boundaries: [architecture](../framework/architecture-knowledge.md#knowledge-states)
and [support relationships](../framework/support-information.md#relationship-discovery).

## Optimization Maintenance

Plan source-generated updates with `python3 tools/alatyr.py refresh-source`.
Use `--check` for read-only freshness validation or `--write` for an explicit
source refresh. Installed projects and golden evidence are outside this helper.
Refresh reuses canonical checks only within one call. The default key binds the
complete source snapshot; audited rules/findings stages use exact-renderer-bound
input/output and inventory keys with a full-snapshot fallback. Every executed
checker retains full byte/mode and Git-control observations. Private Git refs,
HEAD, config and index prevent ordinary child Git writes from reaching caller
metadata; this is not an operating-system sandbox. New, deleted or modified
inputs invalidate affected reuse. No persistent decision cache or reduced final
acceptance is introduced.
Only verified exact-output checks may skip rendering. Entry/bootstrap
provenance remains on the canonical generator path; output changes switch
back to full repair outside the two audited input contracts.

Source agents start at `tools/source-context/index.json` and one linked profile,
not the full machine router. Check or regenerate these derived files with
`python3 tools/alatyr.py render-source-context --check` or `--write`.
Word/character limits and reserves are unchanged; four profile file-count
ceilings account for the additional bounded descriptor.

For material source work, use [source self-application](../docs/source-self-application.md).
`python3 tools/alatyr.py source-adoption status` separates capability applicability
from exercise evidence. `source-adoption reconcile` previews minimal ignored
projections; `--write` applies them, and `--approve-policy-update` explicitly
reconciles previously managed policy. Existing user instructions are preserved.
`source-adoption knowledge --query "parser parity"` resolves selected source
owners; `source-adoption bridge --surface claude` previews a source entry point.
The existing `publish-task` and `lifecycle-checkpoint` commands accept an explicit
`--source-contour` lane restricted to the running source root. Lifecycle `bind`
also accepts source-only `--diff-ref` and repeated `--approval-record` arguments.
These are procedural aids, not native tool interception or authenticated approval.

Use `python3 tools/alatyr.py plan-work --source-profile framework-rule --context-selector rule_ids=ALATYR-CONTEXT-001 --compact`
for a bounded agent view. Selectors name exact JSON record IDs or unique
Markdown heading slugs. Unknown/ambiguous selectors require expansion; required
owners and changed whole files are never replaced by excerpts. Detailed and
compact views share readiness, check selection and authorization boundaries.
Omit `--compact` for the full machine receipt. This reduces presentation, not
the planner's validation work. A full check profile does not by itself require
large-task orchestration for a narrow docs/tool task; real boundaries still do.

Add `--impact` for an advisory join of existing capabilities, contracts, companion
review groups and checks (at most 128 changed paths; decompose larger views).
Unknown relationships remain explicit. See [source change management](../docs/source-optimization/source-management.md).
Source manifest `derive_trigger_paths` removes repeated input lists without
changing dependency-trigger modes. Architecture checks ratchet exact static
cycle exceptions and validate registered entrypoint signatures; neither is a
semantic or runtime-correctness proof.

`context-plan --overlay-phase large-or-resumable:resume --phase-instance PATH`
selects retained current task evidence instead of a blank creation template.
For dispatch add `--overlay-phase delegated-execution:dispatch --worker-role ID`.
Instances must be indexed, selected target paths. The role catalog is a freshness
input; only the selected enabled role prompt is delivered. Other phases are
`large-or-resumable:create` and delegated `planning`/`convergence`.
Omitting selectors retains the prior route. Canonical owners and all budgets
remain enforced. These flags neither dispatch workers nor grant authority.

For architecture context, `context-plan` accepts `--architecture-mode inventory`,
`explain`, `discuss`, `compare`, `review`, or `document` with
`--operation architecture-assistance`. Omission keeps the conservative mode union.

`prepare-worker-result` accepts `--packet`, `--event`, `--context`, `--raw`,
`--summary`, and `--output-dir`. Without `--write` it previews a measured draft;
with `--write` it creates a new evidence directory without overwriting one.
The provider-neutral event has `schema_version: 1`,
`event_kind: worker-result-received`, `backend_kind`, `worker_id`, `packet_id`,
and `base_revision`, copied from actual runtime observations. This is not an
automatic provider hook or proof of dispatch. Drafts remain `requires-review`,
with no accepted obligations; the normal execution-tree gate remains required.

Context reports distinguish bootstrap-only `first_use` from `operational_entry`.
Scenario `end_to_end` includes presence and explicitly activated conditional
files, but excludes unobserved runtime output and hidden provider context.

Unit-test timing feedback records suite execution, excluding discovery/import
time. Partial duration hints use a selected-path duration fallback, not file bytes.
Hints affect scheduling only and never reduce selected tests or checks.
Duplicate nested observations invalidate only their ambiguous module hints;
unrelated current measurements remain usable.

These helpers belong to the AlatyrCore source repository.
They are not portable framework requirements for target projects.

## Lifecycle Delivery

`lifecycle-checkpoint` provides bounded event, status and reviewed-bind operations
for a target policy. Fresh installs default to enabled procedural/observe;
updates retain existing choices and absence. It writes only ignored session state,
never executes project work and grants no authority. The installed delegate
forwards this operation to the selected source. See the
[adoption and provider guide](../docs/assistant-lifecycle-hooks.md) for exact
event mappings, trust review, cancellation, fallback and evidence limits.

`setup-plan --installation-kind new|update` is read-only, needs no stdin and
never installs callbacks. For approved project-local native setup, select an
exact `--provider`, then supply `--native-setup-approved --client-version VALUE
--config-path PATH`. It proposes canonical event argv without granting approval
or promoting unverified native evidence. Existing policy bytes are preserved.

`bind --completion-only` reviews closed-task evidence without reopening execution.
Its consistency result is not canonical acceptance or live-runtime readiness.

Optional schema-3 `terminal_control` uses the same review with canonical terminal
run receipts, source-bound candidate/environment inputs and original action
digest. Running, failed, stale or foreign prerequisites block matched external
actions, not inspection. See [terminal prerequisites](../docs/assistant-lifecycle-hooks.md#terminal-prerequisites).

`lifecycle-checkpoint --target <target> guard-status` reports actual policy state;
doctor/status also expose `guard_activation`. These distinguish disabled and
procedural/observe delivery from configured checkpoints, never prove interception.

Opt-in `lifecycle-checkpoint --target <target> run-validation -- <exact argv>`
reads the usual session/action JSON from stdin. The action must select adopted
delivery controls and `validation.execution_evidence`, a current authored or
discovered test-execution record. Retain its policy, selected input and request
bindings in the session baseline. The selected command's canonical `argv` must
match exactly; no implicit shell, appended filters or default suite is chosen.
Permission/timing, freshness and retry-budget failures prevent child launch.
Declared network, shared/external environments, installs and service startup are
rejected; use their separately authorized project-owned routes instead.
Child output goes to stderr; stdout is a gate/result JSON, not test acceptance.
Target runners keep cleanup. [Opt-in validation lanes](../docs/validation-lanes.md)
share attempt budgets and discover exact cases before setup.
Completion prerequisites may select `phase: complete` with empty effects to
require a target-owned original-outcome gate in addition to native closure.
Harness prerequisites may select `phase: validation` plus an exact
`validation_command_id` and empty effects, using the same passed proof/receipt
bindings before the registered child starts. This does not authorize setup.
Setup plans expose `enforcement_status`, including existing/proposed/absent
policy origin; none establishes native interception or changes opt-outs.

`review --request-brief <path>` checks bounded action JSON from stdin without
writes or hook adoption. `bind --request-brief <path>` retains the same brief in
the reviewed context; optional `request_guard` adoption prevents silent omission.
See the guide's [request contract](../docs/assistant-lifecycle-hooks.md#request-bound-review)
for exact fields, native file-tool matching, failure semantics and limits.
Separate evidence readiness and whole-request progress remain visible even for
partial answers; declaration consistency is not completion or fresh evidence.
Conditional [delivery efficiency](../framework/test-execution-selection.md#delivery-efficiency)
uses the same command and history. Schema-2 receipts bind retained run windows
and outputs; `delivery_review` requests reassessment without skipping acceptance
or claiming current test execution. No new service or automatic result cache.

## External Case Identity Audit

For external project reviews, follow the source
[pseudonym policy](../docs/external-case-pseudonyms.md). Keep the private map and
raw evidence outside AlatyrCore. Before retaining reports or publishing work,
run `python3 tools/audit_external_case_identity.py --private-map /private/path/project-pseudonyms.json`.
Use `--history-only --repo /private/path/source-history.git` for an external
mirror, or `--worktree-only` for a current-file check. Use `python` on Windows.
Exit `0` means no registered literal identity was found within the declared
scope, `1` means findings, and `2` means incomplete inspection. The helper does
not rewrite, commit, push, fetch, anonymize arbitrary PII, or grant approval.
The documented exclusions and unknown/unregistered identities remain a manual
privacy-review obligation. Synthetic tests do not certify a private mapping.

## Reliable Support Authoring

Historical package snapshots can opt into the exact-commit binding described
in [repository provenance](../framework/change-packages.md#repository-provenance).
This verifies retained bytes, not current completion; do not add the optional
field to active package templates. Task closure accepts literal bracket route
names, including committed deletions proven by base/result metadata. Exact-path,
result-drift and target-containment checks still apply.

`validate-adapter --framework-source <source>` compares a recorded
full Git ID in `framework.source_commit` against locally available history, even when the
tooling checkout has advanced or has uncommitted framework edits. Tooling,
installed baseline and upgrade candidate are separate identities. Explicit
invalid/unavailable pins fail closed without fetching or switching branches.
Legacy unpinned comparison is labeled as checkout comparison only.
`assess-upgrade` explicitly selects `--framework-source-role candidate` for its
comparison; candidate evidence cannot establish installed acceptance. Historical
schema/template comparison prefers the exact installed pin over version history.

`publish-task` previews one active model, derived projection and index binding.

See [Worktree Collaboration Helpers](../docs/collaboration-worktrees.md) for
worktree prerequisites, reviewed handoffs, exact restoration, publication
acknowledgements and per-host build planning. These helpers add no bootstrap
context, permission or acceptance. `worktree-preflight` normally skips inventory
on blockers, retaining selected task diagnostics where the worktree route is
known. Use the source CLI's `--full-inventory` for all task diagnostics.
`restore-task` writes ignored bytes only with `--write`.
When `branch_policy.alatyr_development_branch` is configured, the preflight also
reports `WORKTREE_ROUTING_REQUIRED`, `WORKTREE_PATH_MISSING`,
`WORKTREE_PATH_INVALID` or `WORKTREE_CANONICAL_UNAVAILABLE` for a detached,
stale, reused or missing development worktree. `--allow-detached` is
inspection-only for release/tag checkouts and does not make them
adapter-acceptance worktrees.
It reads a separate ignored draft, validates the canonical schema and header,
and keeps unresolved proof and pending reviews unchanged. New tasks also need
an explicit `--registration` draft matching the active-task index entry shape.
Add `--write` only for authorized local metadata changes with matching source
versions. Closed/shared models, stale source bindings and unsafe paths fail;
other tasks and peer edits are preserved. It does not commit, push, close a task,
or grant acceptance. Multi-file writes are cooperative transactions, not a
filesystem-wide atomic snapshot.
Active checkpoints may leave standing support projections pending; converge them
with the existing finalizer before adapter acceptance, not at every checkpoint.

For explicitly reviewed retention of an existing active task, use
`publish-task --target <repo> --task-id <id> --retain-existing
--retention-review <source>` (preview first; `--write` is separate). This mode
does not accept a draft or registration, rewrite runtime models/projections,
or change task status. It retains their exact bytes, including preexisting
shared task bindings, and copies only consumed ignored analysis artifacts into
the task/model-digest namespace with a hash-bound `artifact_manifest`.
The manifest keeps original logical input paths and hashes; every copy and
extant original must match. Mappings are private to that archived nonselected
model. Selected work still requires original runtime artifacts and rehydration;
closed/package witnesses gain no alias fallback. The same artifact/aggregate
byte limits, explicit privacy review and conflict-preserving transaction apply.
No retention action grants authority, closure, commit/push or task acceptance.

```sh
python3 tools/alatyr.py publish-task --target /path/to/target-repo --task-id TASK_ID --draft .ai/.runtime/drafts/task.json
```

The framework-upgrade profile references `adapter-health` for inspection and
`current-change` for completion through `validation_entrypoints`. Context plans
return digest-bound command prefixes without executing them; final commands
still need their current revision, approval, package and task bindings.
Local checker strings are supplemental, not evidence of canonical completion.

`context-plan` discovers index metadata before measuring selected leaves;
it still verifies all child-index digests. Local projection drift reports its
repair branch instead of requiring an upgrade. Budget failures return no packet
and may include advisory owner-preserving decomposition. `--fact-id` selects
consistency-map node IDs, not finding IDs from a task report.
Both context and support-impact plans can deliver selected, digest-bound
[reviewed warnings](../framework/consistency-model.md#drift-and-staleness).

## Worker Context Preparation

`plan-worker-model` is a read-only declared-option selector, also exposed by
the installed delegate. Start from the
[selection template](../templates/target/.ai/assistant/templates/worker-model-selection.json)
and follow the [canonical contract](../framework/subagent-delegation.md#economical-model-selection).
Ranks include model and reasoning effort, not model branding. Bind the result
to the worker packet/capability and retain actual-use evidence separately.

```sh
python3 tools/alatyr.py plan-worker-model --target /path/to/target-repo --record .ai/.runtime/worker-choice.json
```

`review-qualification` produces a bounded selected-case projection from existing
delivery receipts and normalized outcomes; it does not run tests or grant
acceptance. Use the
[review template](../templates/target/.ai/assistant/templates/qualification-review.json).
Exit zero means review generated, not a fresh passing matrix. Retained passed
cases, uncovered/fresh-missing cases and failed runs remain distinct.

```sh
python3 tools/alatyr.py review-qualification --target /path/to/target-repo --manifest .ai/.runtime/qualification-review.json
```

### Parent-Scoped Communication

The optional execution-tree `communication` section is specified by
[delegation](../framework/subagent-delegation.md#parent-scoped-communication)
and its existing [schema](../schemas/alatyr-delegation-execution-tree.schema.json).
It is current coordination data, not canonical project knowledge or a second
progress registry. No channel is created automatically. A primary coordinator
may initialize the optional section in its existing ignored ledger only with
current runtime-write authorization. Retain the session UUID, a fresh tree UUID,
generation and snapshot hash independently; never adopt incoming identity as proof.

Use the canonical tool checkout, replacing the illustrative target/ledger and
uppercase binding values with actual retained values:

```sh
python3 tools/alatyr.py worker-communication --target /path/to/target-repo identity
python3 tools/alatyr.py worker-communication --target /path/to/target-repo inspect --tree runtime/tree.json --session-uid SESSION_UUID --tree-uid TREE_UUID --parent-node PARENT_ID --participant-node WORKER_ID --expected-generation 1 --expected-sha256 SNAPSHOT_SHA256
python3 tools/alatyr.py worker-communication --target /path/to/target-repo publish --tree runtime/tree.json --session-uid SESSION_UUID --tree-uid TREE_UUID --parent-node ROOT_ID --participant-node ROOT_ID --expected-generation 1 --expected-sha256 SNAPSHOT_SHA256 --candidate runtime/candidate.json --write
```

On Windows use `python` with the same arguments. `identity` reports local
repository/worktree hashes, not session authentication. Inspection requires
the exact current ledger digest and generation. It emits only addressed updates
and direct-child status, verifies selected literal source hashes, refuses a
complete serialized view above 32 KiB, and grants no execution or acceptance.
Unique source hydration is limited to 8 MiB per verification pass. Publication
checks all prospective recipient outputs, including the final snapshot hash.
Its identity-only current-state preflight allows explicit repair of stale
sources or an oversized old view; it never repairs malformed identity or
terminal state. Self-bindings to the mutable ledger are rejected.
Unrelated groups' source contents are not opened. Freeze delivered views through
normal worker-context preparation so cumulative context limits still apply.

Publication requires primary-coordinator identity, an ignored ledger, an unchanged
snapshot and a candidate advancing exactly one generation. Only communication
may change; node progress, scope, permissions and evidence stay with their owners.
Terminal channels/primaries reject late updates. Writes use cooperative locking
and atomic replacement; unrelated writers are not controlled. No network call,
worker launch, timer, shared inbox or automatic notification is provided. Use
verified native transport or checkpoint/re-dispatch; do not claim receipt merely
because a snapshot was published. Runtime views are not project knowledge.

With `--compact` or `--metrics`, `prepare-worker-result` writes `handoff.json` with measured
artifact references, canonical result identity and incomplete candidate node
bookkeeping. Use `--compact` for this view instead of loading the full draft.
Primary-owned parent, scope, capability, budget and acceptance bindings remain
unfilled; the handoff is not an execution tree or accepted result. Existing
full-result output remains the default.

Optional `--metrics <observations.json>` accepts explicit
`packet_preparation_seconds`, `worker_seconds`, `primary_review_seconds`, and
integer `rework_count`. Values must be finite and nonnegative, at most
1,000,000,000. Missing measurements remain absent, not zero. These advisory
observations do not affect result hashing, scope, budgets or acceptance.

Prepare the actual visible prompt and bootstrap in explicit UTF-8 artifacts.
Use the reviewed source worker packet; no provider configuration is inferred.

```sh
python3 tools/alatyr.py prepare-worker-context --packet tmp/worker-packet.json --prompt tmp/worker-prompt.txt --bootstrap tmp/visible-bootstrap.txt --output-dir tmp/worker-context --write
```

Without `--write`, this previews measurements only. The new output directory
contains `context.txt` and `preflight.json`. Deliver the frozen context, not an
unbounded repository-discovery request. Set `--max-context-words` to a reviewed
per-worker allocation inside the canonical ceiling, and pass each other allocated
worker's actual artifact using repeatable `--other-context`. This measures
selected siblings; the primary and final execution-tree gate still own complete
worker inventory and aggregate accounting.
Sibling artifacts are snapshots, not locks; serialize expansion decisions against
the latest artifacts before delivery.

Optional `--admission`, `--allocation-id` and `--admission-sha256` bind the
current admission projection and reviewed plan; supply all three together.
Preparation rejects non-admitted/planned work, excess parallelism, source write
allocations and changed inputs. Expansion preserves original provenance and the
same allocation while allowing RUNNING continuation; see the
[exact contract](../docs/workflow-efficiency.md#parallel-admission).
Recheck actual peers and authorization before dispatch; preparation launches nothing.

For incremental delivery, use `--previous <bundle-dir>` and repeatable
`--expand <exact-declared-conditional-path>`, with a new output directory. Do not
resupply the prompt/bootstrap, drop sibling reservations, increase the allocation,
or silently replace stale source input. Insufficient context returns to the
primary or stops; it never justifies guessing. Native hidden context and client
hard limits remain unverified unless separately observed.

Pass `--context-preflight <bundle-dir>/preflight.json` to
`prepare-worker-result` to require the observed visible-context artifact to retain
the frozen payload and stay within its worker/aggregate allocation. Existing raw
and summary limits still apply. Both tools produce evidence for review, never
proof of provider provenance, dispatch, semantic correctness, or acceptance.
Every resolved word allocation also imposes a character ceiling of 12 times
that limit, including initial delivery, siblings, expansions, raw results,
summaries and recursive branches. Both evidence tiers use the same resolver;
this dense-text bound is not a provider-token or billing estimate. Stable
instructions, bootstrap and selected sources precede variable packet/task data.

## Task Acceptance And Shared Resources

For the complete core-only sequence, see the conditional
[repair and finalization walkthrough](../docs/core-repair-workflow.md).

Optional incident `repair_review` belongs to the canonical testing
policy, not a second project policy. Enabled incident tasks retain required
`repair-evidence-review` obligations and select task/path records from
`repair-review.json`. Current-task validation reuses canonical execution
records, policy/input hashes, original-case and model-hypothesis bindings.
Unknown fixture boundaries and missing full end-to-end commands block incident
completion. Classifications and references are not automatic causal proof.
Schema 1 remains supported. Explicit schema-2 adoption uses
`repair-qualification.json`, policy-owned non-root JSON pointers, expected
scalars and run-bound observations. Digest-bound JSON result artifacts are
bounded to 128 KiB; missing/duplicate/non-finite values cannot qualify. Separate
diagnostic, qualified repair and acceptance; a faithful failing diagnostic can
qualify work but cannot satisfy final acceptance. Optional median performance
comparisons require target-selected units, conditions, samples and budgets;
captured baselines are measurement-only. No automatic enablement, extra routine
bootstrap or historical log scan is introduced. Canonical field meanings remain
in [Incident Repair Review](../framework/test-first-development.md#incident-repair-review).

`python3 tools/alatyr.py doctor --target /path/to/project --incident-frontier --json`
adds a bounded header-derived navigation view. It retains every active ancestor
and declared failed gate, never retires tasks or narrows canonical validation.
Default status/doctor does not read this additional view.
Its `task_references` link the bound canonical model, completion evidence and
owners instead of creating another mutable status record. These header links
are not freshness-validated conclusions; inspect selected evidence before
acting. Component progress, incident closure and runtime readiness stay distinct.

For one registered task, use
`python3 tools/alatyr.py doctor --target /path/to/project --current-task TASK-ID --json`.
The optional view resolves its digest-bound model/closure, not old narrative logs,
and reuses canonical repair checks, selecting the named active task if needed.
It separates recorded delivery, provisional finalization, installed/adopted
controls and exercised evidence. An optional schema-7 `execution_dependencies`
mapping yields declared ready/blocked/waiting obligations, never authority or
accepted proof. Default health loads no extra task view. An unknown task is an
explicit selection error; no selector is converted into a filesystem path.
The installed delegate supports `doctor --current-task TASK-ID` too.
Its status/doctor routes produce text; `--json` belongs to the source helper.
Before heavy execution on a registered task, the source helper can inspect
prerequisites without requiring task closure:
`python3 tools/alatyr.py doctor --target /path/to/project --initialization --current-task TASK-ID --json`.
Select current-operation approvals/packages with repeatable `--approval-record`
and `--change-package`; `--historical-evidence-index` preserves reviewed legacy
evidence rules. This checks task bindings, approval metadata/hashes and package
evidence, not the actual authorized diff or all adapter acceptance gates.
Run at initialization or after prerequisite changes, not before every command.
These flags belong to the source helper, not the installed delegate.
Its architecture view preserves fact-OR-whole-owner routing, explains matches,
and groups shared stale inputs without waiving any required item review.
Health output reports dirty/detached/tracking orientation from the existing local
Git snapshot. It never fetches, switches branches or selects checkout authority;
tracking may be stale until an authorized fetch. No automatic repair occurs.
Selected incident preflight distinguishes policy-free core
work from a retained requirement lacking valid current policy. The latter
routes to target-owner history review, never automatic removal or enablement;
see [core repair recovery](../docs/core-repair-workflow.md#mistaken-reserved-id-capture).
When `analysis_evidence` is present, this view also returns digest-bound
next-action advice from the same dependency graph. Unknown costs remain unknown;
advice neither verifies observations nor authorizes a probe. Current publication
and target validation verify selected artifact hashes and retain pending duties.
Canonical meanings: [evidence-guided analysis](../framework/task-decomposition.md#evidence-guided-analysis).

Selected-task output also derives a bounded `execution_focus`: task/model
binding, objective, scope, unresolved duties, re-anchor signals and a proposed
probe with its completion condition. `candidates` contains declared-ready probes;
`retained_candidates` preserves blocked, waiting or dependency-unconfigured work.
Stale artifacts clear ready claims as well as advice. Unknown dependency mapping
is not an adoption requirement. A focus exceeding 8,192 canonical bytes or 800
structured words becomes `reference-required` with no action; use its model and
active-projection references instead of treating a partial view as sufficient.
Closed tasks propose no active action. Default health/bootstrap reads are unchanged.
The view performs no new source reads, host interception, intent verification or
execution; recheck current authorization and selected bindings before mutation.

`context-plan --knowledge-request .ai/.runtime/knowledge-query.json` explicitly
searches named registered knowledge shards. A request has `schema_version: 1`,
`stage: initial` or `refined`, `shard_ids`, `selectors` and `limit`. For example:

```json
{"schema_version": 1, "stage": "initial", "shard_ids": ["example-area"], "selectors": {"project_areas": ["example-area"]}, "limit": 3}
```

These are illustrative selector IDs, not repository facts. Use target-registered
IDs. Unsearched shards, unresolved freshness triggers and actual use stay
explicit. Applicable constraint overflow and contradictions block; selected
owners and delivered results consume the ordinary context budget. No request
means no additional scan. See [query rules](../framework/project-knowledge.md#explicit-planner-queries).
Recurring incidents include a bounded pre-repair view of the original input,
expected outcome, latest failed gate and adopted repair controls. Missing
controls prompt an explicit adoption decision, not automatic enablement.
Health distinguishes producer versions from the installed baseline; a newer
tool comparison does not prove corruption of the older installation. Compact
output groups repeated diagnostics without dropping raw JSON findings.
For an explicitly selected active handoff, `doctor --current-task TASK_ID`
also checks local runtime model/projection bindings through the canonical task
evidence resolver. `current_task.runtime_readiness` distinguishes missing runtime
from conflicting or invalid evidence while retaining any valid recorded
disposition. Recovery prerequisites name each artifact and exact digest; inspect
`restore-task` before a separately authorized write. This is not task closure,
execution permission or acceptance. Unselected foreign handoffs need no local
runtime, and ordinary health does not expand selected-task diagnostics.
`doctor --work-overview` explicitly adds separate analysis-task and team-index
headers; session presence remains a separate observation. Empty or stale team
claims are not evidence that no work is active. Default health loads neither
these indexes nor task history.
For profile-only backlog/reference discussion, `context-plan --document-warnings`
adds an explicit bounded lookup for the final selected documents without claiming
changed facts. Ordinary planning does not perform this additional graph lookup.

`cooperation-preflight --target <repo> --scope path:src --command <test-id>`
combines prospective session overlap and canonical test-resource planning
without registering sessions, writing files, or executing commands. Omit
`--command` when no target test policy is involved; source maintainers add
`--source-contour`. At most eight combined scope references are accepted; widen
scope explicitly rather than dropping resources. Derived whole-resource
`presence_scope_refs` intentionally ignore namespace separation. Report these
same identities in own presence while shared resources are in use.
The report is advisory; disabled, stale, unknown or omitted peers cannot
establish clear concurrency. Separate clones and unreported sessions remain
outside its observation boundary.
Add `--require-clear` for exit 0 only on `no-reported-conflict`, exit 1 on a
reported conflict or uncertainty, and exit 2 on invalid/unavailable inputs.
The default remains advisory. Neither mode reserves resources or grants
execution authority.

Optional `--admission <target-relative-json>` adds a bounded view of the existing
primary-owned plan. Schema 1 is unchanged; opt-in schema 2 adds source-bound
[Rolling Delivery](../docs/workflow-efficiency.md#optional-rolling-delivery)
coordination, frozen candidate inputs and coordinator-owned final barriers.
Neither format dispatches work or grants acceptance. Follow that contract for
exact fields, limits, freshness and worker continuation.
It proposes compatible ready tasks, holds unaccepted
dependencies and retries, and suppresses proposals on peer conflict/uncertainty.
It does not execute work or verify semantic correspondence to the plan.
See [workflow optimization](../docs/workflow-efficiency.md) for its exact input
contract, freshness, remaining policy budgets and coordinator duties.

That reference also defines early package-input/scope checks and candidate-freeze
peer reconciliation. Reviewed historical losses use the
[historical-task contract](../docs/historical-task-loss.md), not fabricated
restored models or completed tasks. Tooling health reports actual producer
revision and selected reader support separately from declared version labels.

For final task closure, add `--task-id TASK_ID`, `--task-class standard-task`,
and `--require-task-acceptance` to `finalize-support` or `verify-upgrade` (choose the
actual independent task class). Both forward optional repeatable
`--problem-model` selections. `validate-current` on the installed delegate
forwards the same bindings. A generic adapter check remains useful, but its
`task_acceptance.state: not-requested` is not completion evidence.

`archive-task-evidence --target <repo> --task-id <id> --retention-review <source>`
previews frozen closed-task model and projection witnesses. Add `--write` only
after retention/privacy review; use `--migration-staging` for an explicitly
authorized cross-version migration. It preserves original model hashes, updates
the closure/index bindings, and neither deletes runtime files nor sanitizes
secrets automatically. Missing history is a blocker, not permission to invent it.

`plan-test-resources --target <repo> --command <id> --command <other-id>`
reports conflicts in the target's execution-contract resources without running
commands. Identity/access, namespace isolation and observed write coordination
must come from the target; no universal database names or ports are supplied.
Its `selected_test_context` includes the selected canonical prerequisites,
configuration, effects, environment and proof boundary without executing tests.

At non-trivial completion, `suggest-knowledge --target <repo> --task-id <id>
--limit 3` selects relevant owner-bound proposals from the existing mechanism.
Repeat `--owner <file>` for explicit existing target owners. Omitted proposals
remain counted; this neither promotes knowledge nor claims complete discovery.

Execution contract 3 adds separately adopted exact selection and observed
timing controls; legacy version-2 evidence remains readable, not retroactively
qualified. See [Test Execution Selection](../framework/test-execution-selection.md)
for the bounded request, observation and artifact-pointer formats.
`plan-test-selection --target <repo> --command <id> --request request.json
--observations discovery.json` compares captured discovery with exact requested
files/cases without running discovery or tests. The registered validator uses
the same resolver against the actual hash-bound result artifact. Missing
requested identities cannot become successful focused evidence. Timing
qualification uses observed comparable windows and canonical resource
conflicts, not process exit or a receipt's completeness assertion.

Schema 4 also permits opt-in material source stability. After the target owner
adopts `source_stability: required` and exact `harness_inputs`, use
`test-input-state --target <repo> --command <id> --test-file tests/example.py`
before the authorized run. The target runner retains that JSON as UTF-8; repeat
with `--before before.json` after the run and embed its `observation` in the
hash-bound result artifact. No tests or writes are performed by this helper.
Exit 0 means captured/unchanged, 1 means changed, and 2 means unavailable.
See the [canonical control](../framework/test-execution-selection.md#source-stability)
for complete input/hash coverage, bounds and endpoint-observation limitations.

`publication-preflight --target <repo> --source-ref <full-commit-id>
--candidate-ref <full-commit-id> --path src --path config` compares explicit
required Git files/subtrees before publication. Include unchanged dependencies;
missing paths fail even when absent on both sides. Type, mode and subtree entry
identity are checked locally without fetching or publishing. Consume that exact
candidate commit or repeat the check. Selected-tree equality does not replace
exact-commit closure, approval, remote-observation or post-publication checks.

For branch promotion, include exact root files such as lockfiles and command
owners when they are part of the parity contract. Repeat `--absent-path` for
retired configuration or infrastructure paths that must not exist in the
candidate. These selectors do not infer the complete release surface.

Two optional checks require a clean checkout at the exact candidate commit:

- `--context-index .ai/project/context-index.json --context-path .ai/project/validation.md`
  checks the selected tracked leaf's catalog words and digest, with child-index
  validation. Repeat the leaf selector for affected owners. A fresh projection
  does not establish that prose or unstructured checker text is semantically correct.
- `--require-test-command <id>` requires passing, unskipped and unfiltered evidence for that
  canonical testing-policy command on the exact candidate, not one of its
  parents. Repeat for independently required commands. The existing testing
  contract validates registered records and artifact bindings; keep current
  evidence files and results ignored so they can bind to the final commit.
  The command is not run, and the record's original proof boundary still applies.

In `status` and `doctor`, a local point-keeper copy that differs from the selected
producer is advisory, not necessarily incorrect. Prefer the pinned source
checkout's `alatyr.py point-keeper --target <repo> status` when the local copy's
provenance or contract coverage is unclear. Neither route replaces local
acceptance or deployment authorization.

Finalization composes canonical renderers in-process under a local writer lock,
then invokes canonical validation. Rollback restores only known owned postimages
and reports conflicts without overwriting peer changes. The lock coordinates
participating local writers; it is not authorization or protection against
uncooperative filesystem races, external services, or arbitrary editors.

With a selected diff base, preflight scans changed adapter text for local paths
using the same detector as acceptance. Keep machine logs and local paths out of
committed reports. Recognized PNG, JPEG and PDF attachments under
`.ai/assistant/reports/` stay outside generated text catalogs; reference them
from a concise report and retain their digest in the owning evidence. The
text renderer still rejects malformed UTF-8 and the preview blocks on such
inputs. Dependency-order preview failures remain advisory.

Canonical-worktree checks distinguish branch identity from locally recorded
upstream freshness. For targets requiring an upstream comparison base, set
`branch_policy.require_canonical_upstream_base: true` in the target manifest.
Behind/diverged or unavailable upstream evidence then blocks acceptance on the
canonical branch; an ahead-only checkout is valid. This does not fetch.

To enforce behavioral parity during repair qualification, include the JSON
pointer of a decisive acceptance assertion among a metric's
`comparability_pointers`. The baseline and candidate must both observe the
policy's expected value on an accepted command, not simply have equal values.
For browser suites, review the spec against the real page and runtime contract
first; run the repaired batch using a target-owned isolated lane.

An execution-contract-4 harness with required source stability may supply
`{kind, harness_sha256, build, observed_build_id, resources}` at its existing
harness observation pointer. Use kind `alatyr-runtime-harness-v1`. The
`build` path/SHA-256 selects an ignored JSON receipt with
`{record_kind, repository_revision, build_id, inputs, artifact}`. Use kind
`target-qualified-build`, the execution revision, all material harness and
configuration input hashes, and a separate artifact manifest path/SHA-256.
The target runner reports the served build identity and claimed writable
service and port resources. Core checks bindings, not live process ownership
or completeness of a target's build manifest. Existing scalar harness
observations remain supported.

## Cross-Platform Entry Point

### Local Session Presence

`session-context` independently compares an active session's retained context
at request/resume, phase and pre-mutation checkpoints. It hashes canonical
bootstrap sources plus explicitly selected loaded files without a recursive
scan. Git roots also bind the local Git directory, branch and HEAD using bounded
read-only Git queries; non-Git roots make no Git calls. Control identity is in
the session fingerprint, while `content_fingerprint` supports separate reviewed
content reuse. Branch/HEAD drift invalidates continuation even with identical
selected bytes; legacy Git baselines need recapture. Default output is read-only;
`--output` explicitly writes
an evidence report. Capture is a baseline candidate, never proof of instruction
delivery or approval. Keep a prior baseline until changed owners and affected
plans, approvals, checks and workers have been reconciled.
Stdout stays compact; saved capture reports contain the per-file baseline.
Persistent capture publishes a new file atomically without replacing an existing
baseline. If the filesystem cannot publish with a hardlink, use the memory-only
fingerprint route instead; no persistent storage is required.

```sh
python3 tools/alatyr.py session-context --target /path/to/target-repo capture --context .ai/project/contour.md --output /path/to/session-context.json
python3 tools/alatyr.py session-context --target /path/to/target-repo check --baseline /path/to/session-context.json
```

Repeat `--context` for all still-applicable loaded files. Use `python` on Windows.
For session-memory baselines, use `check --expected sha256:DIGEST` with the same
paths. For this source repository add `--source-contour` before `capture/check`.
Limits: 256 inputs, 4 MiB per file, 16 MiB total, 128 KiB saved baseline. Inputs
are verified again before a result is emitted. Missing, escaping, unstable or
invalid evidence returns exit 2. Drift or nonaccepted installation returns 1;
matching accepted context or a candidate capture returns 0. A staged/degraded
installation blocks peer continuation even if the fingerprint matches. The
helper compares declared evidence; it does not run acceptance validation,
observe hidden client context, notify idle agents or lock concurrent writes.
See the [flow](../templates/target/.ai/assistant/flows/session-continuity.flow.md).

For a used ready target context plan, add `--context-plan` to `capture`. The
helper revalidates its selected knowledge and exact input bindings before
retaining them; it cannot acknowledge a stale or incomplete plan by hashing
new bytes. Repeat for at most eight plans. Checks using the saved baseline
compare the bounded read set without rerunning knowledge selection. Memory-only
`check --expected` repeats the plan argument and verifies the plan again.

```sh
python3 tools/alatyr.py session-context --target /path/to/target-repo capture --context-plan .ai/.runtime/context-plan.json --output /path/to/new-session-baseline.json
python3 tools/alatyr.py session-context --target /path/to/target-repo check --baseline /path/to/new-session-baseline.json
```

Plan-bound baselines use schema 2; ordinary schema-1 baselines remain supported.
Every imported file counts toward the same checkpoint caps. `checked_at` is a
UTC session observation outside the fingerprint. Expiry can require rehydration
with matching hashes. `knowledge.affected_ids`, `reroute_required`, `warning_ids`
and unverified triggers remain separate from content matching and authority.
Root/shard/query changes require bounded reselection even after an empty match.
No default query, global scan, canonical write or provider effectiveness claim
is introduced. See [knowledge freshness](../framework/project-knowledge.md#authority-and-freshness).
Explicit knowledge queries are bounded to 256 inputs and 16 MiB total: metadata
files at most 4 MiB, owner/source reads at most 1 MiB. Exceeding limits requires
decomposition, never silent omission.

`manage_session_presence.py` (facade command `session-presence`) reads the
target continuity policy. New accepted installs enable presence and narrow
own-entry housekeeping; explicit opt-outs and legacy absence are preserved.
Malformed explicit settings fail.
Status is read-only and creates no files. Registration, updates, and leaving
require `--write` plus accepted own-entry housekeeping or current-scope metadata
authorization. Explicit no-writes restrictions always take precedence.

```sh
python3 tools/alatyr.py session-presence --target /path/to/target-repo status
python3 tools/alatyr.py session-presence --target /path/to/target-repo register --write --task "Review API" --scope "path:src/api/" --activity reviewing
```

On Windows use `python` or the existing `.cmd`/PowerShell facade. A configured
installed delegate supports the same action arguments. The canonical parser
owns those arguments; the delegate forwards them without interpreting them.
Use the returned UUID and version for `update`/`leave`, never another session's
UID. A fork registers a fresh UID, optionally with `--parent-uid` for attribution.
Routine output is an eight-peer summary with omitted counts and overlap signals.
`status --session-uid <own-uuid>` excludes self and reports refresh due;
`status --full` or `detail --session-uid <peer-uuid>` exposes diagnosis.
Registration/update include a peer snapshot, avoiding a second routine call.
Multiple recent same-worktree entries activate coordination. Stale/future-dated
records preserve uncertainty; worktrees still share Git/build resources. A stale
same-worktree report includes bounded `coordination.recovery` entries with the
UID, expected version and task. Refresh or leave only as the owner; recovery
entries are advisory and never auto-delete records or grant takeover.
Cooperation preflight also checks those task labels against the active-task and
team work registries. Schema-2 team registries resolve their
`active_work_index` reference; an unreadable configured index is reported as
unavailable, not as task loss. Unregistered tasks appear in
`task_memory.lost_candidates` with `register-task-or-leave`; a missing active
index is `unavailable`, not a false loss.
Use `path:`, `area:`, and `resource:` references; unknown scope is not isolation.
Workers are represented by their coordinator. The explicit
[source route](../docs/source-session-presence.md) uses `--source-contour`;
target routing never selects source policy automatically.

One bounded `alatyr-session-presence/sessions.json` under Git's common directory
is shared across worktrees of a clone and is never committed. The stable OS
lock protects only metadata read/modify/save. There is no automatic pruning,
heartbeat, network service, history, task reservation, or build lock. Stale
entries indicate uncertainty, not dead processes. See the
[target flow](../templates/target/.ai/assistant/flows/session-presence.flow.md)
for limits, recovery, and the cooperative identity/security boundary.

### Facade Usage

`alatyr.py` exposes the stable optional source tools through one command
manifest. It does not turn Alatyr into a runtime service or replace the
assistant-led installation process. Each command reports its write scope in
help.

Immutable historical local-path literals may be registered separately through
`historical_local_path_bindings`. Each row requires exactly `path`, `sha256`,
`literals_base64` (a nonempty list of canonical Base64-encoded UTF-8 scanner
values), and `reason`. Only exact task-evidence descendants or digest-named
retained plans qualify; file bytes and each decoded complete literal must match.
Encoding is representation, not secrecy or authorization. It avoids adding a
current-config scan exemption. Plaintext local paths elsewhere in the config,
current files and lookalikes remain checked. Existing global allow patterns are
unchanged and are not populated from historical bindings.

Bindings fail closed on malformed/duplicate configuration or rows, missing,
changed, unsafe, symlinked, hardlinked, binary or oversized files, unmatched
literals and current/selected authority conflicts. Parsed config bytes are
SHA-bound to the same coherent validation context as history and authority
inventories; final input verification still detects mutation. At most64 rows,
64 literals per row,4MiB per file and16MiB of binding reads are allowed. No
historical outcome, approval, task acceptance or other validator check is waived.

Linux or macOS:

```sh
python3 tools/alatyr.py --help
python3 tools/alatyr.py plan-work --summary
python3 tools/alatyr.py plan-work --source-profile repository-audit --summary
python3 tools/alatyr.py validate-delegation-tree --target-root /path/to/target-repo --tree /path/to/execution-tree.json
python3 tools/alatyr.py context-plan --target /path/to/target-repo --profile code-local --operation logical-integrity-review
python3 tools/alatyr.py check-source-focused
python3 tools/alatyr.py compare-check-reports /tmp/base.json /tmp/candidate.json
python3 tools/alatyr.py inspect-target --target /path/to/target-repo --profile kernel
python3 tools/alatyr.py status --target /path/to/target-repo
python3 tools/alatyr.py doctor --target /path/to/target-repo
python3 tools/alatyr.py validate-adapter --target /path/to/target-repo
python3 tools/alatyr.py approval-check --target /path/to/target-repo --diff-ref HEAD~1 --approval-record .ai/assistant/approvals/approval.json
python3 tools/alatyr.py archive-approvals --target /path/to/target-repo
python3 tools/alatyr.py render-package-index --target /path/to/target-repo
python3 tools/alatyr.py finalize-support --target /path/to/target-repo
python3 tools/alatyr.py finalize-support --target /path/to/target-repo --summary
python3 tools/alatyr.py finalize-support --target /path/to/target-repo --write --summary --require-current-change --diff-ref HEAD~1 --approval-record /path/to/target-repo/.ai/assistant/approvals/approval.json --change-package /path/to/target-repo/.ai/assistant/change-packages/package.json
python3 tools/alatyr.py suggest-knowledge --target /path/to/target-repo
python3 tools/alatyr.py render-entry --target /path/to/target-repo
python3 tools/alatyr.py render-context --target /path/to/target-repo
python3 tools/alatyr.py render-context --target /path/to/target-repo --write
python3 tools/alatyr.py support-diff --target /path/to/target-repo
python3 tools/alatyr.py support-delta --target /path/to/target-repo --diff-ref HEAD~1
python3 tools/alatyr.py support-costs
python3 tools/alatyr.py support-costs --target /path/to/target-repo
python3 tools/alatyr.py impact --target /path/to/target-repo --diff-ref HEAD~1
python3 tools/alatyr.py generate-support --target /path/to/target-repo --check
python3 tools/alatyr.py assess-upgrade --target /path/to/target-repo --framework-source . --output-dir tmp/upgrade-assessment
python3 tools/alatyr.py verify-upgrade --target /path/to/target-repo --framework-source . --migration-diff tmp/upgrade-assessment/migration-report.md --output tmp/upgrade-verification.json --diff-ref PRE_UPDATE_COMMIT --approval-record /path/to/target-repo/.ai/assistant/approvals/upgrade-approval.json
python3 tools/alatyr.py inspect-extension --package /path/to/local-extension-checkout
python3 tools/alatyr.py inspect-extension --package /path/to/local-extension-checkout --target /path/to/target-repo
python3 tools/alatyr.py inspect-dependency-knowledge --source /path/to/local-package-export
python3 tools/alatyr.py clean-artifacts --older-than-days 7
python3 tools/alatyr.py clean-artifacts --older-than-days 7 --apply
python3 tools/alatyr.py runtime-store --target . put --write --kind validation --task TASK_ID --file tmp/validation.log --summary "85 checks passed"
python3 tools/alatyr.py runtime-store --target . index --task TASK_ID
python3 tools/alatyr.py runtime-store --target . get --digest sha256:... --max-bytes 4096
python3 tools/alatyr.py context-slice --target . list --path tools/validate_target_adapter.py
python3 tools/alatyr.py context-slice --target . read --path tools/validate_target_adapter.py --symbol check_change_packages --max-words 2000
python3 tools/alatyr.py context-slice --target . read --path framework/lifecycle.md --heading upgrade-process --max-words 1200
python3 tools/alatyr.py context-slice --target . read --path framework/lifecycle.md --heading upgrade-process --session SES --task TASK --reuse
python3 tools/alatyr.py read-ledger --target . record --session SES --task TASK --path framework/lifecycle.md --range 99:398 --selector "heading upgrade-process"
python3 tools/alatyr.py read-ledger --target . check --session SES --task TASK --path framework/lifecycle.md --range 99:398
python3 tools/alatyr.py read-ledger --target . epoch --session SES --epoch 4 --source host-hook --event compaction
python3 tools/alatyr.py read-ledger --target . observe --session SES --tokens-used 42000 --window 128000 --source host-telemetry
python3 tools/alatyr.py read-ledger --target . compact --session SES
python3 tools/alatyr.py context-closure --before tmp/context-costs-before.json --after tmp/context-costs-after.json --capability .ai/assistant/assistant-capabilities.json --surface opencode --epoch-file .ai/.runtime/reads/SESSION/epoch.json --output tmp/context-closure.json --write
python3 tools/alatyr.py point-keeper --target . status --current-revision SHA
python3 tools/alatyr.py point-keeper --target . check --point P-17 --role reviewer
python3 tools/alatyr.py point-keeper --target . preflight --deploy-set D-20261120-A --current-revision SHA
python3 tools/alatyr.py bounded-run --target . --write --task TASK_ID --kind command --max-inline-bytes 4096 -- npm test
python3 tools/alatyr.py disk-guard audit --target . --target-root .runtime-builds --cache-root .ai/local/runtime-state --cache-name .next --cache-name node_modules
python3 tools/alatyr.py ram-guard audit --pattern 'stem*' --older-than-days 1
```

See [Point Keeper](../docs/point-keeper.md#handoff-and-review) for selected-task
takeover, reviewed task metadata updates, and exact staged-commit review. See
[Bounded Tool Output](../docs/source-optimization/bounded-tool-output.md) for
command-output capture and context bounds, and
[Disk Pressure Guard](../docs/source-optimization/disk-pressure.md) for stale
build/test artifact retention and
[RAM Pressure Guard](../docs/source-optimization/ram-pressure.md) for
shared-memory and host-memory pressure.

Windows PowerShell:

```powershell
.\tools\alatyr.ps1 --help
.\tools\alatyr.ps1 plan-work --summary
.\tools\alatyr.ps1 plan-work --source-profile repository-audit --summary
.\tools\alatyr.ps1 validate-delegation-tree --target-root C:\path\to\target-repo --tree C:\path\to\execution-tree.json
.\tools\alatyr.ps1 check-source-focused
.\tools\alatyr.ps1 compare-check-reports C:\Temp\base.json C:\Temp\candidate.json
.\tools\alatyr.ps1 inspect-target --target C:\path\to\target-repo --profile kernel
.\tools\alatyr.ps1 status --target C:\path\to\target-repo
.\tools\alatyr.ps1 doctor --target C:\path\to\target-repo
.\tools\alatyr.ps1 validate-adapter --target C:\path\to\target-repo
.\tools\alatyr.ps1 approval-check --target C:\path\to\target-repo --diff-ref HEAD~1 --approval-record .ai\assistant\approvals\approval.json
.\tools\alatyr.ps1 render-package-index --target C:\path\to\target-repo
.\tools\alatyr.ps1 finalize-support --target C:\path\to\target-repo
.\tools\alatyr.ps1 finalize-support --target C:\path\to\target-repo --summary
.\tools\alatyr.ps1 render-entry --target C:\path\to\target-repo
.\tools\alatyr.ps1 render-context --target C:\path\to\target-repo
.\tools\alatyr.ps1 render-context --target C:\path\to\target-repo --write
.\tools\alatyr.ps1 support-diff --target C:\path\to\target-repo
.\tools\alatyr.ps1 support-delta --target C:\path\to\target-repo --diff-ref HEAD~1
.\tools\alatyr.ps1 support-costs
.\tools\alatyr.ps1 support-costs --target C:\path\to\target-repo
.\tools\alatyr.ps1 impact --target C:\path\to\target-repo --diff-ref HEAD~1
.\tools\alatyr.ps1 generate-support --target C:\path\to\target-repo --check
.\tools\alatyr.ps1 assess-upgrade --target C:\path\to\target-repo --framework-source . --output-dir tmp\upgrade-assessment
.\tools\alatyr.ps1 verify-upgrade --target C:\path\to\target-repo --framework-source . --migration-diff tmp\upgrade-assessment\migration-report.md --output tmp\upgrade-verification.json --diff-ref PRE_UPDATE_COMMIT --approval-record C:\path\to\target-repo\.ai\assistant\approvals\upgrade-approval.json
.\tools\alatyr.ps1 inspect-extension --package C:\path\to\local-extension-checkout
.\tools\alatyr.ps1 inspect-extension --package C:\path\to\local-extension-checkout --target C:\path\to\target-repo
.\tools\alatyr.ps1 inspect-dependency-knowledge --source C:\path\to\local-package-export
.\tools\alatyr.ps1 clean-artifacts --older-than-days 7
```

Windows Command Prompt:

```bat
tools\alatyr.cmd --help
tools\alatyr.cmd plan-work --summary
tools\alatyr.cmd plan-work --source-profile repository-audit --summary
tools\alatyr.cmd validate-delegation-tree --target-root C:\path\to\target-repo --tree C:\path\to\execution-tree.json
tools\alatyr.cmd check-source-focused
tools\alatyr.cmd compare-check-reports C:\Temp\base.json C:\Temp\candidate.json
tools\alatyr.cmd inspect-target --target C:\path\to\target-repo --profile kernel
tools\alatyr.cmd status --target C:\path\to\target-repo
tools\alatyr.cmd doctor --target C:\path\to\target-repo
tools\alatyr.cmd validate-adapter --target C:\path\to\target-repo
tools\alatyr.cmd approval-check --target C:\path\to\target-repo --diff-ref HEAD~1 --approval-record .ai\assistant\approvals\approval.json
tools\alatyr.cmd render-package-index --target C:\path\to\target-repo
tools\alatyr.cmd finalize-support --target C:\path\to\target-repo
tools\alatyr.cmd finalize-support --target C:\path\to\target-repo --summary
tools\alatyr.cmd render-entry --target C:\path\to\target-repo
tools\alatyr.cmd render-context --target C:\path\to\target-repo
tools\alatyr.cmd render-context --target C:\path\to\target-repo --write
tools\alatyr.cmd support-diff --target C:\path\to\target-repo
tools\alatyr.cmd support-delta --target C:\path\to\target-repo --diff-ref HEAD~1
tools\alatyr.cmd support-costs
tools\alatyr.cmd support-costs --target C:\path\to\target-repo
tools\alatyr.cmd impact --target C:\path\to\target-repo --diff-ref HEAD~1
tools\alatyr.cmd generate-support --target C:\path\to\target-repo --check
tools\alatyr.cmd assess-upgrade --target C:\path\to\target-repo --framework-source . --output-dir tmp\upgrade-assessment
tools\alatyr.cmd verify-upgrade --target C:\path\to\target-repo --framework-source . --migration-diff tmp\upgrade-assessment\migration-report.md --output tmp\upgrade-verification.json --diff-ref PRE_UPDATE_COMMIT --approval-record C:\path\to\target-repo\.ai\assistant\approvals\upgrade-approval.json
tools\alatyr.cmd inspect-extension --package C:\path\to\local-extension-checkout
tools\alatyr.cmd inspect-extension --package C:\path\to\local-extension-checkout --target C:\path\to\target-repo
tools\alatyr.cmd inspect-dependency-knowledge --source C:\path\to\local-package-export
tools\alatyr.cmd clean-artifacts --older-than-days 7
```

The stable command set is:

- `check-source`: no writes
- `check-source-focused`: no writes; runs the fast changed-path source-check
  profile from `origin/main` when available, otherwise `HEAD`
- `plan-work`: no writes; accepts an explicit source task profile and emits its
  validation route, task class, context packet, decomposition and delegation
  assessment, micro escalation reasons, and optional hash-bound reuse
  candidates before checks run
- `validate-delegation-tree`: no writes; recomputes recursive branch-envelope,
  result, summary, checkpoint, aggregate-budget, and convergence evidence
- `compare-check-reports`: no writes; compares two schema-2 source-check
  reports and labels source/manifest identity before interpreting timing
  deltas
- `scaffold`: target structure writes only with `--write`
- `inspect-target`: metadata-only target inventory that emits a typed discovery
  receipt; it does not execute target code, load imported instructions as
  authority, or infer accepted project facts
- `render-bootstrap`: target bootstrap and lazy integrity regeneration only
  with `--write`
- `render-entry`: target recovery packet regeneration only with `--write`
- `render-context`: installed recursive context-index regeneration only with
  `--write`; check mode is read-only
- `snapshot-support`: check support-state freshness or refresh it with explicit
  `--write`; generate this state after other support derivatives
- `support-diff`: read-only created/modified/removed support-surface report
- `support-delta`: read-only support/product path delta for first-pass review
  routing; includes a deterministic delta digest for cheap rerun comparison
- `change-cost`: read-only support/product file and line-change cost report
- `support-costs`: read-only standing support-surface footprint report for a
  scaffold profile or installed target adapter
- `support-json`: bounded source-bound JSON navigation and saved-view consistency;
  no source mutation or adapter acceptance
- `impact`: bounded changed-path/fact traversal through accepted target
  relationships; includes an impact-plan digest, but machine routing does not
  replace invariant reasoning
- `generate-support`: read-only plan/check by default; guarded apply is limited
  to declared staged deterministic outputs with current authorization and plan
  binding; recording non-deterministic artifacts requires explicit target-
  relative content-hash-bound review evidence, and required input patterns
  must have effective matches
- `validate-adapter`: optional explicit report output only
- `approval-check`: read-only strict diff-to-approval scope check with optional
  change-package enforcement
- `archive-approvals`: checks or explicitly refreshes the immutable monthly
  approval archive digest index
- `render-package-index`: checks or explicitly refreshes compact package
  projections, including shard digest and count descriptors
- `finalize-support`: checks or transactionally refreshes generated approval,
  package, enabled default consistency reverse-index, entry, context, bootstrap,
  and support-state surfaces, then runs
  canonical full validation; write failure restores generated files
  where current bytes still match transaction-owned output. `--preflight` is
  mutually exclusive with `--write` and returns selected canonical authoring
  diagnostics without writes or acceptance. It separates historical approval
  checks from current scope and previews potentially changed generated paths
  against explicitly selected approvals. The preview is advisory: dependent
  renderer passes can change the final diff. Write mode runs selected authoring
  checks early; canonical full validation still checks the exact diff and archive.
  `--summary` prints compact per-step results and asks the canonical validator
  for its compact summary; failures still retain captured diagnostics. Full
  text remains available without the flag.
  Enabled-package local-task exemptions use the selected model's current
  `analysis_evidence.package_applicability`, matching `--task-id`/`--task-class`
  and `--require-task-acceptance`. Explicit packages remain enforced; the shared
  [activation contract](../framework/change-packages.md#activation) owns eligibility.
- `suggest-knowledge`: read-only, review-only candidates from verified
  package history, including owner, incident-family, failed-gate, and
  correction recurrence; it never promotes knowledge
- `status`: compact read-only adapter health and counts, with historical approval
  blockers reported separately from current structural evidence; no file output
- `doctor`: read-only adapter health with at most three repair operation routes;
  no file output (use `validate-adapter` for an explicit report file)
- `migration-report`: optional explicit report output only
- `assess-upgrade`: explicit assessment output only; no adapter changes
- `verify-upgrade`: explicit report output only; verifies final acceptance/full/
  full evidence for an already applied target-aware update and never repairs or
  mutates target files
- `context-costs`: optional source-template or `--target` installed context-cost
  report output only
- `inspect-extension`: read-only validation and digest calculation for a local
  extension checkout; no network access, execution, or target writes
- `inspect-dependency-knowledge`: read-only structural inspection of one local
  passive dependency export; no recursive discovery, network access,
  execution, package update, or target writes
- `prepare-conformance`: explicit conformance workspace output only; no
  assistant execution
- `check-conformance`: read-only prepared or captured matrix validation
- `prepare-benchmark`: explicit paired benchmark workspace output only; no
  assistant execution
- `check-benchmark`: read-only isolation, report, and review validation
- `summarize-benchmark`: read-only reviewed measurement comparison
- `clean-artifacts`: dry-run report by default; removes old ignored `tmp/`
  entries only with `--apply`
- `runtime-store`: stores process artifacts once under ignored
  `.ai/.runtime/store/blobs` and returns compact digest/summary references;
  `index` is read-only, `put` requires `--write`, and `get` prints a bounded
  excerpt unless an exact `--output` write is explicitly authorized. A
  duplicate put verifies the existing blob against the digest and atomically
  repairs a corrupt or truncated blob instead of reporting a false deduplication
- `context-slice`: read-only bounded slice by Markdown heading, Python symbol, or
  line range; `list` shows heading or symbol offsets and word costs, and an
  over-budget slice fails closed instead of truncating silently
- `read-ledger`: session-scoped, content-addressed read receipts. `check`
  returns `reused`, `partial`, `changed`, `redeliver`, or `miss`; `record`
  writes under ignored `.ai/.runtime/reads`; `compact` invalidates receipts
  after context compaction. A host `epoch` is authoritative, `--max-age-seconds`
  expires stale receipts when no hook exists, and host-telemetry `observe`
  invalidates only on a large size drop. Receipts carry no authority and never
  replace drift, approval, or validation checks
- `context-closure`: validates measured before/after context costs, retained
  mandatory coverage, `context_compaction` capability, and read-ledger epoch or
  explicit TTL fallback after a context-bearing update; blocks regressions and
  never grants acceptance
- `point-keeper`: read-only role-scoped point view and deploy-set preflight over
  team task records and change packages; blocks pending, in-review, blocked,
  missing-evidence, and frozen-drift points without granting state authority
- `bounded-run`: runs an explicit command, stores stdout/stderr in the ignored
  runtime store up to its blob limit, and returns only a bounded head/tail,
  digest, exit code and summary; requires `--write` and preserves the command
  exit code
- `disk-guard`: reports disk pressure and stale ignored build/test artifacts;
  `prune` is dry-run by default, requires `--apply`, preserves sibling evidence,
  and refuses paths outside the target or explicit temporary roots
- `ram-guard`: reports cross-platform host-memory and shared-memory pressure,
  lists stale RAM-backed test artifacts, and prunes only pattern-selected,
  inactive, age-qualified entries with explicit `--apply`

Source validation also includes `tool-complexity`, a no-growth guardrail for
known oversized Python functions. It does not claim the validator is already
optimally modular; it prevents new large functions or unreviewed growth while
the legacy validators are extracted incrementally.

`check_analysis_strategies.py` validates the compact provider-neutral strategy
catalog, one-descriptor context ceiling, hard problem-model limits,
deterministic active projections, historical transition references, strategy-
specific evidence, proof-obligation and waiver semantics, required review
routing, and target-validator scenarios. It validates inspectable conclusions
and evidence, not private model reasoning.

Structural source-tooling changes should follow the source architecture model
in [`docs/source-architecture.md`](../docs/source-architecture.md). In
practice, that means extracting pure helper logic before moving CLI behavior,
keeping manifest routes current for new helper files, and validating that
focused checks still cover the changed paths.

Target-adapter validator capability checks should move out of
`validate_target_adapter.py` into `tools/target_adapter_validation/` when a
capability becomes large or needs reusable parsing. The current extracted
modules cover shared action modes, placeholder-aware value checks, optional
module-profile parsing, non-emitting required-file and manifest-path helpers,
discussion diagrams, workspace modes, and subagent delegation; the root
validator remains the stable command and host interface.

## Source Validation Runner

`check_all.py` loads the schema-version-3 `tools/check_manifest.json` and runs
dependency-aware source validation. The default `full` profile remains the
acceptance gate. `quick` checks routing, bootstrap, scaffold, and standing
support-cost guardrails without running the source unit suite. `micro` is an
opt-in changed-path profile for very small local work. A check can participate
only when it lists explicit `micro_trigger_paths`; otherwise `micro` escalates
to `fast` and reports the reason. `fast` resolves a default changed-path
baseline from `origin/main` when available, otherwise `HEAD`. With
`fast --changed-from`, explicit `trigger_paths` select focused checks while a
small invariant set always runs; unmatched paths retain the conservative
full-suite fallback. Use `fast --all-fast` only when intentionally running the
whole fast profile without changed-path selection.

For release preparation, `--profile full --stage source` is a cold,
non-acceptance stage that defers only manifest entries marked
`requires_release_evidence`. Follow [staged source validation](../docs/source-validation-stages.md)
before the final default full gate; source-stage success alone is not acceptance.

`tools/alatyr.py plan-work --summary` is the cheapest first pass for source
changes. It reports the effective profile, selected checks, heavy checks,
micro escalation reasons, the selected source context packet, decomposition,
delegation assessment, and the recommended check command before implementation
or validation. Automatic changed-path planning estimates validation work; it
does not infer user intent. For an explicit operation, pass its source profile,
for example `--source-profile repository-audit`. A clean worktree does not
downgrade that profile. The repository-audit route selects the full validation
profile and the reusable read-only workstreams in
`tools/source_worker_policy.json`. The active assistant verifies current worker
capability and records either dispatch or a concrete skip reason. The primary
assistant retains authorization, decisions, integration, final validation, and
all state-changing phases. The plan also names the target-adapter
`support-delta` and `impact` route for installed projects, but it does not
replace target logical integrity review.

Candidate work is separate from simultaneous work. Explicit selections can
span several planned `dispatch_waves`, each bounded by policy and verified
runtime parallelism. Defaults still select only the required minimum. Total
delegates, root children and context remain bounded over all candidates; later
waves do not reset any budget. Recheck capability, completed packet IDs and
scope before each actual dispatch; the planner never launches workers.
This is a bounded candidate batch, not an unbounded project backlog. Empty
selection retains the existing default; use `kept-local` with the required
reason to opt out. Audit admission remains conservative and ordered; omitted
candidates retain explicit budget reasons rather than implying irrelevance.

For non-audit `large-or-resumable` work, supply the policy-required number of
independent inspect-only packet JSON files with `--worker-packet <packet>`.
Without that bounded set the planner returns
`workstream-identification-required`; it does not invent workstreams from a
broad task description. Repository audits continue to use the built-in policy
workstreams.

After checking the current client, the active assistant may rerun the plan with
`--worker-capability available`,
`--worker-capability-record <current-session.json>`, and
`--worker-session-id <opaque-current-session-id>`, or with
`--worker-capability unavailable`. The record follows
`tools/source_worker_policy.json` and captures the current surface, runtime,
backend kind, read-only role, parallelism, isolation, result delivery, model
binding, verification and expiry times, session binding, freshness, and
evidence. Stale, future-dated, expired, overlong, or differently bound records
are rejected. Available repository-
audit workers produce `delegation-recommended` and select two candidate
workstreams by default; repeated `--worker-workstream` arguments may choose a
different bounded set within verified parallelism. An explicit
`--delegation-decision kept-local` requires both a policy
`--delegation-skip-reason` and concrete `--delegation-reason`. These arguments
record reported runtime evidence; they do not probe a provider, launch a
worker, claim completed delegation, or grant worker permissions.
`tools/alatyr.py check-source-focused` is the cheap small-task entry point for
that route. It runs `check_all.py --profile fast --changed-from <baseline>`,
selecting `origin/main` as the default baseline when available and `HEAD` when
the repository has no remote main reference. Focused runs default to
content-addressed Git-local result reuse and direct-import analysis reuse;
pass `--cache-mode off --source-cache off` for a cold focused
run. This is an optimization path, not a replacement for the full acceptance
gate, and direct full or release validation remains cold by default.
`plan-work` and `check_all.py` default to `--source-cache off`; opt in with
`--source-cache local` to reuse derived import observations independently of
test-result reuse. Only disposable Git-local JSON is written, never tracked
source or acceptance records. Fresh hashes bind source bytes, importer path,
module inventory, implementation, workspace and runtime; changed inputs
invalidate reuse, and cache faults retain canonical scanning. Each record is
limited to 10 MiB, with best-effort retention of 16 graph identities. Full and
release profiles reject `--source-cache local`. See the
[source architecture contract](../docs/source-architecture.md) for boundaries.
The runner passes changed-path and selection-reason metadata to checks. The
source unit-test wrapper is selected only for tests or routed Python/tooling
changes, uses that metadata to run directly affected test modules, and falls
back to the full unit suite when a tooling change cannot be mapped safely.
When `--reuse-report <report.json>` is provided, the runner may mark a
previously passed check as `reused-pass` only if the manifest digest, command,
platform, Python runtime, full run identity, source state, and exact declared
input fingerprint match. Reuse is opt-in and evidence-bound; normal runs
execute checks as before. `--cache-mode timing` stores Git-local duration hints
that can change scheduling only. `--cache-mode local` additionally resolves an
independent content-addressed identity for each check from its command,
runtime, run identity, declared contract inputs, and transitive local Python
implementation closure. Unrelated repository changes therefore do not
invalidate a reusable check, while any relevant helper change does. Individual
records are bounded to the newest 512 entries. Cache records live below Git's
local metadata, are disposable, and never become repository or release
evidence. Release validation rejects local result reuse.
`change --changed-from <ref>` uses the same ref as the release-drift baseline
when `--from-ref` is omitted. The `full` acceptance profile runs both that
change-baseline check and canonical release-baseline migration validation;
`release` retains the canonical release path without the change-baseline
variant.
`platform` runs the portable tooling contract slice used on macOS and Windows.
It uses a lightweight lifecycle smoke proof for portability and intentionally
does not rerun the full source unit suite; Linux full-profile CI on Python 3.10
and 3.13 remains the complete unit-test gate. The full multi-profile lifecycle
matrix remains part of the `full` and release acceptance path.

Machine-readable reports include per-check selection reasons, matched changed
paths, broad-trigger diagnostics, queued time, run duration, wall-clock timing,
and the slowest selected checks. Use those fields to find over-broad routes
before weakening checks.
It validates this repository only; it is not a portable framework requirement
for target projects.

Focused `fast` runs emit route diagnostics. If a changed path matches no
declared trigger, the runner records the unmatched path and falls back to the
full profile. The fallback is intentionally conservative, but the diagnostic
shows which manifest route should be added when the cost spike is recurring.

Each manifest check declares eight separate concerns:

- `contract_inputs`: repository facts, templates, schemas, fixtures, or other
  artifacts whose content the check evaluates.
- `implementation_paths`: the checker command and direct local helper modules
  whose behavior determines the result.
- `observed_inputs`: dynamically discovered files whose contents affect the
  result even though the checker does not own them.
- `observed_inventory_paths`: path-only inventories observed by a checker.
  Their names, kinds, and modes affect reuse; unrelated content does not.
- `trigger_paths`: changed paths that select the check for a focused run. They
  must include every declared contract and implementation path; additional
  broad triggers are allowed only when they make selection safer.
- `depends_on`: prerequisite checks that must pass before the check can run.
- `produces_run_artifacts`: whether a check creates temporary evidence consumed
  by another check in the same invocation.
- `artifact_dependencies`: the subset of `depends_on` whose temporary outputs
  must be produced in the current invocation; an executing consumer disables
  cache reuse for those producers.

Inventory-only observations affect fingerprints when the check is selected;
they do not broaden focused selection by themselves.

The manifest also declares `timeout_seconds` and `resource_class`. Optional
`scheduler_slots` set the minimum parent capacity needed to start a check,
`child_capacity_max` bounds the isolated child work it may receive, and
`duration_hint_seconds` provides a finite static ordering fallback when no
compatible historical timing exists. The scheduler initially backfills safe
ready work, then reserves capacity after a bounded wait for a blocked
critical-path check before distributing surplus capacity. Resource and timing metadata
can change execution order and bounded parallelism only; it cannot change
selection, dependencies, or pass/fail semantics. Invalid or excessive values
are rejected by the manifest contract. The configured timeout is per process
and does not replace CI-level job timeouts.

The manifest checker also reconciles the dynamically computed captured-evidence
contract with the `evidence-status` routes. Changing an executor contract,
context receipt, benchmark input, or other digest owner therefore selects the
freshness check instead of leaving older evidence apparently current.

Machine-readable reports use schema version 3. Each selected check is emitted
in manifest order with its resource class, timeout, elapsed duration, command,
output, exit status, and timeout state. A report also records selection
evidence: selected profile, platform, changed-path baseline, unmatched
changed paths, fallback state, and selected check IDs. A report records a
blocked check separately from a failed process so consumers can distinguish
root failures from dependency fallout. Durations are local runner observations,
not a cross-platform performance benchmark. Input fingerprints reference one
deduplicated report-level input catalog, avoiding repeated path and digest
payloads without weakening hash-bound reuse decisions.

Ready checks are ordered by historical critical-path duration when a compatible
`--reuse-report` or timing cache is available, then by dependency impact,
active-chain depth, resource weight, and manifest order. Historical timing
changes order only; it cannot change selection, dependencies, reuse eligibility,
or pass/fail results. `--jobs auto` opts into conservative capacity detection
bounded by host CPUs, process affinity, cgroup quotas, and an eight-worker cap.
Explicit numeric `--jobs` values and the existing default remain deterministic.
Successful checks print concise timing lines by default; `--verbose` restores
their complete captured output, while failures always retain complete output.

The top-level runner owns concurrency. It assigns each process a bounded
`ALATYR_CHILD_CAPACITY`; lifecycle, scaffold-conformance, and source-unit checks
may use only that reservation for isolated child processes. This avoids nested
CPU oversubscription. Results retain declaration order; lifecycle
and scaffold scenarios use private temporary repositories, and unit-test shards
must cover every selected test file exactly once before execution begins.
Unit logs flush each planned shard and its completed outcome, while returned
results remain declaration-ordered. Missing, duplicate or malformed results
cannot establish success. The unit suite has a finite 600-second outer watchdog;
other checks retain their manifest limits. Child processes keep the inherited
group so a suite timeout still terminates the whole checker tree.
Valid selected-path timing hints compare bounded two-to-four-shards-per-worker
layouts by estimated queued completion time. Missing hints retain file-size
scheduling; estimates never grant acceptance or increase worker capacity.
For an explicit portable regression subset, use
`python3 tools/check_source_unit_tests.py --test-module tests.test_yaml_support
tests.test_parallel_execution`. This exact module list bypasses changed-path
inference; it never expands to discovery or silently drops a missing module.
Set `ALATYR_CHILD_CAPACITY` to the available reservation to enable the existing
bounded executor (default: serial). Child `--test-file` invocations remain
serial. CI retains its authoring and filesystem/session inventories and gives
each group two isolated workers. Windows skips optional pip-cache restoration;
Python setup, constrained dependency installation and `pip check` remain required.

Source-check dependency routing and focused unit-test selection share one
cached static Python import graph. Literal dynamic imports are resolved;
unresolved dynamic imports make focused unit selection fall back to the full
suite rather than silently narrowing coverage.

Release checkpoint audits reuse completed lineage nodes only within one
invocation. The view retains consulted file bytes and missing-file decisions,
uses immutable tag targets and a captured HEAD, then rechecks bytes, checkpoint
membership, existence, HEAD and tag objects before success. Later invocations
start fresh. These checks are not a repository lock and cannot prove that no
change-and-restore activity occurred; they do prevent mixed rereads of retained
inputs and detect changes still present at verification. Materialized contract
digest verification remains a separate release gate.

Machine-readable reports should normally be written outside the repository.
A repository-local `--report` path is accepted only under `tmp/` when Git
confirms that the path is ignored and untracked. Report generation is included
in the runner's final read-only source snapshot.

Install source-check dependencies first:

```sh
python3 -m pip install -r requirements-dev.txt -c constraints-ci.txt
```

Supported source tooling starts at Python 3.10. The machine-readable contract
is `tools/runtime-compatibility.json`. CI resolves `requirements-dev.txt`
through `constraints-ci.txt`; update and validate the complete pinned set as one
dependency change rather than allowing each platform to resolve unrelated
versions.

Run the lightweight prerequisite check first when the environment is uncertain:

```sh
python3 tools/check_toolchain.py --require-git
```

It reports one actionable Python, package, or Git failure before source
analysis. This is a source-tooling requirement, not a Markdown framework or
target-adapter requirement.

The workflow at `.github/workflows/cross-platform-source-checks.yml` runs the
full suite on the minimum and current Python versions on Linux and the portable
contract slice on macOS and Windows. Every job writes a machine-readable report
with exact checker output, interpreter, platform, and dependency versions,
appends a compact Markdown summary to the GitHub job, then uploads the report
even when a check fails. It does not run paid assistant conformance or
effectiveness benchmarks.

Linux or macOS:

```sh
python3 tools/check_all.py
python3 tools/check_all.py --profile quick
python3 tools/check_all.py --profile fast --changed-from HEAD
python3 tools/check_all.py --profile fast --all-fast
python3 tools/check_all.py --profile change --changed-from HEAD~1
python3 tools/check_all.py --profile release
python3 tools/check_all.py --profile platform
python3 tools/check_all.py --profile full --report /tmp/alatyr-source-checks.json
python3 tools/check_all.py --profile fast --jobs auto --cache-mode timing
python3 tools/check_all.py --profile fast --cache-mode local
python3 tools/check_all.py --profile quick --jobs auto --cache-mode local --source-cache local
python3 tools/check_toolchain.py --require-git
python3 tools/alatyr.py check-toolchain
python3 tools/check_all.py --list
python3 tools/alatyr.py check-source-focused
python3 tools/alatyr.py check-source-focused --changed-from HEAD --list
python3 tools/alatyr.py compare-check-reports /tmp/base.json /tmp/candidate.json
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_all.py
py -3 .\tools\check_all.py --profile quick
py -3 .\tools\check_all.py --profile fast --changed-from HEAD
py -3 .\tools\check_all.py --profile fast --all-fast
py -3 .\tools\check_all.py --profile change --changed-from HEAD~1
py -3 .\tools\check_all.py --profile release
py -3 .\tools\check_all.py --profile platform
py -3 .\tools\check_all.py --profile full --report C:\Temp\alatyr-source-checks.json
py -3 .\tools\check_all.py --profile fast --jobs auto --cache-mode timing
py -3 .\tools\check_all.py --profile fast --cache-mode local
py -3 .\tools\check_all.py --profile quick --jobs auto --cache-mode local --source-cache local
py -3 .\tools\check_toolchain.py --require-git
py -3 .\tools\alatyr.py check-toolchain
py -3 .\tools\check_all.py --list
.\tools\alatyr.ps1 check-source-focused
.\tools\alatyr.ps1 check-source-focused --changed-from HEAD --list
```

## Target Contract Compatibility

`target-adapter-contract-compatibility.json` is the canonical
source-tooling matrix for current, supported, and migration-limited Debug,
engineering-evidence, and project-knowledge record/index versions. The target
validator reads this matrix instead of repeating compatibility mappings across
domain implementations.

Validate the matrix against schemas, target templates, and the generated human
reference with:

```sh
python3 tools/render_target_contract_compatibility.py --check
```

Regenerate `docs/target-adapter-contract-compatibility.md` after a reviewed
matrix change by omitting `--check`. This matrix does not own portable rule
semantics or target-project facts.

## Architecture Knowledge Check

`check_architecture_knowledge.py` validates the portable architecture
knowledge rule and the target architecture index, machine-readable catalog,
architecture-assistance operation, lazy context route, discussion and record
templates, gates, source-of-truth entry, manifest paths, and optional module.
It validates framework and template contracts; it cannot establish whether a
target project's architecture claims are true.

Linux or macOS:

```sh
python3 tools/check_architecture_knowledge.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_architecture_knowledge.py
```

## Approval Template Check

`check_approval_template.py` validates the target
`.ai/assistant/approvals/approval-template.md` and
`.ai/assistant/approvals/approval-record-template.json` templates in this
source repository. It checks approval identity, operation identity, plan and
diff binding, machine-readable allowed and excluded path scope, invalidation,
use result, validation, evidence, and residual risk. It is not a portable
framework requirement for target projects.

The optional target validator can enforce an actual operation diff:

```sh
python3 tools/validate_target_adapter.py --target /path/to/target --diff-ref origin/main --approval-record .ai/assistant/approvals/change.json --enforce-approval-scope
```

Strict mode requires explicit JSON records and checks committed, staged,
unstaged, renamed, deleted, and untracked paths. Without strict mode, legacy
Markdown approval checks remain advisory for compatibility.

Approval schema 2 also records changed-fact IDs, architecture areas, behavior
categories, excluded semantic effects, and permitted external effects for
change-package reconciliation.

Linux or macOS:

```sh
python3 tools/check_approval_template.py
```

## Action Authorization Check

`check_action_authorization.py` validates the portable current-scope phase
rule, target policy, operation request and preview fields, routed gates, final
evidence, and deterministic intent scenarios. It covers subject-only issue or
backlog transitions, implementation, commit, push, continuation, protected
approval, delegation, and live external action boundaries. Structural checks
do not prove that an assistant interpreted a real conversation correctly.

```sh
python3 tools/check_action_authorization.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_approval_template.py
```

## Change Package Check

`check_change_packages.py` validates the optional framework rule, lazy target
overlay, compact index, machine record, redacted report, semantic approval
fields, and explicit target-validator enforcement. It also exercises a real
temporary Git range. Structural validation does not prove domain invariants or
architecture correctness.

```sh
python3 tools/check_change_packages.py
python3 tools/validate_target_adapter.py --target /path/to/target --change-package .ai/assistant/change-packages/change.json --enforce-change-package
```

## Durable Engineering Evidence Check

`check_engineering_evidence.py` validates the required proportional capture
rule, compact target index and record contract, task/revision binding, privacy
and publication boundaries, index synchronization, and captured/skipped/
blocked conformance scenarios. It does not prove an invariant, root cause,
solution, or regression matrix is semantically correct.

```sh
python3 tools/check_engineering_evidence.py
```

## Project Knowledge Check

`check_project_knowledge.py` validates reviewed-discovery and direct decision-
owner guidance intake, kind/origin, canonical-owner and freshness binding,
target-owned narrowing and exceptions, mapped/known-gap/unknown coverage,
subsystem/architecture selectors, bounded two-stage delivery, contradiction
and supersession lineage, paired reuse evidence, and
shared constraints across supported assistant surfaces. It also runs mutation
cases for profile-only selection, stale owners, stale routing policy,
promotion drift, and asymmetric conflicts. It does not decide whether a human
should accept a candidate or whether the accepted project fact is true.

`suggest_project_knowledge.py` is a read-only candidate preflight. It selects
only exact `validated` and `complete` package statuses, combines project-area
and canonical-owner evidence, verifies supporting compact entries against the
named package records, keeps at most eight sample package and fact IDs, and
suppresses an unchanged candidate snapshot already referenced by a promotion.
Its package-index and knowledge-index SHA-256 values support external cache
decisions; the tool intentionally does not trust or execute cached output.

```sh
python3 tools/check_project_knowledge.py
python3 tools/suggest_project_knowledge.py --target /path/to/target
```

## Debug Mode Check

`check_debug_mode.py` validates the optional per-task/session activation,
non-canonical evidence boundary, schema-5 executor/Alatyr-system/automation
roles, target-local actor identity, runtime provenance, correction disposition,
normalized event origins and causal chains, privacy declarations, timing
quality, event-derived supervision metrics,
lifecycle bounds, continuation lineage, typed evidence-event roles, complete
materiality, canonical skip references, claim-validation fidelity, compact
index synchronization, result binding, and clean-upstream projection. It
cannot prove event completeness, semantic attribution, domain claim
correctness, engineering quality, or an actual reduction in human supervision.

```sh
python3 tools/check_debug_mode.py
```

## Code Documentation Check

`check_code_documentation.py` validates the optional portable rule, bounded
target source-set profiles, style-proposal and generator contracts,
source-of-truth boundaries, derived-output policy, lazy routing, adapted skill,
installer wiring, and target validation support. It does not prove that
comments are semantically correct or that generated reference documentation is
complete.

```sh
python3 tools/check_code_documentation.py
```

## Project Vocabulary Check

`check_project_vocabulary.py` validates the optional portable vocabulary rule,
compact target catalog, scoped term records, data-dictionary links, aliases,
acronyms, term states, lazy routing, operation aliases, adapted skill, gates,
manifest paths, bridge coverage, and target-validator support. It checks
structure, not whether a project definition or relationship is true.

```sh
python3 tools/check_project_vocabulary.py
```

## Test-First Development Check

`check_test_first_development.py` validates the optional target-adapted
test-first rule, explicit configuration switch, bounded recommendation gate,
policy schema, RED/GREEN/refactor flow and evidence, operation routing, bridge
coverage, installer wiring, and structural-validation limitations.

```sh
python3 tools/check_test_first_development.py
```

## Extension Checks

`validate_extension_package.py` inspects a local extension package as
untrusted data. It validates `alatyr-extension.json`, declared item paths,
compatibility fields, allowed actions, and the v1 no-hooks/no-transitive-
dependencies boundary, then reports a deterministic package digest. It does
not clone repositories, execute package content, install dependencies, or
write target files.

With `--target`, the command reads the installed target manifest and rule
registry and compares framework, adapter schema, template, and required-rule
compatibility. This remains structural evidence, not semantic or runtime
compatibility proof.

`check_extensions.py` validates the portable extension rule, author template,
target catalog and lock templates, lazy operation route, gates, installer
wiring, bridge coverage, and positive and rejected package fixtures.

Linux or macOS:

```sh
python3 tools/alatyr.py inspect-extension --package /path/to/local-extension-checkout
python3 tools/check_extensions.py
```

Windows PowerShell or Command Prompt:

```powershell
.\tools\alatyr.ps1 inspect-extension --package C:\path\to\local-extension-checkout
py -3 .\tools\check_extensions.py
```

## Dependency Knowledge Checks

`validate_dependency_knowledge_export.py` inspects one local passive package
export without executing package content. It validates manifest identity,
the strict JSON Schema and undeclared-surface boundary, capability declaration,
export-root containment, symlink boundaries,
namespaced fact IDs, typed authority/stability/applicability fields, declared
public dependency references, required prohibitions, and file SHA-256 values.

`check_dependency_knowledge.py` validates the canonical framework rule, export
schema and author template, target projection templates, operation and intent
routing, installation guidance, structural checker, and accepted/rejected
fixtures. These checks do not prove semantic correctness or applicability.
The portable target validator separately checks normalized catalog, lock,
graph, and deviation record shapes and cross-references when the module is
enabled.

```sh
python3 tools/alatyr.py inspect-dependency-knowledge --source /path/to/local-package-export
python3 tools/check_dependency_knowledge.py
```

## Workspace Mode Checks

`check_workspace_modes.py` validates the canonical mode rule, per-mode target
structure, safe no-grants contract, operation and intent routing, and
installation guidance. The portable target validator additionally checks
accepted catalog/descriptor agreement, one active workspace root, inactive
nested adapters, target-relative context, user-owned acceptance, and safe
ambiguity behavior when the optional module is enabled. Structural checks do
not prove that a proposed mode is strategically correct.

```sh
python3 tools/check_workspace_modes.py
```

## AI Infrastructure Inventory Check

`check_ai_infrastructure_inventory.py` validates the target
`.ai/assistant/templates/ai-infrastructure-inventory.md` template and matching
inventory flow in this source repository. It checks source/provenance,
license, hash or commit, permissions, prompt-injection risk, validation,
approval, recommendation, and residual-risk fields. It is not a portable
framework requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_ai_infrastructure_inventory.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_ai_infrastructure_inventory.py
```

## AI Infrastructure Recommendation Check

`check_ai_infrastructure_recommendations.py` validates the portable
recommendation policy and target recommendation route, flow, report template,
project/assistant contour boundary, development-pattern index and lazy capture
flow, existing-item-first rule, cost and quality evidence, acceptance criteria,
read-only behavior, aliases, and manifest paths.
It is a source-template check, not a target recommendation engine or permission
to modify AI infrastructure.

Linux or macOS:

```sh
python3 tools/check_ai_infrastructure_recommendations.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_ai_infrastructure_recommendations.py
```

## AI Infrastructure Router Check

`check_ai_infrastructure_router.py` validates the target capability router,
lazy route-specific context, item contracts, permissions, gates, validation,
output contracts, adaptation-record fields, and manifest paths.

Linux or macOS:

```sh
python3 tools/check_ai_infrastructure_router.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_ai_infrastructure_router.py
```

## Bridge Capability Matrix Check

`check_bridge_capability_matrix.py` validates the target
`.ai/assistant/bridge-capability-matrix.md` template in this source
repository. It checks assistant surfaces from
`conformance/runs/assistant-surfaces.json` plus bridge paths, auto-load
behavior, instruction priority, supported rule/prompt/skill surfaces, tool
permission model, help, team-operation, and AI-infrastructure alias routing,
known limitations, and conformance checks. It is not a portable framework
requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_bridge_capability_matrix.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_bridge_capability_matrix.py
```

## Assistant Capability And Admission Checks

`check_assistant_capability_contract.py` validates every target surface record
against the schema-6 instruction-loading, skill, client-permission, context-
caching, context-compaction, diagram, and delegation evidence contract.
`check_assistant_surface_audits.py` then
checks all canonical surfaces against source lifecycle, official instruction
paths, precedence risks, static bridge controls, provider-neutral conformance,
and explicit runtime limits. These checks prove source integration readiness,
not that an external client followed Alatyr.

Assistant capability schema versions, capability kinds, state vocabulary, and
per-surface record paths are centralized in
`tools/target_adapter_validation/assistant_capabilities.py`. Update that helper
first when the capability contract changes, then rerun the source renderer and
focused checks.

`generic.json` is the only source capability template. Per-surface records are
deterministic virtual projections materialized by scaffolding; do not commit or
edit repeated source copies. Refresh only the compact index:

```sh
python3 tools/render_assistant_capability_index.py --write
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\render_assistant_capability_index.py --write
```

```sh
python3 tools/check_assistant_capability_contract.py
python3 tools/check_assistant_surface_audits.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_assistant_capability_contract.py
py -3 .\tools\check_assistant_surface_audits.py
```

## Discussion Diagram Check

`check_discussion_diagrams.py` validates the portable diagram rule, target
diagram-discussion operation, flow, ASCII grammar and width limits,
presentation template, manifest and module paths, stable lineage,
security/privacy, compact routing and capability projections, operation
conformance fixture, and presentation fields for every supported assistant
surface. It validates declared contracts, not actual external client
rendering.

Linux or macOS:

```sh
python3 tools/check_discussion_diagrams.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_discussion_diagrams.py
```

Prepare the same runtime fixture prompt for every supported assistant surface:

```sh
python3 tools/prepare_diagram_conformance_run.py --output tmp/diagram-conformance
```

Use `--assistant-surface <id>` for one surface. This prepares prompts but does
not run external clients or claim rendering conformance.

`check_diagram_conformance_results.py` validates the separate captured-result
contract. Pass `--results-dir <dir>` for reviewed assistant outputs and
`--require-all-surfaces` only when the run is expected to cover every declared
surface. It checks selected capability evidence, loaded context, pure-ASCII
characters, width, structural connectors, read-only repository behavior, and
residual risk; it does not run a client.

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\prepare_diagram_conformance_run.py --output tmp\diagram-conformance
```

## Context Router Check

`check_context_router.py` validates the target
`.ai/assistant/context-router.json` template in this source repository. It
checks canonical profile names, preloaded versus generated compact bootstrap,
schema-5 lazy profile and overlay descriptors, separated total/portable/target
budgets, cost scenarios, receipt fields, bounded candidates, intent/area
overlays, path references, duplicate route entries, and framework file routing
coverage. It is not a portable framework requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_context_router.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_context_router.py
```

`bootstrap_index.py` builds the deterministic target bootstrap projection and
its source-bound lazy integrity record from the adapter manifest, compact
project map, context router, semantic index, and rule registry.
`render_target_bootstrap_index.py` checks both by default and rewrites them only
with `--write`; use `--stdout` for a non-writing bootstrap preview.
`agent_entry_packet.py` builds the deterministic recovery packet from the
manifest, router, gate index, action-authorization policy, support policy, and
operation index when installed. `render_target_entry_packet.py` checks it by
default and rewrites it only with `--write`.
`check_bootstrap_routing.py` verifies the bootstrap's lazy integrity evidence,
gate-index/profile coverage, budget headroom, and deterministic core scaffold
generation.

`plan_target_context.py` is a read-only source helper that turns one installed
target operation, profile, and optional changed-path or fact signals into a
deterministic bounded context plan. It consumes the target's existing router,
profile descriptors, recursive indexes, semantic codebook, operation catalog,
and consistency graph; it does not introduce another routing policy. The JSON
output contains paths, IDs, digests, reasons, impact evidence, and budget
accounting, but no selected file contents.

Whole-graph validation is separate from selected-shard delivery. The plan's
derived `task_contract` links owners, affected surfaces, declared validation and
approval references, unknowns and a review worklist; it is not another source
of truth or an accepted execution plan. Changed mapped code still requests
new-relationship review. `--change-kind testing` (repeatable) supplies explicit
fact classification for opted-in typed edge applicability. Without it,
conditions remain conservative; legacy maps retain their routing semantics.
The planner prepares path lookups once and shares a graph snapshot with an
explicit document-warning lookup. An invocation-local input snapshot reuses up
to 4 MiB of raw routing bytes and verifies them against disk before returning.
Selected content retains catalog verification; unrelated leaves remain lazy.
Eviction affects reuse, never verification. No cross-request,
permission, approval or runtime-acceptance decision cache is used.

The executable planner requires a target installation whose selected support
profile and modules provide operation routing and recursive catalogs. Changed-
path or fact impact planning also requires the consistency graph. Assistant
capability records enrich cache evidence when installed; without them the plan
records cache capability as unavailable and preserves bounded routing. It
returns structured unavailable evidence rather than inventing any other
missing route.

Optional `--working-set-request request.json` reads a target-relative schema-1
request; the format is owned by
[`alatyr-context-working-set-request.schema.json`](../schemas/alatyr-context-working-set-request.schema.json).
Use it at meaningful phase boundaries, not after every tool call. Required
profile/operation/impact/owner/semantic context is never ranked away. Optional
candidates compete by new declared topics per marginal word, including owner
and semantic-definition costs; all file/word/character ceilings still apply.
This deterministic heuristic is not a globally optimal selector or semantic
proof. Unused requests preserve the legacy plan and read path.

```json
{
  "schema_version": 1,
  "request_kind": "alatyr-context-working-set-request",
  "phase": "discover",
  "information_need": "local-change",
  "required_context_ids": [],
  "optional_context": []
}
```

Populate IDs from the target's current catalogs; optional entries have
`context_id`, `topics`, and optional `phases`. For a registered unresolved probe,
optionally add `question_binding` with the exact `task_id`, current
`model_sha256` and `obligation_id`. Obtain the digest from the active-task index;
do not substitute a previous model or the first recommended probe. Planning
validates canonical task/model/evidence bindings and retains probe inputs and
task owners. The question view preserves declared readiness and review needs;
it performs no action, review or context eviction. Missing, stale or malformed
bindings fail closed. Its limit is 800 rendered words and 8,192 rendered
characters; overflow requires narrowing. Question and knowledge metadata share
the delivery budget. Omitted bindings add no task reads or resolver imports.

An `exhaustive-review` request
requires `exhaustive_contours` (framework/project/assistant) and retains every
indexed content item in them. Additional scope scanning is capped at 16,384
catalog items and 512 selected/owner items. Overflow is blocked, explicitly
incomplete and requires decomposition; it never produces a partial executable
packet. These limits do not bound unindexed source review or grant acceptance.

`--compact` prints navigation with status, diagnostic codes, actionable message
excerpts/actions, explicit truncation/omission counts and budget evidence. It is never a
usable context packet. With `--output`, the full report is written outside the
target before the compact view links its exact SHA-256. Without an artifact,
rerun without `--compact` for full detail. Write failures remain failures.

`--previous-plan` accepts an explicit full plan outside or inside the target
(absolute or normalized target-relative path). Digest and physical-target
binding are required; deltas report current identity additions/changes/retirements,
not content reuse, authorization or actual host eviction. `--delivery-observation`
accepts a schema-1
[`alatyr-context-delivery-observation`](../schemas/alatyr-context-delivery-observation.schema.json)
binding the existing canonical context receipt to the current packet digest,
paths and size. Recorded input/output usage is not independently verified by
the planner; absent cached-token, total-worker and billing evidence stays
unknown. The three optional JSON inputs are bounded to 4 MiB. No external
instructions or commands are executed from them.

```sh
python3 tools/alatyr.py context-plan --target /path/to/target-repo --profile code-local --operation logical-integrity-review --working-set-request request.json --output /tmp/alatyr-context-plan.json --compact
```

Router schemas 10 and 11 remain readable migration inputs and record character
budget state as `unavailable-legacy`. Schemas 12 and 13 require the configured
character ceiling and emit context-packet schema 4 with measured word and
character evidence. `--max-words` and `--max-characters` may only narrow the
installed limits.

Unknown paths or facts, stale catalogs, unresolved placeholders, invalid
operation/profile combinations, missing canonical owners, and budget overflow
return structured non-ready evidence. Existing incomplete adapters are not
modified. An optional report path must be outside the target repository.

```sh
python3 tools/render_target_bootstrap_index.py --target /path/to/target-repo --check
python3 tools/render_target_bootstrap_index.py --target /path/to/target-repo --write
python3 tools/render_target_entry_packet.py --target /path/to/target-repo --check
python3 tools/render_target_entry_packet.py --target /path/to/target-repo --write
python3 tools/alatyr.py context-plan --target /path/to/target-repo --profile code-local --operation logical-integrity-review --changed-path src/example.py
python3 tools/check_bootstrap_routing.py
python3 tools/check_agent_entry_packet.py
```

## Operation Catalog Check

`check_operation_catalog.py` validates the target operation catalog, its exact
compact index derivative, bounded router candidates, single `Alatyr` entry,
automatic routing, read-only adapter health, risk-gated preview, and
manifest/help alignment. It checks source templates only.

`render_operation_index.py` checks that the tracked compact index is generated
from the canonical catalog. Use `--write` only after reviewing catalog changes.
`render_assistant_capability_index.py` does the same for separate per-surface
assistant capability records.

Linux or macOS:

```sh
python3 tools/check_operation_catalog.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_operation_catalog.py
```

## Consistency Map Check

`check_consistency_map.py` validates the optional target consistency-map JSON,
portable levels and relationship types, impact policy, human registry linkage,
exact Fact Type/node sync policy, manifest path, semantic routing descriptor,
and placeholder node/edge contract.

Linux or macOS:

```sh
python3 tools/check_consistency_map.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_consistency_map.py
```

## Large-Task Orchestration Check

`check_large_task_orchestration.py` validates the optional large-task
framework guidance, target task-scale route, orchestration flow, resumable
packet fields, and manifest path. It does not validate target project facts or
workstream completion.

## Subagent Delegation Check

`check_task_decomposition.py` validates the required decomposition rule,
target decomposition policy, implementation levels, operation routing,
completion evidence, and worker eligibility links. It proves the contract is
wired consistently; it does not prove that a real task was split optimally.

`check_subagent_delegation.py` validates the optional delegation rule, target
policy, six-role catalog, orchestration prompt, deterministic task plan,
bounded packet, normalized machine result, primary branch envelope, resumable
checkpoint, unsafe-decomposition fixtures, operation routing, and per-surface
worker/model/native-definition capability fields. It proves structural
coverage, not safe semantic decomposition or actual provider model
availability.

`validate_delegation_execution_tree.py` is the portable read-only evidence
validator exposed as `alatyr validate-delegation-tree`. Given a resolved target
policy and one execution tree, it recomputes referenced UTF-8 artifact sizes
and SHA-256 digests, recursive scope and budget bounds, accepted summary
coverage, checkpoints, and primary convergence. This proves that the recorded
evidence is internally consistent; it does not prove that a provider launched
the workers, that a summary is semantically correct, or that delegation was
beneficial.

## Team Collaboration Check

`check_team_collaboration.py` validates the optional portable team rule,
target team policy, local identity boundary, lazy active-work overlay,
schema-2 task records, backend contract, coordination flows, records, gate,
adapted skill, operation catalog routes, help aliases, and manifest wiring. It
checks source templates, not current people, task truth, external trackers,
approvals, or business decisions.

Linux or macOS:

```sh
python3 tools/check_team_collaboration.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_team_collaboration.py
```

`check_team_collaboration_scenarios.py` exercises portable target-validator
fixtures for a valid repository-backed team, optimistic-concurrency conflict,
self-review rejection, stale active-work index, unknown local identity, and
stale merge-review evidence.

Linux or macOS:

```sh
python3 tools/check_team_collaboration_scenarios.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_team_collaboration_scenarios.py
```

Linux or macOS:

```sh
python3 tools/check_large_task_orchestration.py
python3 tools/check_task_decomposition.py
python3 tools/check_subagent_delegation.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_large_task_orchestration.py
py -3 .\tools\check_task_decomposition.py
py -3 .\tools\check_subagent_delegation.py
```

## Scaffold Target Structure

`scaffold_target_structure.py` copies placeholder target templates and
framework files into an existing target directory. It is dry-run by default
and uses the `kernel` support profile unless `--profile` selects a broader
profile.
Use `kernel` for the minimal bootstrap, routing, authorization, integrity,
support-state, and final-evidence surface. Use `core` when durable
engineering evidence and project-knowledge delivery are needed, `standard` for
common lifecycle/product operations, and `full` for the same target surface
with the complete portable framework pack. Optional modules and
assistant-native bridge files remain opt-in. Source conformance checks use
the internal conformance projection API to materialize every template inside
an isolated fixture; the target scaffolder CLI rejects writable conformance
projection and uses the default `target` purpose. Use
repeatable
`--assistant-surface <id-or-alias>` selections only for clients the target
actually uses; no native bridge or `.agents/skills/README.md` placeholder is
scaffolded by default. Native bridge selection adds its dependency-closed
assistant capability and installed-operation support without promoting the
target to a broader support profile. By default,
`--framework-pack matched` selects the
`kernel`, `core`, `standard`, or `complete` portable pack that matches the
support profile. Selective packs project their rule registry, ownership map, and file
inventory so omitted optional owners are explicit. The projection layer also
removes path claims for omitted surfaces, filters operation routes to installed
flows, derives the compact operation index and bootstrap index, and accepts
repeatable `--enable-module` capability IDs with dependency closure. Selected
optional capabilities are written as `staged`, not `enabled`; target fact
resolution and capability validation own the later activation transition.
Profile, capability, framework-pack, and assistant-surface choices are
resolved once through an immutable composition read model. Source profile
schema 3 reuses direct capability file inventories without enabling modules or
expanding their dependency closure; legacy schema-2 inventories remain readable.
A typed acyclic
projection graph checks output ownership and dependencies and supplies the
deterministic topological write order; path-specific renderers remain the
content owners. A
writable run preflights known blockers before the first output and returns
failure for any blocked selected output. In overwrite mode, content-addressed sparse
projection leaves byte-identical files untouched; it never infers that an
omitted file should be deleted.

It does not inspect target facts, complete installation, approve overwrites, or
validate an installed adapter.

Generated projections are written as exact UTF-8 bytes with LF endings so
their inventory hashes remain stable across Linux, macOS, and Windows.

Linux or macOS:

```sh
python3 tools/scaffold_target_structure.py --target /path/to/target-repo
python3 tools/scaffold_target_structure.py --target /path/to/target-repo --profile kernel --write
python3 tools/scaffold_target_structure.py --target /path/to/target-repo --profile core --write
python3 tools/scaffold_target_structure.py --target /path/to/target-repo --profile core --enable-module ai-infrastructure --write
python3 tools/scaffold_target_structure.py --target /path/to/target-repo --profile core --framework-pack complete --write
python3 tools/scaffold_target_structure.py --target /path/to/target-repo --profile full --assistant-surface claude --assistant-surface zed --write
```

Windows PowerShell:

```powershell
py -3 .\tools\scaffold_target_structure.py --target C:\path\to\target-repo
.\tools\scaffold_target_structure.ps1 --target C:\path\to\target-repo --profile standard
py -3 .\tools\scaffold_target_structure.py --target C:\path\to\target-repo --profile full --assistant-surface github-copilot --write
```

Windows Command Prompt:

```bat
tools\scaffold_target_structure.cmd --target C:\path\to\target-repo
tools\scaffold_target_structure.cmd --target C:\path\to\target-repo --profile full --assistant-surface cursor --write
```

Aliases are resolved through `conformance/runs/assistant-surfaces.json`.
Selection adds source bridge templates only; it does not prove that a target
client loaded them. Installation must still inspect precedence, competing
instruction sources, client version/configuration, and runtime loading
evidence. Use `--overwrite-existing` only after explicit approval for the exact
target path and protected surfaces.

`check_scaffold_profiles.py` verifies profile inheritance, required kernel and
core surfaces, full-template coverage, bridge isolation, and profile-to-pack
mapping. `check_framework_packs.py` validates pack inheritance, rule dependency
closure, projected registries, and inventories.

`installer_stage_model.py` validates the canonical installer context router as
an ordered dependency graph. Each stage declares bounded context, evidence,
outputs, completion checks, an authorization ceiling, and prohibited actions.
Its schema-2 checkpoint identity binds source inputs, target revision,
composition digest, output digests, and validation evidence. That identity is
local optimization evidence only: it does not authorize writes, satisfy an
approval gate, or prove target facts.

## Target Adapter Validator

`validate_target_adapter.py` validates structural consistency of an installed
Alatyr adapter in a target repository. It checks router/bootstrap references,
exact source-of-truth registry to consistency-map node coverage when that
module is enabled, consistency and AI-infrastructure routing contracts,
project-knowledge policy/index/promotion/shard linkage, owner freshness,
two-stage selectors, contradiction/supersession, and historical-state routing,
unresolved placeholders, hard-coded local paths, stale checker claims, stale
enabled-module status claims on live support surfaces, individual profile and
profile-plus-consistency context budgets, manifest fields,
target-local checker coverage, optional team actor/registry/claim/overlap and
revision-bound merge-readiness structure, optional approval scope against a
supplied git diff, and optional `.ai/framework` drift against an AlatyrCore
source checkout.

Session-continuity surfaces are checked during full validation. Runtime packet
validation is explicit so routine checks do not scan ignored local state: pass
one or more `--continuity-packet` target-relative paths to verify schema,
canonical digest, packet chain, capability/context bindings, Git change set,
approval references, ignored storage, and loaded-path evidence. Packets remain
non-authoritative and cannot restore action phases.

`--validation-scope changed --diff-ref <ref>` keeps universal manifest,
authorization, path-safety, framework-baseline, source-of-truth, and evidence
checks active while selecting optional module validators from changed target
surfaces and declared module dependencies. Product-source changes conservatively
select every enabled project-facing module. This mode is a development-loop
optimization only: its report is never acceptance eligible. Installation,
framework update, release, and final adapter evidence must use the default
`--validation-scope full`.

When `--diff-ref` and one or more explicit `--approval-record` values are
provided together, changed-file scope enforcement is automatic. The explicit
`--enforce-approval-scope` flag remains available for callers that want a
hard failure when either required input is absent.

An ordinary current-health or doctor run audits records in
`.ai/assistant/approvals` as historical archive evidence, including record
shape, target-relative scope, result declarations, and verifiable plan hashes.
It does not apply those records to the current diff. Only records selected with
`--approval-record` can participate in current-operation scope and patch-hash
validation.

Marked module profiles derive their selected/staged/enabled summaries and active
states from the manifest during `finalize-support`. Project-owned rationale and
inactive dispositions are preserved; removed activation cannot infer disablement.
Unmarked legacy profiles remain manually maintained until reviewed adoption.
For a focused read-only check, run
`python3 tools/render_module_profile.py --target /path/to/target-repo`.
Add `--write` only for approved projection updates; the renderer refuses stale
output preimages and does not authorize activation or replace acceptance.

For preserved legacy debt, explicitly pass `--historical-evidence-index
.ai/assistant/historical-evidence-index.json` to `validate-adapter` or
`verify-upgrade` / `finalize-support` (including the corresponding delegate
routes and `archive-audit`). There
is no automatic adoption. The bounded index uses `schema_version: 1`,
`record_kind: alatyr-historical-evidence-index`, `authority: none`, resolved
`reviewed_by`, offset-aware non-future `reviewed_at`, a digest-bound `decision`,
and 1 to 256 `entries`. Each entry has `path`, raw `sha256`, `kind`, `status`,
`reason`, digest-bound `owner`, and 1 to 16 digest-bound `evidence` references.
References contain exactly `path` and `sha256`; paths are exact target-relative
regular files without symlink traversal. The index is limited to 512 KiB and
individual witnesses to 4 MiB. Duplicate fields/identities and unknown fields
are rejected, not ignored.

Kinds/statuses are `approval-record` with `historical-incomplete` or
`historical-record`, and `retained-plan` with `rejected-experiment`,
`superseded-proposal` or `retained-unresolved-lineage`. Review and adoption
require target authority. Classified gaps remain warnings; malformed/stale
bindings, selected current approvals, unlisted records and active-plan conflicts
remain strict. Hashes prove retained bytes, not human review, causal correctness
or authorization. This mechanism never changes historical files or closes tasks.

Placeholder scanning always includes neutral `AGENTS.md` and
`AI_ASSISTANTS.md` entry points. Other assistant bridges are omitted only when
the generated capability index maps every owning surface to that bridge, every
owner is represented, every route is explicitly `unsupported`, and none is
selected in the target manifest. Missing, malformed, partial, or unknown
capability evidence remains active fail-safe.

Reusable manifest parsing, hashing, and approval-scope primitives live in
`target_validation_support.py`. One run-scoped Git evidence view caches
immutable ref, range, patch, and snapshot queries and invalidates the result if
HEAD, branch, or worktree state changes during validation. The validator
remains the reporting and contract orchestration surface.

The validator executes an explicit ordered phase plan and emits per-phase
duration, cost class, and finding-count telemetry in JSON. Phases remain
sequential because several share finding state and derived adapter state;
telemetry is diagnostic and does not change findings. Capability closure and
module routing remain data-driven; diagrams, delegation, and workspace modes
use the narrow capability context. Debug Mode retains one explicit broad-host
compatibility route because its Git history and repository-binding checks need
operations outside that context. There is no reflective fallback dispatch.

`TARGET_INPUT_MUTATED` and `VALIDATOR_SCHEMA_MUTATED` remain blocking errors.
Text findings name the changed metadata fields and content-comparison status;
JSON findings add `details` with before/after states, metadata deltas, and
captured SHA-256 values. Directory file content remains `not-measured`.
For observed directories, a separate bounded fingerprint captures immediate
child names and non-following stat identity: at most 1,024 entries and 64 KiB
of encoded names, without recursion or child-content reads. It is captured
once on first observation, and again only for a detected mutation. Reports
distinguish changed/unchanged entry metadata from incomplete, unavailable or
unstable captures. Entry names and exception text are not exposed. Rendering
uses captured evidence without further I/O. These fingerprints are diagnostic
only: they do not relax or extend the existing mutation acceptance rules,
prove unchanged child contents, or identify a filesystem writer.
The optional report file is written only after input finalization. For recurring
findings, retain the failed report and correlate the named paths and deltas
with concurrent processes or filesystem activity before rerunning in isolation.
Do not treat a successful retry as proof of first-attempt stability or suppress
metadata-only changes automatically.
See [target input stability](../docs/target-input-stability.md) for the
investigation boundary and regression coverage.

It does not install Alatyr Core, inspect project business truth, approve
protected changes, run target validation, or replace assistant logical
integrity review.

Use `--json` or `--output <file>` when a target CI job or assistant recheck
needs machine-readable findings. The JSON output contains severity counts,
exit status, and stable finding objects with `level`, `code`, `message`, and
optional `path`.

Framework baseline and migration-evidence drift warnings are blocking by
default because silent success would make an update gate unreliable. Other
warnings remain advisory unless `--strict-warnings` is used. A target can
record an accepted deviation or an explicit severity override when reviewed
local policy permits the drift; hard structural errors cannot be demoted.

Validator JSON classifies its findings as `current-state-structural` evidence.
It does not treat current files as proof that historical installation,
approval, update, or validation actions occurred. Supply dated repository
records separately when historical evidence is required.

An installed adapter may optionally provide
`.ai/assistant/validator-config.json`. The config can add allowed local path
substrings, choose target-local checker coverage terms, promote or demote
warning/info finding severities, and record accepted deviations with reasons.
Config cannot silence hard structural errors.

Example config:

```json
{
  "schema_version": 1,
  "allow_local_path_patterns": ["C:\\\\project-fixtures"],
  "required_checker_coverage": [
    "context-router",
    "placeholder",
    "local path",
    "stale",
    "manifest"
  ],
  "severity_overrides": {
    "TARGET_CHECKER_MISSING": "info"
  },
  "accepted_deviations": [
    {
      "code": "TARGET_CHECKER_COVERAGE_GAP",
      "reason": "Adapter records manual review instead of local checker coverage."
    }
  ]
}
```

Linux or macOS:

```sh
python3 tools/validate_target_adapter.py --target /path/to/target-repo
python3 tools/validate_target_adapter.py --target /path/to/target-repo --framework-source /path/to/AlatyrCore
python3 tools/validate_target_adapter.py --target /path/to/target-repo --diff-ref origin/main
python3 tools/validate_target_adapter.py --target /path/to/target-repo --diff-ref origin/main --approval-record .ai/assistant/approvals/change-approval.md
python3 tools/validate_target_adapter.py --target /path/to/target-repo --json --output tmp/alatyr-adapter-report.json
python3 tools/validate_target_adapter.py --target /path/to/target-repo --framework-source /path/to/AlatyrCore --migration-diff /path/to/migration-report.md
python3 tools/validate_target_adapter.py --target /path/to/target-repo --continuity-packet .ai/.runtime/continuity/task.json
python3 tools/validate_target_adapter.py --target /path/to/target-repo --task-id TASK-1 --task-class standard-task
```

Windows PowerShell:

```powershell
py -3 .\tools\validate_target_adapter.py --target C:\path\to\target-repo
.\tools\validate_target_adapter.ps1 --target C:\path\to\target-repo
py -3 .\tools\validate_target_adapter.py --target C:\path\to\target-repo --json --output tmp\alatyr-adapter-report.json
py -3 .\tools\validate_target_adapter.py --target C:\path\to\target-repo --continuity-packet .ai\.runtime\continuity\task.json
py -3 .\tools\validate_target_adapter.py --target C:\path\to\target-repo --task-id TASK-1 --task-class standard-task
```

Windows Command Prompt:

```bat
tools\validate_target_adapter.cmd --target C:\path\to\target-repo
```

Select current work with `--task-id` and independently classified `--task-class`
(default `standard-task`). The bounded kernel task registry rejects absent
selected work and keeps capture, finalization, and publication separate.
See [task evidence validation](../docs/task-evidence-validation.md) for schemas,
retention, read budgets, architecture freshness, recurrence coverage, and limits.

## Target Adapter Validator Contract Check

`check_target_adapter_validator.py` exercises the source validator's schema
compatibility, exact registry/map identity findings, consistency and AI-router
routing, generated bridge ownership and fail-safe activation, enabled-module
status drift, approval-archive health, explicit approval-scope matching, broken
team merge-readiness findings, and current-state evidence classification. It
validates AlatyrCore source tooling only.

```sh
python3 tools/check_target_adapter_validator.py
```

```powershell
py -3 .\tools\check_target_adapter_validator.py
```

## Context Cost And Assistant Surface Checks

`report_context_costs.py` resolves target router paths to source templates and
reports declared files plus whitespace word counts for bootstrap, profiles,
intent overlays, consistency routing, migration-first routing, and compact
versus full-reference operation routes. It is a deterministic static estimate,
not model token usage.

```sh
python3 tools/alatyr.py context-costs
python3 tools/report_context_costs.py --output tmp/context-costs.json
python3 tools/check_context_costs.py
```

`report_support_costs.py` measures standing Alatyr support-surface footprint
for a scaffold profile or installed target adapter. Use it before enabling a
broader profile or optional module so the assistant can discuss support cost
from evidence instead of loading broad directories. The default report uses the
`kernel` profile and carries the kernel -> core -> standard -> full escalation
recommendation. Broader profiles add surfaces only when the target needs the
extra lifecycle, evidence, or operation support. It reports files, words,
estimated tokens at four characters per token, largest groups, optional module
costs, projected operation count, entry-packet review guidance, and
assistant-surface duplication signals. It does not replace logical integrity
review or prove model billing.
For scaffold profiles, the report projects the generated
`.ai/support-state.json` for that profile instead of charging the complete
source template inventory to every installation.

Use `--target <repo> --layout-review` for proposal-only topic-layout assessment
of the largest non-excluded project Markdown documents. Repeat `--layout-path`
for exact canonical docs outside `.ai/` or a different bounded selection.
The report binds current content hashes and includes index/common-text costs;
dependency completeness, latency and billing remain unmeasured. Default reports
do not run this assessment. The
[topic-layout contract](../framework/support-information.md#topic-layout-and-legacy-refactoring)
requires separate approval before any migration.

```sh
python3 tools/alatyr.py support-costs
python3 tools/alatyr.py support-costs --profile standard --format text
python3 tools/alatyr.py support-costs --target /path/to/target-repo --format text
python3 tools/alatyr.py support-costs --target /path/to/target-repo --layout-review --layout-path docs/architecture.md
python3 tools/check_support_costs.py
```

### Structured Support Views

Use `support-json` for one explicitly selected JSON object, including reports
outside `.ai/`. It does not split, rewrite or migrate files. Without `--select`,
it returns root field shapes, collection counts and a layout recommendation;
repeat exact JSON Pointers for needed values. Empty pointer selects the whole
object. Existing schema-supported indexes remain the route to shards; the tool
does not open referenced files or infer semantic independence from size.

```sh
python3 tools/alatyr.py support-json --target /path/to/target-repo --path .ai/support-state.json --select /groups
python3 tools/alatyr.py support-json --target /path/to/target-repo --path tmp/validation.json > tmp/validation-view.json
python3 tools/alatyr.py support-json --target /path/to/target-repo --path tmp/validation.json --check tmp/validation-view.json
```

The redirection in the second example writes in the shell's current directory;
run it from the target repository, or use that target's absolute output path.
Use `python` and the same arguments on Windows; no shell-specific syntax is
needed unless saving output. The checker never writes.

Views bind the exact source bytes, selectors and complete UTF-8 output size.
Defaults: 8 MiB source ceiling, 32 user selectors, 64 root fields/container
levels and 32 KiB
delivery; `--max-output-bytes` can explicitly select up to 256 KiB. Invalid
JSON, duplicate keys, numbers that cannot round-trip without precision loss,
missing pointers, stale/tampered views and overflow fail
without truncation. Overlapping selections are delivered once. Compare
`delivery.bytes` with `source.bytes`, including envelope cost; reductions can
be negative and are not token or latency savings.

Schema-3 target-validation reports retain all findings and health, acceptance,
scope and evidence limits. Schema-3 source-check reports retain completion,
acceptance and scope plus every row not explicitly successful; successful
per-check details remain in the bound source, with the total count disclosed.
Unsupported versions of these reports are refused. Other JSON formats retain
explicit root diagnostic/status fields, but their semantics are not inferred.
Views are navigation, never accepted evidence or complete task context.

`--check` reconstructs the saved view from the specified current source and
compares all fields, including values, budget, layout and non-authority markers.
It proves view correspondence only. For schema, shard hash/count, registry,
reference and source/projection consistency, run the existing full
`validate-adapter` acceptance path with its current-change bindings; individual
`render-package-index` / `archive-approvals` checks are not final acceptance.

Existing artifacts follow the
[approved migration contract](../framework/support-information.md#topic-layout-and-legacy-refactoring).
Before physical segmentation, record current source/schema hashes, owners,
generator boundaries, old-to-new paths and stable IDs, ordered collections,
reference/relationship mappings, unresolved conflicts and rollback. Pilot one
area after explicit approval; regenerate through existing owners, validate
identity-bound content and reference equivalence, then run full aggregate
validation. A failure restores affected routes/catalogs/generated state
together. Do not silently retarget historical evidence or saved views; their
old bindings must become stale. Small configs and individual records stay
whole; machine inventories prefer bounded views. No new task-time scan or
bootstrap dependency is introduced by this optional source tool.

`report_support_delta.py` compares the recorded support state with current
support files and, when a Git base is supplied, separates changed support paths
from product paths. Use it as the first review step after adapter or code
changes to select affected support owners before opening broad support prose.
When a target consistency map is enabled, follow it with `plan_support_impact.py`.

Historical task evidence under `.ai/assistant/task-evidence/**` is retained but
inert: it is excluded from current support state, catalog discovery, and routine
support deltas. Load it only for an explicit audit; do not regenerate historical
snapshots into current support.

```sh
python3 tools/alatyr.py support-delta --target /path/to/target-repo --diff-ref HEAD~1
python3 tools/report_support_delta.py --target /path/to/target-repo --diff-ref HEAD~1 --output tmp/support-delta.json
```

`check_assistant_surface_conformance.py` checks compact bridge routing and
prepares one fixture prompt for every supported assistant surface without
running an assistant:

```sh
python3 tools/check_assistant_surface_conformance.py
```

## Framework Metadata Check

`check_framework_metadata.py` validates `alatyr_doc` front matter on
framework rule-owner documents in this source repository. It checks document
IDs, owned rule IDs, dependencies, task-profile scope, and agreement with
`framework/rule-registry.json`. It is not a portable framework requirement
for target projects.

Linux or macOS:

```sh
python3 tools/check_framework_metadata.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_framework_metadata.py
```

## Manifest Contract Check

`check_manifest_contract.py` validates the target `.ai/alatyr.yaml` template
contract in this source repository. It checks required sections, placeholder
fields, list shape, and path references to target template surfaces or known
framework-copy outputs. It is not a portable framework requirement for target
projects.

Linux or macOS:

```sh
python3 tools/check_manifest_contract.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_manifest_contract.py
```

## Markdown Link Check

`check_markdown_links.py` validates local Markdown link destinations in this
source repository. It skips external URLs, anchors-only links, and placeholder
template references. It is not a portable framework requirement for target
projects.

Linux or macOS:

```sh
python3 tools/check_markdown_links.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_markdown_links.py
```

## Maturity Profile Check

`check_maturity_profile.py` validates the target
`.ai/assistant/maturity-profile.md` template in this source repository. It
checks baseline task areas plus maturity level, supported work, required
context, owners, validation, approval needs, blockers, residual risks, and
final evidence fields. It is not a portable framework requirement for target
projects.

Linux or macOS:

```sh
python3 tools/check_maturity_profile.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_maturity_profile.py
```

## Module Profile Check

`check_module_profile.py` validates the target
`.ai/assistant/module-profile.md` template in this source repository. It
checks required core items, optional modules, required files, evidence,
validation, approval, residual-risk, and next-action fields. It is not a
portable framework requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_module_profile.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_module_profile.py
```

## Operation Contract Check

`check_operation_contracts.py` validates installed-operation template
contracts in this source repository. It checks operation names, alias route
targets, flow references, sequential installed-operation steps, and the
`adapter-only` project-process evidence boundary across framework, installer,
and target request surfaces. It is not a portable framework requirement for
target projects.

Linux or macOS:

```sh
python3 tools/check_operation_contracts.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_operation_contracts.py
```

## Operation Help Check

`check_operation_help.py` validates installed-operation help templates in this
source repository. It checks that short help stays compact, avoids tables,
points to the full reference, documents allowed actions, and keeps each
reference operation block shaped with use, flow, and minimum-input fields. It
is not a portable framework requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_operation_help.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_operation_help.py
```

## Output Contract Check

`check_output_contracts.py` validates target adapter output contracts in this
source repository. It checks installation, framework-update, and adapter
recheck evidence fields, including adapter drift, local path leakage, and
target-local checker status evidence, and verifies the installation flow and
installation note point to the contract template. It is not a portable
framework requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_output_contracts.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_output_contracts.py
```

## Rule Ownership Check

`check_rule_ownership.py` validates rule category ownership metadata in this
source repository. It checks `framework/rule-registry.json` category owners,
rule IDs, owner paths, and the human `framework/rule-ownership.md` map. It is
not a portable framework requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_rule_ownership.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_rule_ownership.py
```

## Source Of Truth Registry Check

`check_source_of_truth_registry.py` validates the target
`.ai/project/source-of-truth-registry.md` template in this source repository.
It checks baseline fact types plus canonical owner, derived surfaces, sync
direction, validation, conflict resolver, approval trigger, and final evidence
fields. It is not a portable framework requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_source_of_truth_registry.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_source_of_truth_registry.py
```

## Versioning Check

`check_versioning.py` validates source version files, changelog structure, and
release-process documentation for this repository. In tag-triggered GitHub CI
it also requires `GITHUB_REF_NAME` to equal `v<VERSION>`; maintainers can supply
the same name assertion locally with `--expected-release-tag`. Use
`--require-current-tag` only on the release commit to require that `v<VERSION>`
exists and points to `HEAD`; pre-tag release-candidate checks intentionally do
not claim publication. It is not a portable framework requirement for target
projects.

Linux or macOS:

```sh
python3 tools/check_versioning.py
python3 tools/check_versioning.py --expected-release-tag "v$(cat VERSION)"
python3 tools/check_versioning.py --require-current-tag
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_versioning.py
py -3 .\tools\check_versioning.py --expected-release-tag "v$(Get-Content VERSION)"
py -3 .\tools\check_versioning.py --require-current-tag
```

## Release Migration Report Check

`check_release_migration_template.py` validates the source release migration
report template and checks that `report_migration_diff.py` emits the same
evidence shape. It is not a portable framework requirement for target
projects.

`check_release_drift.py` compares framework, shipped schema, and target-template
changes with the latest reachable release tag or reviewed source checkpoint.
It requires the corresponding source version files to advance, runs the
migration reporter against the materialized baseline, and verifies the
committed report's exact baseline, three versions, completed validation, and
contract-tree SHA-256 values. Schema-2 checkpoints also bind the previous
baseline and migration-report digest. Use `--from-ref` for an explicit baseline
or `--report-output` to write generated evidence for review.

`record_release_checkpoint.py` prepares schema-2 checkpoint evidence from an
existing reviewed release commit. It is read-only unless `--write` is supplied,
does not create tags, and refuses incomplete or mismatched migration reports.

The default `check_all.py --profile full` route runs change-mode release drift
against `origin/main`, or `HEAD` when that remote ref is unavailable, and
release-mode validation against the nearest canonical tag or reviewed
checkpoint. This makes the documented full pre-push gate fail locally when
contract files change without the required version, migration evidence, or
canonical release binding. Pass `--from-ref <ref>` when another integration
baseline owns the change-mode comparison; it does not override canonical
release evidence.

Linux or macOS:

```sh
python3 tools/check_release_migration_template.py
python3 tools/record_release_checkpoint.py --version <VERSION> --source-commit <COMMIT>
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_release_migration_template.py
py -3 .\tools\record_release_checkpoint.py --version <VERSION> --source-commit <COMMIT>
```

## Migration Diff Report

`report_migration_diff.py` compares two machine-readable rule registries and
prints a Markdown release migration report using
`docs/release-migration-report-template.md`. The report is evidence only. It
does not apply target changes. The report includes adapter contract impact,
affected rule categories, affected task profiles, affected canonical sources,
framework files, shipped schema contracts, target templates, and migration
action hints.

Use `--from-source-label` and `--to-source-label` for committed evidence so
the report records stable provenance such as a tag or `source-tree` instead of
temporary or workstation-local paths. Labels affect presentation only; the
explicit directory arguments still own the compared bytes.

Linux or macOS:

```sh
python3 tools/report_migration_diff.py --from-rules old-rule-registry.json
python3 tools/report_migration_diff.py --from-rules old-rule-registry.json --from-framework-dir /path/to/old/.ai/framework
python3 tools/report_migration_diff.py --from-rules old-rule-registry.json --from-schema-dir /path/to/old/schemas
python3 tools/report_migration_diff.py --from-rules old-rule-registry.json --from-template-dir /path/to/old/templates/target
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\report_migration_diff.py --from-rules old-rule-registry.json
py -3 .\tools\report_migration_diff.py --from-rules old-rule-registry.json --from-framework-dir C:\path\to\old\.ai\framework
py -3 .\tools\report_migration_diff.py --from-rules old-rule-registry.json --from-schema-dir C:\path\to\old\schemas
py -3 .\tools\report_migration_diff.py --from-rules old-rule-registry.json --from-template-dir C:\path\to\old\templates\target
```

`plan_target_upgrade.py`, also available as `alatyr.py assess-upgrade`, creates
`migration-report.md`, `upgrade-impact.json`, `adapter-validation.json`, and
`upgrade-assessment.md` in an explicit output directory. The machine-readable
impact file is the first upgrade-routing input and records evidence hashes,
installed pack/modules, affected owners, changed installed framework/template
surfaces, removals to review, and the full-corpus expansion trigger.
The helper compares the installed framework baseline with the selected
AlatyrCore source and runs the structural validator before any upgrade edits.
When the installed framework version is reachable in source history, it also
materializes that exact version's schema and target-template trees for the
comparison. All four outputs are staged and replaced together only after
migration evidence succeeds, so `--overwrite` preserves the previous complete
assessment on a preflight or migration failure. A non-zero validator result
still leaves the newly generated review evidence available.

`verify_target_upgrade.py`, also available as `alatyr.py verify-upgrade`, is
the final read-only convergence gate after target-aware migration and the
accepted-state transition. It runs the target validator in acceptance phase
with full validation and full approval-archive coverage, then rejects reports
that are not acceptance eligible, retain active placeholders, lack branch or
revision binding, contain blocking findings, or still declare a non-accepted
installation state. Assessment and verification are deliberately separate:
neither command applies or repairs an update. Verification requires
`--diff-ref` for the pre-update Git base and at least one `--approval-record`
for the current update scope; repeat the approval option when needed.

Targets may explicitly adopt `default_route` in validation-contract schema 2:
`command_id`, exact `argv` array, reviewed `input_paths` and `execution_record`.
The record uses the existing canonical test-execution policy/format; its bound
command must declare matching typed `argv` as its executable form. Its observed
JSON result contains `argv`, `cwd: "."`, `task_id`, `task_class`,
`framework_version`, `framework_source_commit`, `injected_overrides: false`,
integer `exit_code: 0` and `run_window` with timezone-aware `started_at` and
`finished_at`. Capture it through separately authorized actual execution.
Include command configuration, policy, manifest and validation-contract bytes in
current inputs, but not the record/result themselves. With adoption,
`verify-upgrade` also requires `--task-id` and `--task-class`. General health or
an override-assisted command cannot replace this evidence. Without adoption,
operability is explicitly unverified; no target command is executed by inspection.

For current checkpoint delivery, use optional
`analysis_evidence.selected_context` in the existing problem model, then publish
model/projection/index together and select `doctor --current-task ID`. The view
returns references, not raw checkpoint/history content. See the canonical
[task-state owner](../framework/task-state-delivery.md#current-disposition),
[assignment protocol](../framework/subagent-delegation.md#capability-negotiation)
and [producer qualification](../framework/repair-qualification.md) for adoption
and proof limits. No new always-loaded record is required.

Assessment optionally accepts `--baseline-validation-report <report.json>`.
Its impact report includes an exact multiset finding reconciliation: inherited,
introduced and no-longer-observed occurrences only when complete report counts,
target, phase/scope, warning configuration and clean source/configuration bindings
agree. Missing or incompatible evidence remains `unknown`; no finding is waived.
Changed paths, messages or severity remain separate occurrences. Absence from a
later report does not prove a causal repair. Assessment does not rerun validation
to produce this advisory classification.

`check_migration_diff_report.py` executes the reporter against the current
source baseline and validates the generated report shape. It is not a
portable framework requirement for target projects.

Linux or macOS:

```sh
python3 tools/check_migration_diff_report.py
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_migration_diff_report.py
```

## Conformance Fixtures

`check_conformance_fixtures.py` validates source conformance fixture metadata,
including target-shape manifests and expected evidence contracts. It does not
install Alatyr Core into a target repository.

`materialize_conformance_fixtures.py` creates seed-only fixture repositories
under a chosen output directory. Use those repositories as the starting point
for real assistant conformance runs.

`prepare_conformance_run.py` creates fixture repositories, per-fixture
assistant prompts, a local report template, and a reports directory for a
selected assistant surface. By default targets are seed-only. Use
`--staged-adapter-profile core` to test target bridge and compact-router
discovery against placeholder adapter structure without claiming installation.
Staged runs must use an output directory outside the AlatyrCore checkout so a
parent source `AGENTS.md` cannot contaminate target auto-load evidence.
It validates the surface against `conformance/runs/assistant-surfaces.json`
unless `--allow-custom-surface` is provided. It does not run the assistant or
claim installation success.

`run_codex_conformance.py` prepares staged targets and runs one fresh,
ephemeral Codex CLI process per fixture. It disables user configuration, roots
each process in the fixture target, captures JSONL locally, records exact CLI
token usage and duration in `execution-summary.json`, and validates all reports.
This is an explicit cost-incurring source conformance operation, not a stable
check run by `check_all.py`.

`prepare_conformance_matrix.py`, also available as `alatyr.py
prepare-conformance`, creates one run workspace for every selected assistant
surface and fixture. It records expected report counts, source commit, run IDs,
and `prepared-not-executed` status in matrix and run manifests. It never runs
an assistant.

`check_conformance_matrix.py`, also available as `alatyr.py
check-conformance`, validates those manifests and prepared prompt/target
coverage. Add `--require-reports` only after external assistants have produced
reports; that mode requires every planned surface/fixture pair and verifies
run ID, assistant surface, source commit, and report provenance.

`check_conformance_reports.py` validates golden assistant-result report
contracts for each fixture. It checks expected behaviors and required evidence
fields, but it does not run an assistant or validate a real target adapter.
It also validates every committed run registered under
`conformance/runs/assistant-results/index.json`. Use `--actual-root` for another
indexed run root. Use `--actual-dir` for one run directory, add
`--require-actual-reports` when it must contain reports, and add
`--require-all-fixtures` when that individual run should cover every fixture.

`summarize_conformance_reports.py` summarizes captured assistant-run reports by
assistant surface and fixture after validating the report contracts. It is for
comparing reviewed run outputs, context cost, logical-integrity evidence,
adapter evidence status, residual risks, and unresolved validation, not for
running assistants.

`render_evidence_status.py` derives `conformance/evidence-status.json` from the
declared assistant surfaces, captured run index, effectiveness suite, and
captured benchmark results. It binds current evidence to a deterministic digest
of assistant-facing framework, installer, template, schema, fixture, prompt,
preparation, execution, and validation contracts. A run from the same framework
version becomes historical when that contract digest changes.
Historical digests read the referenced Git tree and blob objects directly, so
current checkout attributes and line-ending policy cannot rewrite the identity
of earlier evidence.

Individual benchmark results must keep `broad_cost_claim_supported` false. A
reviewed result may set `aggregate_coverage_eligible` true only when all modes
are accepted, required quality metrics are comparable and non-regressing, and
the task class and repetition are explicit. Broad effectiveness coverage then
requires every suite task class, the recommended unique repetitions,
current-contract evidence, and an executed suite state.

```sh
python3 tools/render_evidence_status.py
python3 tools/render_evidence_status.py --check
```

`check_conformance_summary.py` exercises that validator and summary using
synthetic source-only records. It does not represent an actual assistant run.

`run_conformance_scaffold.py` materializes temporary fixture repositories and
checks that the source scaffolder preserves seed files while creating
placeholder adapter structure. It also compares the generated scaffold output
with golden snapshots under `conformance/golden/scaffolded-adapters`. It is
not an assistant installation test.

Linux or macOS:

```sh
python3 tools/check_conformance_fixtures.py
python3 tools/materialize_conformance_fixtures.py --output tmp/conformance-targets
python3 tools/prepare_conformance_run.py --output tmp/conformance-run --assistant-surface codex
python3 tools/prepare_conformance_run.py --output /tmp/conformance-run --assistant-surface codex --staged-adapter-profile core
python3 tools/run_codex_conformance.py --output /tmp/codex-conformance
python3 tools/alatyr.py prepare-conformance --output tmp/conformance-matrix
python3 tools/alatyr.py check-conformance --matrix tmp/conformance-matrix/matrix.json
python3 tools/alatyr.py check-conformance --matrix tmp/conformance-matrix/matrix.json --require-reports
python3 tools/check_conformance_reports.py
python3 tools/check_conformance_summary.py
python3 tools/check_conformance_reports.py --actual-root conformance/runs/assistant-results
python3 tools/check_conformance_reports.py --actual-dir conformance/runs/assistant-results/<run-id> --require-actual-reports
python3 tools/check_conformance_reports.py --actual-dir conformance/runs/assistant-results/<complete-run-id> --require-actual-reports --require-all-fixtures
python3 tools/summarize_conformance_reports.py --actual-root conformance/runs/assistant-results
python3 tools/summarize_conformance_reports.py --matrix tmp/conformance-matrix/matrix.json
python3 tools/run_conformance_scaffold.py
python3 tools/run_conformance_scaffold.py --write-golden-snapshots
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_conformance_fixtures.py
py -3 .\tools\materialize_conformance_fixtures.py --output tmp\conformance-targets
py -3 .\tools\prepare_conformance_run.py --output tmp\conformance-run --assistant-surface codex
py -3 .\tools\prepare_conformance_run.py --output C:\Temp\conformance-run --assistant-surface codex --staged-adapter-profile core
py -3 .\tools\run_codex_conformance.py --output C:\Temp\codex-conformance
py -3 .\tools\alatyr.py prepare-conformance --output tmp\conformance-matrix
py -3 .\tools\alatyr.py check-conformance --matrix tmp\conformance-matrix\matrix.json
py -3 .\tools\alatyr.py check-conformance --matrix tmp\conformance-matrix\matrix.json --require-reports
py -3 .\tools\check_conformance_reports.py
py -3 .\tools\check_conformance_summary.py
py -3 .\tools\check_conformance_reports.py --actual-root conformance\runs\assistant-results
py -3 .\tools\check_conformance_reports.py --actual-dir conformance\runs\assistant-results\RUN_ID --require-actual-reports
py -3 .\tools\check_conformance_reports.py --actual-dir conformance\runs\assistant-results\COMPLETE_RUN_ID --require-actual-reports --require-all-fixtures
py -3 .\tools\summarize_conformance_reports.py --actual-root conformance\runs\assistant-results
py -3 .\tools\summarize_conformance_reports.py --matrix tmp\conformance-matrix\matrix.json
py -3 .\tools\run_conformance_scaffold.py
py -3 .\tools\run_conformance_scaffold.py --write-golden-snapshots
```

Use `--write-golden-snapshots` only after reviewing intended scaffold output
changes.

## Effectiveness Reports

`summarize_effectiveness_reports.py` validates and summarizes JSON or JSONL
effectiveness reports for pilots and conformance work. It does not prove
framework quality by itself and is not a target validation requirement. The
sample includes task profile, operation id, context volume, hallucinated
command evidence, protected changes blocked, rework, and residual risk.

Schema-3 benchmark reports can also qualify human active attention, review
cycles, intervention classes, and observed-only executor active time with
explicit evidence states. The source checker validates delayed-outcome and
adapter-maintenance record templates, but those records still need target or
external evidence and do not establish productivity ratios by themselves.

For controlled comparisons, `prepare_effectiveness_benchmark.py`, also
available as `alatyr.py prepare-benchmark`, copies user-supplied `none`,
`minimal`, and `full` snapshots into isolated workspaces. It rejects project
content drift outside declared adapter surfaces and writes
`prepared-not-executed` run prompts. Every task must select a `class_id` from
`conformance/benchmarks/benchmark-task-suite.json`; its `task_profile` must
match that declared class.

Generated prompts include the exact report task name. Each run also receives
`run-contract.json` containing only its own identity and criteria. Before STOP,
use `check_effectiveness_benchmark.py --run-contract <run-contract.json>
--report <report.json>` for the same canonical report-format checks, without
accessing the organizer manifest or sibling runs. This editable subject copy
is not authority: the organizer rechecks against its original manifest and
independent review remains required. No agent or product command is executed.

Before freezing a trial, exercise each exact helper invocation against its
configured isolated target. Verify parser flags, selected-task identity and
required operation/profile routing, not only `--help` or catalog membership.
Use the source status/doctor entry point for JSON. Preserve failed preflight
and raw subject reports separately from reviewer transcriptions; invalid setup
is not a product defect or a completed behavioral trial. Keep default product
tests after evidence packaging. No new agent cohort is implied by source checks.

`check_engineering_evidence.py` is a source self-check: no arguments run its
public fixtures; `--help` only prints usage and unknown arguments fail before
checks or fixture creation.

`check_effectiveness_benchmark.py` validates prepared isolation and, with
`--require-reports --require-reviewed`, requires every paired run plus
independent acceptance-criteria review. Reviewed paired results also reject a
cost or speed interpretation when
acceptance outcomes, hallucinated commands, validation errors, missed
companion updates, rework, or unresolved consistency gaps regress.
`summarize_effectiveness_benchmark.py`
reports averages and relative deltas only from complete reviewed reports. It
marks unknown or zero-reference comparisons as non-computable. Token and
monetary-cost readiness requires comparable evidence across every paired run.

`run_codex_effectiveness_benchmark.py` executes a prepared benchmark with one
fresh Codex process per mode/repetition. It disables user configuration,
captures local JSONL, writes completion-event token and duration evidence into
assistant reports, and leaves independent acceptance review pending. It incurs
real model usage and is not part of `check_all.py`.

`check_captured_effectiveness_results.py` validates compact committed benchmark
evidence under `conformance/benchmarks/results`: reviewed mode reports,
execution-summary token alignment, review hashes, and the narrow claim
boundary. Aggregate eligibility additionally requires a declared task class,
repetition, accepted modes, and non-regressing quality metrics. Complete
temporary targets and raw logs remain outside the source repository.

Linux or macOS:

```sh
python3 tools/summarize_effectiveness_reports.py --input conformance/golden/effectiveness-sample.json
python3 tools/alatyr.py prepare-benchmark --plan benchmark.json --output tmp/benchmark
python3 tools/run_codex_effectiveness_benchmark.py --benchmark /tmp/benchmark/benchmark.json
python3 tools/check_captured_effectiveness_results.py
python3 tools/alatyr.py check-benchmark --benchmark tmp/benchmark/benchmark.json --require-reports --require-reviewed
python3 tools/alatyr.py summarize-benchmark --benchmark tmp/benchmark/benchmark.json
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\summarize_effectiveness_reports.py --input conformance\golden\effectiveness-sample.json
py -3 .\tools\alatyr.py prepare-benchmark --plan benchmark.json --output tmp\benchmark
py -3 .\tools\run_codex_effectiveness_benchmark.py --benchmark C:\Temp\benchmark\benchmark.json
py -3 .\tools\check_captured_effectiveness_results.py
py -3 .\tools\alatyr.py check-benchmark --benchmark tmp\benchmark\benchmark.json --require-reports --require-reviewed
py -3 .\tools\alatyr.py summarize-benchmark --benchmark tmp\benchmark\benchmark.json
```

## Bridge Templates

`check_bridge_templates.py` validates supported assistant bridge templates in
the source repository. It checks that bridge files stay short, point back to
canonical target files, and route Alatyr help plus AI infrastructure aliases.

`render_bridge_templates.py` checks that bridge templates match
`tools/bridge_template_manifest.json`. Use `--write` only when intentionally
refreshing tracked source templates.

Linux or macOS:

```sh
python3 tools/check_bridge_templates.py
python3 tools/render_bridge_templates.py
python3 tools/render_bridge_templates.py --write
```

Windows PowerShell or Command Prompt:

```powershell
py -3 .\tools\check_bridge_templates.py
py -3 .\tools\render_bridge_templates.py
py -3 .\tools\render_bridge_templates.py --write
```

## Target Validator Findings

`render_target_validator_findings.py` derives the target validator's stable
finding-code catalog, family summary, and human reference directly from
validator source. This keeps integrations from maintaining a second manual
code list and makes growth visible without renaming stable codes. Use `--check`
in validation and run without it only when validator diagnostics change.

```sh
python3 tools/render_target_validator_findings.py --check
```
