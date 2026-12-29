# Installing Alatyr Core With An Assistant

The assistant inspects the target, plans the installation and adapts Alatyr
from repository evidence. An installer script cannot make those decisions.

## Source Bootstrap

Treat root `AGENTS.md` as preloaded, then read
`installer/context-router.json` and the three source version files. Use the
router to select the current installation stage before opening installer,
framework, or template prose. Each schema-2 stage owns its context budget,
dependencies, required evidence and outputs, completion checks, authorization
ceiling, and prohibited actions. Required stage context reserves at least 20
percent of the declared budget for target evidence and bounded expansion. A
reusable stage checkpoint is valid only when its source inputs, target
revision, resolved composition, cumulative output and evidence IDs, canonical
digests, and validation evidence still match. Inspect the target repository
before selecting optional modules or creating files.

For reentry, apply the router's `session_reentry` contract.

Use `framework/file-inventory.json` to identify and hash unchanged framework
files. Copying an unchanged file does not require loading its prose. Read only
the canonical owners and target templates selected by the installation scope,
changed facts, approval triggers, or failed validation.

## Rule References

Installation docs are derived routing surfaces. Canonical rule meanings live
in the owner document named by each entry in `framework/rule-registry.json`.
`framework/rule-ownership.md` is a generated routing map, not an independent
semantic owner.

- Context routing: `ALATYR-CONTEXT-001`
- Source-of-truth ownership: `ALATYR-SOURCE-001`
- Risk classification: `ALATYR-RISK-001`
- Approval records and protected changes: `ALATYR-APPROVAL-001`
- Current-scope action authorization: `ALATYR-AUTHORIZATION-001`
- Safety and imported-source handling: `ALATYR-SAFETY-001`,
  `ALATYR-SAFETY-002`
- Adapter separation: `ALATYR-ADAPTER-001`
- Module selection: `ALATYR-MODULE-001`
- Installed operation control surface: `ALATYR-OPERATION-001`
- Required task decomposition and implementation levels:
  `ALATYR-DECOMPOSITION-001`
- Optional subagent delegation and worker execution evidence:
  `ALATYR-DELEGATION-001`
- Project Development Model guidance intake, promotion, and bounded delivery:
  `ALATYR-KNOWLEDGE-001`
- Optional architecture knowledge and pattern discussion:
  `ALATYR-ARCHITECTURE-001`
- Optional project vocabulary and terminology lookup:
  `ALATYR-VOCABULARY-001`
- Optional target-adapted test-first development: `ALATYR-TDD-001`
- Optional externally sourced extensions: `ALATYR-EXTENSION-001`
- Optional passive dependency knowledge: `ALATYR-DEPENDENCY-001`
- Discussion diagram presentation: `ALATYR-DIAGRAM-001`
- Optional team collaboration: `ALATYR-TEAM-001`
- Lifecycle and migration evidence: `ALATYR-LIFECYCLE-001`

## Target Repository Inspection

When updating delegation or change workflows, preserve historical evidence and
reconcile active records with the current canonical owners. Worker character
ceilings apply in addition to word limits; refresh the tooling and flows
together. Analyze/Plan must not invoke an entire repair-and-completion flow.
Do not overwrite target facts, fabricate measurements or treat old receipts as
new acceptance. Follow [release migration evidence](docs/release-process.md).

Use `installer/discovery-contract.json` as the source-owned category map for
target repository discovery. The bullets below are examples and planning
prompts within those categories; they do not replace the contract.

Before creating files in the target repository, inspect:

- existing AI instruction files
- existing CODEOWNERS or equivalent file-owner metadata
- README and public docs
- architecture or design docs, decision records, documented patterns,
  boundaries, constraints, quality attributes, and architecture validation
- glossaries, terminology docs, acronym lists, data dictionaries, schemas,
  APIs, naming rules, ambiguous terms, and terminology validation
- package/build files
- source roots, languages, frameworks, comments/docstrings, public boundaries,
  documentation generators, derived references, lint and publication rules
- test directories/conventions, TDD, regressions, levels, fixtures, isolation,
  exceptions, feedback times, CI, validation commands and merge gates
- install/upgrade: for guarded test lanes, inspect evidence that excess
  discovery blocks setup and unresolved cleanup blocks retry. Report missing
  proof or non-adoption. Configuration cannot prove interception; run only
  with separate authorization.
- security, live-service, credential, and destructive-operation policies
- diagram sources, visual artifacts, and generated files
- skills, prompts, third-party assistant infrastructure, and provenance notes
- existing extension package manifests, extension catalog and lock records,
  installed-file ownership, source revisions, digests, bindings, and lifecycle
  evidence
- package-manager manifests and lockfiles, native metadata for passive Alatyr
  dependency exports, local patches/forks/workspaces, dependency knowledge
  ownership, retention, trust, applicability, and validation policy
- existing assistant bridge files, prompts, skills, gates, checker rules,
  source-access policies, operation help, routing, or chat-completion message
  templates
- existing team roles, stable IDs, names/aliases and identity mappings,
  decision authority, priority/transition policy, task backend, active work,
  claims, branch/worktree conventions, atomic-write behavior, review,
  handoffs, decisions, merge policy, retention, and privacy rules

If a target fact is missing, mark it as missing. Do not invent it.

When running from an AlatyrCore source checkout, the optional read-only command
below can prepare a typed metadata receipt without executing target code or
imported instructions:

```sh
python3 tools/alatyr.py inspect-target --target /path/to/target-repo --profile kernel
```

Treat its stdout as inventory evidence, not accepted project facts. Store the
adapted receipt at `.ai/assistant/discovery-report.json` only during an
authorized modification stage. The assistant still resolves authority,
inspects routed content, records conflicts, and gives every material finding
an explicit final disposition.

## Planning Rule

For contract-sensitive multipart changes, map existing optional `contract_work`
to target contracts/acceptance. Follow [contract-bound parts](framework/task-decomposition.md#contract-bound-work-parts)
and delegation preferences. Installation/update invents no evidence and requires
no workers.

Retain source-linked outcomes, exclusions, order and rejected substitutes: small
tasks inline; material tasks link existing proofs. Updates retain hook/guard
settings, native definitions, trust and absence. Fresh defaults grant no adoption
or authority.

Prepare an installation plan using
`installer/installation-plan-core-template.md`. Load only the selected sections
of `installer/installation-plan-template.md` when enabled optional capabilities
or unresolved target evidence require their detailed questions.

The core template owns required plan fields. For selected capabilities, load
their detailed plan sections and catalog-named canonical owners before adapting
files; the scope index below does not replace those contracts.

The plan must identify:

- target repository profile
- selected installation tier from `installer/discovery-contract.json`: start
  with the `kernel` support profile unless target evidence or the user request
  justifies `core`, `standard`, or `full`
- framework version, adapter schema version, and template version
- adapter owner, backup owner, review cadence, and CODEOWNERS or equivalent
  owner map when the target supports file ownership metadata
- supported assistants
- current logical installation scope and whether the user authorized inspect,
  modify, commit, publish, or live-external phases; installation approval and
  protected-change approval do not imply Git publication
- generated bootstrap index, compact context router, routed gate fragments,
  selected lazy profile descriptors, and human context profiles needed for
  the target
- mandatory Project Contour Sync Decision routing for every code or test
  change, with detailed support owners loaded only when impact is applicable
- target task-decomposition policy and plan template for assigning
  implementation levels, dependencies, bounded context, validation, allowed
  surfaces, and primary/worker executor decisions
- analysis-strategy index and bounded descriptors, hard-bounded problem-model
  schema/template, digest-bound active-projection schema/template, strategy
  gate, incident-family and lifecycle contract, machine-enforced-contract
  closure, continuity binding, and completion evidence; require normative
  source, enforcement, positive evidence, retained counterexample, proof
  obligation, and adversarial-review bindings when deterministic enforcement
  behavior changes; keep `direct-local`
  descriptor-free and load only one descriptor for non-trivial work
- large-task task-scale routing, packet, checkpoint, and storage needs
- worker launch/model-selection support, target delegation policy, role
  catalog, orchestration prompt, task-plan and result contracts, native worker
  definition paths, write isolation, retry/conflict fallback, privacy, and
  validation needs
- optional team-collaboration owner, structured actor/authority/priority policy,
  local identity and verification boundary, coordination backend capabilities,
  synchronization and write-conflict behavior, active-work preflight, per-task
  storage, conflict, handoff, decision, review, retention, and privacy needs
- minimal baseline needs and optional modules justified by target evidence or
  the user request
- optional Debug Mode need, owner, explicit task/session activation, expiry,
  non-canonical storage and privacy. Plan attribution, causality, lifecycle,
  materiality, claim-validation and durable-evidence bindings through the
  selected detailed template and canonical Debug Mode contract
- source-of-truth registry needs
- Project Development Model guidance owner and authority, intake and review,
  canonical-owner/freshness bindings, narrowing and exceptions, selectors,
  coverage, packet limits, contradictions, supersession, retention, redaction
  and paired reuse evidence
- optional consistency-map need, fact-ID strategy, relationship coverage, and
  staleness owner
- optional architecture-knowledge owner, compact catalog, pattern/area docs,
  evidence revision, decision authority, and validation needs
- optional code-documentation owner, bounded source-set conventions and
  profiles, style acceptance, fact ownership, generator, output/publication
  policy, validation and adapted skill
- optional project-vocabulary owner, decision authority, compact catalog,
  scoped term records, aliases, acronyms, ambiguity, normalization policy,
  data-dictionary links, validation, and adapted skill needs
- optional test-first owner, authority, module state, recommendation behavior,
  activation triggers, modes, levels, commands, isolation, exceptions,
  RED/GREEN/refactor evidence, validation, and adapted skill needs
- optional extensions need, owner, source-access policy, catalog and lock,
  immutable source and digest evidence, compatibility, target bindings,
  permissions, approval, installed-file ownership, update, and removal needs
- optional dependency-knowledge need, owner, ecosystems and lockfiles, native
  exports, exact artifact identity, trust, semantic state, deviations,
  retention, bounded routing, synchronization, explanation, impact and validation
- optional workspace-mode need, workspace identity, active adapter, proposed
  application/framework/library/skeleton/dependency/workspace perspectives,
  shared root support, per-mode context, user decision authority, selection
  ambiguity, maintenance cost, and validation needs
- task-specific maturity and bridge capability needs
- diagram discussion, source/visual ownership, portable ASCII layout/width,
  per-assistant rich presentation, capability expiry/review triggers, captured-result
  evidence, and stale-view evidence needs
- optional scaffolding plan, selected `kernel`, `core`, `standard`, or `full` support
  profile, and explicit dependency-closed `--enable-module` set, if any
- matching `kernel`, `core`, `standard`, or `complete` framework pack, including any
  enabled-module expansion that the smallest matching pack does not cover
- migration diff, adapter output contract, AI infrastructure inventory and
  recommendation reports, and effectiveness report needs
- selected Debug Mode surfaces and checks from the canonical capability
  closure, including post-install/update guidance
- AI infrastructure router/item, recommendation, and adaptation-record needs
- target development-evidence index, owner, retention/privacy policy, and lazy
  capture needs when recommendations should learn from recurring project work
- durable engineering-evidence owner, retained storage and redaction policy,
  external-contribution boundary, compact index, lazy capture, versioned
  binding state/lineage, and validation
- files to create, adapt, preserve, or skip
- framework core versus target adapter decisions
- target validation plan
- approvals needed
- unresolved facts and residual risk

## Approval Rule

Apply `ALATYR-APPROVAL-001` with the target adapter's approval policy.
Protected categories are classified through `ALATYR-RISK-001`,
`ALATYR-SAFETY-001`, and `ALATYR-SAFETY-002`.

Preferred approval format:

```text
APPROVE ALATYR INSTALLATION: <installation-id>
```

Fresh installations that do not overwrite existing target instructions and do
not touch protected target behavior may be applied after the plan when the
programmer explicitly asked for installation.

When approval is scoped to files or a reusable plan, create an explicitly
selected machine-readable record from
`.ai/assistant/approvals/approval-record-template.json`. Bind it to the
approved Git diff base and verify the complete changed path set before final
evidence.
For an activated change package, also record allowed fact IDs, architecture
areas, behavior categories, excluded semantic effects, and permitted external
effects. Reapproval is required for protected semantic or path expansion.

## Installation Shape

In a typical target repository:

1. Create or adapt `AGENTS.md`. Add `AI_ASSISTANTS.md` only when the selected
   support profile or an explicitly selected assistant surface includes it.
2. Create or preserve `CODEOWNERS` or an equivalent owner map when the target
   repository uses file ownership metadata.
3. Create `.ai/alatyr.yaml` or an equivalent manifest.
   Create `.ai/assistant/installation-state.json` or an equivalent
   machine-readable transition record. Start at `scaffolded`; record every
   later transition with operation, revision, current-scope authorization,
   approval evidence when applicable, validation result, and time. Never mark
   `accepted` without a continuous transition history and passed strict
   validation for the current branch and revision.
   For an older adapter that has no transition record, start at `staged` with
   `legacy-migration-baseline` and record that prior history is unavailable;
   do not invent a historical scaffold or acceptance event.
4. Create `.ai/README.md` to explain target ownership contours.
5. Copy or adapt the selected portable framework pack into `.ai/framework`.
   Record `framework.pack` in the manifest. Preserve the pack-projected rule
   registry, ownership map, and file inventory; use `complete` when all
   `framework/*.md` and JSON files are installed.
6. Create `.ai/project/contour.md` and target project source-of-truth docs.
   Apply the [target-owned identity boundary](framework/project-adapter-contract.md#target-owned-project-identity)
   during installation and updates; do not carry names or facts from unrelated
   projects into target support or assistant responses.
   For `core` or broader, create the Project Development Model guidance policy,
   empty compact index, promotion directory, and route-shard directory. Resolve target owner, decision
   authority, accepted guidance kinds, canonical owner registry, freshness,
   target-owned narrowing and exception semantics, coverage gaps, retention,
   redaction, and packet limits. Do not promote historical evidence during
   installation or treat an arbitrary human message as a decision-owner
   directive.
   For `core` or broader, create
   `.ai/project/engineering-evidence/README.md` and `index.json` for the core
   capture decision. Resolve the target owner, retained
   storage mode, redaction policy, external-contribution boundary, and access
   path. Start empty unless bounded historical records were explicitly
   validated.
   When AI recommendations should use cross-task patterns, add the compact
   `.ai/project/development-evidence.json` index with target owner and retention
   policy. Do not seed it with guessed history or raw conversations.
   Add `.ai/project/consistency-map.json` only when bounded relationship
   routing is enabled and target evidence can support it.
   Add `.ai/project/architecture/README.md` and
   `.ai/project/architecture/catalog.json` only when architecture knowledge is
   enabled. Derive states and evidence from the target; do not infer accepted
   architecture from implementation frequency.
   Add `.ai/project/vocabulary/README.md`, `catalog.json`, `terms.json`, and
   `data-dictionary-links.json` only when project vocabulary is enabled.
   Derive records from target evidence, preserve scoped meanings, and keep
   observed or proposed terms unaccepted until target authority decides.
   Add `.ai/project/testing/README.md` and `test-first-policy.json` only when
   test-first development is assessed or enabled. Follow its canonical owner
   for `execution_contract`, policy/coverage ownership, timing, command effects,
   suite selection and evidence. Enablement grants no execution permission.
   For recurring or uncertain defects, assess optional `repair_review` with
   the target owner. Preserve explicit opt-outs and historical evidence; do not
   enable it without real full-flow commands and reviewed fixture boundaries.
   Schema-2 qualification is a separate target-owned adoption decision; report
   source availability, installation, enablement and exercised evidence
   separately. Never synthesize historical observations during an update.
   Execution-contract-3 selection and timing controls require a separate
   target-owned adoption decision. Install conditional
   `framework/test-execution-selection.md` guidance when adopted; bind exact
   requested/discovered/executed identities and observed qualification windows
   to real result artifacts. Preserve readable version-2 records as legacy
   evidence, not proof of newly activated controls.
   Harness prerequisites and historical qualification review are separately
   adopted controls, never implicit setup or fresh acceptance.
   Add `.ai/project/team-policy.json` and its human-oriented
   `.ai/project/team-operating-model.md` only when team collaboration is
   enabled. Derive actors, aliases, authority, priorities, review, transitions,
   backend, identity verification, retention, and privacy from target evidence.
   Add `.ai/project/workspace-modes/catalog.json`, optional shared root
   support, and one directory per actual mode only when workspace roles require
   distinct context. Propose zero or more evidence-bound modes after
   inspection, but keep them proposed until a separate user decision accepts
   them. Installation approval is not mode acceptance.
   Apply `framework/support-information.md#topic-layout-and-legacy-refactoring`
   to produced project docs and evidence-backed legacy refactor proposals.
   Existing canonical docs may stay outside `.ai/`; installation approval does
   not authorize an unrelated documentation restructuring.
7. Create `kernel` surfaces: `.ai/assistant/contour.md`, hash-bound bootstrap,
   compact router, recursive framework/project/assistant `context-index.json`
   trees, projected codebook, context-packet template, continuity policy/
   overlay/flow/gate/packet, routed gates, lazy context/module/maturity
   profiles, and minimal workflows/gates. Add the operation catalog and compact
   operation index only with `standard` or an enabling module. Add the bridge
   capability matrix, projected assistant-capability index, and exactly the
   generic plus explicitly selected schema-6 records only when an enabled
   module requires those surfaces. For every selected
   assistant, record the exact runtime, instruction entry path, competing
   sources, toggle/configuration state, observed loading, skills, client
   permissions, model provider, context-cache mode and client exposure,
   context-compaction behavior and recovery signals, diagrams, delegation,
   and freshness evidence. Keep unknown
   runtime facts unknown and keep client permissions separate from Alatyr
   authorization. Keep the catalog outside routine routing and resolve exact
   aliases through the compact index. Include the
   project-knowledge routing descriptor, flow, gate, operation/help entries,
   promotion and route-shard templates, semantic-guidance receipt fields, and
   mapped/known-gap/unknown coverage in every accepted core profile. Keep route
   shards lazy.
   Initialize the bounded `.ai/assistant/active-tasks.json` and task-closure
   template. Preserve work; migrate active models/projections to 7/5 and retain
   reviewed closed-task witnesses per
   [task evidence](framework/task-decomposition.md#active-task-selection).
   Missing history, authority and complaint outcomes stay unresolved, never
   fabricated; schema-4/5/6 history remains historical evidence. Hypothesis-driven
   work needs evidence-linked probes; do not fabricate observations during
   migration. Reconcile conditional challenges, revisions and knowledge-query
   guidance with verified tooling, without adding routine bootstrap reads.
   Derive codebook schemas from the installed index; reconcile manifest/router
   before bootstrap regeneration. Never reuse stale declarations.
   Preserve stable-prefix-first context order for every surface. Use provider
   cache controls only when the exact selected client exposes them, and require
   observed host/provider telemetry before reporting cache hits or exact
   savings. Bounded context routing remains the fallback and cached tokens do
   not reduce the context budget.
   Generate recursive indexes from the exact projected installation: every
   installed routable file appears once, child indexes form an acyclic
   single-parent tree within the configured depth, and word estimates and
   digests match installed bytes. Resolve the small core codebook preload into
   the bootstrap; keep domain shards lazy and retain canonical prose fallback.
   Neither an index nor a semantic term becomes a source of truth.
   Install `.ai/assistant/tools/alatyr_delegate.py` and validation-contract
   schema version 2. Resolve source explicitly through `--framework-source`,
   `ALATYR_CORE`, `.ai/local/framework-source`, or Git-common
   `alatyr/framework-source`; fail closed and keep workstation paths uncommitted.
   Record `framework.source_commit` from Git evidence, distinguish tooling from
   candidates, and bind typed upgrade routes per [lifecycle](framework/lifecycle.md).
   Review the ordinary default validation invocation separately: propose
   `default_route` evidence only when its canonical execution policy and reviewed
   input inventory exist. Preserve absent adoption as unverified, never replace
   the default with a passing corrective override. For worker use, verify actual
   assignment/start/resume semantics and propose required dispatch evidence only
   with a verified selected-client protocol. No new control is silently enabled.
   Apply continuity's new-worktree prerequisite, reviewed-handoff and exact-recovery
   rules before continuation; missing evidence stays blocked.
   Adapt `.ai/project/support-policy.json` from target evidence. Rebuild the
   optional consistency reverse index and support-generation index after their
   owners are final, then generate `.ai/support-state.json` last. Do not include
   ignored local files or treat the resulting digests as semantic validation.
   When team collaboration is enabled, route `team-active` through
   `.ai/assistant/team/context-overlay.json`. Check only the compact active-work
   index before state-changing operations and keep full team state outside
   routine bootstrap.
   When change packages are enabled, add the lazy `change-package` overlay and
   compact index plus its index-shard template; initialize root `shards` empty,
   bind later shards by path/SHA-256/count, and do not load package records for
   ordinary tasks.
   Add the `extension-request` intent overlay when extension inspection or
   lifecycle management is supported. Keep extension items and unrelated lock
   entries outside routine bootstrap.
8. Add bridge files only for assistants the target uses. Inspect native and
   compatibility instruction paths before choosing a bridge. Preserve target
   Junie/Cline/Kiro/OpenCode/SourceCraft configuration, use `GIGACODE.md` for
   GigaCode, use `.rules` for Zed Agent's first-match route, and treat Roo Code
   only as archived legacy compatibility.
9. Add installed-operation, operation-help, automatic operation-routing,
   read-only adapter-health, risk-gated pre-change preview,
   diagram-discussion flow, ASCII layout template, and presentation template
   when the diagrams module is enabled,
   architecture-assistance flow, pattern/area/result templates, and lazy
   architecture intent routing when architecture knowledge is enabled,
   test-first configuration/change flows, policy intent, gate, evidence
   template, and adapted skill when test-first development is enabled or under
   explicit configuration review,
   extension catalog and lock, lifecycle flow, gate, review and lifecycle
   templates when optional extensions are supported,
   workspace-mode catalog, root descriptor, per-mode authoring template,
   intent, flow, gate, suggestion, preflight, and operation when optional
   workspace modes are enabled,
   AI-infrastructure-inventory, AI-infrastructure-recommendation, adapter output contracts, source-access
   policy, prompt-injection policy, human and machine-readable approval-record
   templates,
   migration-note template, effectiveness-report template, blueprint-creation,
   adapter-recheck, large-task orchestration and operation-packet templates,
   subagent delegation policy, worker role catalog/prompts, delegated-
   execution overlay, flow, native-binding authoring, execution-plan, packet,
   and normalized-result templates when delegation is enabled,
   change-package flow, machine record, redacted report, root index, and bounded
   index-shard template when coherent material-change evidence is needed,
   durable engineering-evidence task-scale overlay, capture flow, gate, and
   machine record template and contract version as lazy required-core
   finalization surfaces,
   optional Debug Mode project index/records, task-scale overlay, operation,
   flow, gate, machine record, compact summary, structured architectural-
   impact classification, versioned attribution, hypothesis replacement chain,
   durable evidence decision/reference checks, and repository-binding lineage
   when selected with its dependency closure,
   and
   Always deliver the post-install or post-update chat handoff as operation
   output. Add reusable post-install/update chat-message templates only when
   the target wants post-install operation requests or AI infrastructure
   adaptation.
   Add the AI infrastructure router, recommendation flow/report, and
   adaptation-record template when the target needs routed item selection,
   evidence-based suggestions, or imported-item provenance evidence. Add the
   lazy development-evidence capture flow with the pattern index; target
   evidence must not directly change `.ai/framework` or portable rules.
   When team collaboration is enabled, add `.ai/.gitignore`, registry metadata,
   compact active-work index, backend contract, task-record template, identity/
   task/handoff/decision/review flows, team gate, adapted skill, and identity/
   checkpoint/handoff/decision templates. Initialize task storage and the index
   empty unless active target tasks are explicitly reviewed. Never overwrite
   active records or copy a local actor selection from source templates.
10. Add skills, prompts, diagrams, and deterministic checks only when useful
   for the target, after adapting them to target rules and recording source or
   provenance when applicable. Route AI infrastructure through target item IDs
   and keep unresolved permissions, gates, validation, or output contracts
   blocked.
11. Run existing target validation. With source tooling, `finalize-support`
   converges approval/package indexes, entry/bootstrap/context projections and
   support state, then runs canonical validation. Bind material current changes
   to the diff base, selected approvals and, when enabled, the change package.
   Task completion also requires task ID, independent class and
   `--require-task-acceptance`; adapter health is not closure. Optional
   [authoring preflight](docs/workflow-efficiency.md) never grants acceptance.
12. Apply the durable engineering-evidence decision. Capture reusable material
   installation knowledge when triggered and authorized, or report a specific
   skip/block reason. When Debug Mode was active, use reciprocal Debug session
   IDs and shared task lineage; otherwise keep the Debug link list empty.
13. Route reusable guidance through the project-knowledge disposition gate.
   Engineering discoveries require evidence and target-authorized review.
   Direct directives require verified authority and a durable decision
   reference. Only target-authorized acceptance plus a canonical owner update
   may create a current route entry; otherwise preserve the item as proposed,
   rejected, deferred, unresolved, or historical. Keep adoption `enabled-empty`
   until reviewed route entries exist, and claim `reuse-observed` only from
   explicit later-task delivery evidence.
14. If Debug Mode is enabled for the installation operation by an explicit
   current-scope request, capture only normalized material events and finalize
   or expire that record. Module installation alone does not activate it.
15. When effectiveness measurement is enabled, add evidence-qualified human
   attention and observed-only executor-time reporting, delayed-outcome and
   adapter-maintenance authoring templates. Do not fabricate historical timing,
   later outcomes, or maintenance cost.
16. Report files changed, validation run, skipped checks, approvals, knowledge
   promotion/routing disposition, and
   residual risk.

## Post-Install Operations

Before adapter work, follow [worktree routing](docs/collaboration-worktrees.md).

After installation, use
`installer/installed-operation-request-template.md` when asking an assistant to
operate the installed target adapter. Typical requests include blueprint
creation or repair, adapter recheck after framework updates, drift review,
blueprint-driven product changes, project-knowledge lookup/promotion/revalidation,
architecture and pattern discussion, diagram discussion, team coordination,
AI infrastructure recommendation, and skill
adaptation, extension inspection and lifecycle management, or explicit Debug
Mode activation/status/finalization/comparison. Include Allowed actions
when the request should be limited to `read-only`, `docs-only`,
`adapter-only`, `code-and-tests`, or `full-with-approval`.

Always deliver a chat handoff: name the compact bootstrap, resolved semantic
preload and recursive contour navigation, not support-directory loading.
Post-update handoffs also name rebuilt index/codebook surfaces and unresolved
fallbacks or stale entries. Reusable message templates are optional; delivery
is not.

For help, command questions or unclear actions, show the target's installed
operation menu; never invent a CLI command.

Accept `Alatyr` as the conversational entry, `Alatyr status` or `Alatyr doctor`
as read-only health requests, and clear ordinary requests without an operation
ID. Resolve exact IDs and aliases through the compact operation index; load
the full catalog and module profile only for ambiguity or repair. Preview
changes only for changed-fact risk, protected scope, boundary crossing,
external effects or unclear allowed actions. A preview grants no approval.

When workspace modes are enabled, route `Alatyr modes`, `Alatyr suggest modes`,
`Alatyr mode <id>`, `Alatyr define mode` and `Alatyr accept mode <id>` through
the workspace-mode operation. Suggestions stay proposed. Modes may narrow
context and actions, never activate nested adapters or grant approval, write
scope, permissions, authority, tools or gate bypass.

When Debug Mode is enabled, `Enable Alatyr Debug Mode for this task` starts one
explicit task-local record; `Alatyr debug status`, `Alatyr debug checkpoint`,
`Alatyr debug summary`, `Disable Alatyr Debug Mode`, and `Alatyr compare debug`
route through the canonical operation catalog. Activation grants only allowed
debug evidence writes and expires with the logical scope. It never authorizes
implementation, commit, push, publication, or live effects.
Schema-version-5 records distinguish phase completion from full-task
completion and close every reusable candidate through promotion, engineering
evidence, a canonical owner, rejection, or a blocker. Related implementation
starts a separately authorized continuation rather than extending a completed
analysis record.

New installs use enabled procedural/observe [lifecycle delivery](docs/assistant-lifecycle-hooks.md).
Before projection, use its read-only `setup-plan` for approved local setup:
unverified evidence, zero reminders, native trust and procedural fallback.
Retain update settings/absence; policy demonstrates no interception.
Report `lifecycle-checkpoint guard-status` (or health `guard_activation`) after
installation/update. Distinguish absent, disabled, procedural, observe-only and
configured checkpoints; preserve opt-outs and never infer exercised interception.

When delegation is enabled, keep the critical path primary-owned and dispatch
bounded independent sidecars under target policy. Record per-surface freshness,
role/model bindings, exact client/runtime, dispatch mode, worker-definition
format and paths, write/tool limits, background/nested behavior, execution
tree, cumulative worker/context/result/summary/retry budgets, overlap,
cancellation, fallback, privacy, validation and primary convergence.
Only a verified coordinator inside a hash-bound branch envelope may dispatch
read-only depth-two children; it returns a measured, hash-bound summary
checkpoint. Branch authorization stays primary-owned and is rechecked before
integration, commit, publication or live effects. Native definitions require
verified surface support and remain thin bindings to target policy, role,
packet, machine result, envelope/checkpoint, tree and validation. Fall back
from unavailable models; never report an unobserved model as used.

For ongoing exchange, preserve independent-session boundaries and follow
[parent-scoped communication](framework/subagent-delegation.md#parent-scoped-communication).
Update the worker flow/prompt during controlled migration. Do not create or
enable runtime channels automatically, copy live state between sessions, or
claim native messaging support without current capability evidence.

When the target enables diagrams, `Alatyr diagram`, `show as a diagram`, and
equivalent target-language requests route to `diagram-discussion`. Installation
must always provide the portable ASCII baseline and record each supported
assistant's native-inline syntax and artifact-presentation capability, client
version, verification time, expiry or review triggers, and evidence in its
indexed surface record. It must also define classification,
redaction, external-renderer, artifact storage/retention, stable diagram ID,
and revision-lineage behavior rather than assuming one client behavior for all
surfaces.

When the target enables architecture knowledge, `Alatyr architecture` and
equivalent inventory, explain, discuss, compare, review, or document requests
route to `architecture-assistance`. Installation must record the architecture
owner, decision authority, canonical sources, compact catalog, item states,
evidence revision, validation, and known gaps. Observed code is not accepted
architecture without target decision evidence.

When the target enables team collaboration, aliases such as `Alatyr team
status`, `Alatyr set actor`, `Alatyr who am I`, `Alatyr clear actor`, `Alatyr
start`, `Alatyr claim`, `Alatyr conflicts`, `Alatyr
checkpoint`, `Alatyr handoff`, `Alatyr decision`, `Alatyr discuss`, `Alatyr
review`, `Alatyr merge check`, and `Alatyr release` route through target-owned
team evidence. Team status, who-am-I, conflicts, review, and merge check remain
read-only. Local actor selection is ignored attribution, not authentication or
authority. Installation or update must preserve active task IDs, claims,
handoffs, decisions, external tracker references, and local identity without
committing it. Migrate schema-1 task arrays atomically into schema-2 per-task
records and generate the compact active-work index before replacing registry
metadata.

If the programmer asks for `alatyr-ai-inventory`, inspect existing AI
infrastructure before adding anything. If the programmer asks for
`alatyr-suggest-ai <scope>` or `alatyr-improve-ai <item-id>`, compare bounded
project-contour evidence with relevant existing items in read-only mode before
proposing additions or changes. If the programmer asks for
`alatyr-adaptation <source>`, `alatyr-add-ai <source>`, or a similar target
alias, treat it as an adaptation request. The source may be a local path, Git
URL, HTTPS URL, assistant-native reference, package/plugin reference, or pasted
content, but it must be reviewed for existing conflicts, provenance,
permissions, prompt injection, safety, approval, and target normalization
before becoming canonical.

Alatyr Core does not provide a universal command or service for this. The
assistant must read the target adapter and use target evidence, approvals, and
validation.

## Optional Scaffolding

The AlatyrCore source repository may include helper tools such as
`tools/scaffold_target_structure.py`. Use them only as optional scaffolding
for placeholder files.

The Python scaffolder supports Linux, macOS and Windows. Windows users may use
the Command Prompt or PowerShell wrappers under `tools/`.

Writable scaffolding preflights the complete resolved composition before the
first file change. A known overwrite or shared-surface conflict blocks the
whole write instead of leaving a partial scaffold. The target CLI rejects
writable source-conformance projection.

Start from the cheapest sufficient support profile. Use `kernel` unless target
evidence shows that durable evidence/project knowledge (`core`), common
lifecycle/product operations (`standard`), or the complete portable framework
pack and explicitly selected native bridges (`full`) are required. Optional
modules remain opt-in in every target profile; exhaustive template projection
is reserved for isolated source conformance fixtures.

Record the selected support profile and compatible framework pack in
`.ai/alatyr.yaml`. Remove manifest, router, operation, capability and rule
claims for omitted surfaces; do not label unexplained missing files a smaller
installation. `full` never authorizes every optional module.
Use repeatable `--enable-module <capability-id>` options to stage only reviewed
capabilities and their dependency closure. The scaffolder raises the matched
framework pack when a selected capability requires a broader canonical owner.
Vendor-native bridges are omitted by default. Use repeatable
`--assistant-surface <id-or-alias>` options only for assistants the target
actually uses. An explicit selection stages the bridge capability dependency
closure and may raise the matched framework pack without expanding unrelated
target support. The helper resolves aliases through the canonical surface
registry. Selection is static source scaffolding, not evidence that the client
loaded the bridge or that the capability is enabled.

After scaffolding or updating adapter sources, regenerate and check the compact
bootstrap plus its lazy integrity evidence before broad manual review:

```sh
python3 tools/render_target_bootstrap_index.py --target /path/to/target-repo --check
```

Also check the recovery entry packet:

```sh
python3 tools/render_target_entry_packet.py --target /path/to/target-repo --check
```

On Windows use `tools\alatyr.cmd render-entry` or
`tools\alatyr.ps1 render-entry` when the target exposes those wrappers. The
entry packet records recovery routes, session-continuity handling, installed
profile files, gate fragments, operation routes when installed, allowed-action
modes, and support-delta entry points. It is not routine first-use context. If selected for recovery or audit
and missing or stale, repair it before trusting help, module, or context-profile
summaries.

Scaffolding alone is not installation. Target inspection, planning, approval
gates, adapter rewriting, validation, logical integrity review and final
evidence remain required.

## Conversational Framework Update

Install continuity policy 5, delegate and plan-bound checkpoints together.
Record `staged` before editing accepted adapters; peers reconcile after acceptance.
Preserve baselines; rebuild used plans with source, routing and expiry bindings.
Keep observations session-local. Uninformed sessions need explicit recheck/restart.
See [session continuity](framework/session-continuity.md#active-session-freshness).

Preserve optional task-question requests during updates. Refresh canonical
tooling before accepting `question_binding`; rebind to the current registered
model and probe instead of rewriting old evidence. This capability adds no
default task discovery, bootstrap load or installation requirement.

For presence, apply the [target flow](templates/target/.ai/assistant/flows/session-presence.flow.md):
new accepted installs default to discovery/own-entry housekeeping; preserve
existing choices, refresh projections from installed policy, and leave live
entries untouched. Verify helper availability or record unavailable cooperation.

In an installed repository, `update Alatyr` is an assistant request for one
target-aware update operation. It authorizes inspection and modification of
the installed adapter for that current logical scope, but not commit, push,
deployment, protected changes without approval, or unrelated project work.
The assistant should assess impact, preserve target-owned facts, apply the
migration, rebuild deterministic projections, run staged strict validation,
record acceptance, and rerun final strict acceptance on the resulting branch
and revision. It should finish with accepted evidence or an exact blocker; the
user should not need to repeat the request merely to make the adapter coherent.

`assess Alatyr update` and `recheck Alatyr update` are read-only unless repair
is explicitly requested. The source helper below produces assessment evidence
only and must never be reported as an applied update.

## Optional Migration-First Upgrade Assessment

Before changing an installed adapter, a maintainer may generate source
migration and current-state structural evidence into an explicit scratch
directory:

```sh
python3 tools/alatyr.py assess-upgrade --target /path/to/target-repo --framework-source . --output-dir tmp/upgrade-assessment
```

On Windows use `tools\alatyr.cmd` or `tools\alatyr.ps1` with the same command
arguments. The assessment does not install or update Alatyr. Review its
`upgrade-impact.json` first, then load only the selected changed rules,
canonical sources, target surfaces, local deviations, enabled modules, and
validation findings. Prepare a target migration note and approval scope before
applying approved changes separately.

After the target-aware migration and accepted-state transition, the source
checkout can provide a deterministic final verification gate:

```sh
python3 tools/alatyr.py verify-upgrade --target /path/to/target-repo --framework-source . --migration-diff tmp/upgrade-assessment/migration-report.md --output tmp/upgrade-verification.json --diff-ref PRE_UPDATE_COMMIT --approval-record /path/to/target-repo/.ai/assistant/approvals/upgrade-approval.json
```

The verifier is read-only apart from its explicit report path. It requires
acceptance phase, full validation scope, complete approval-archive coverage,
an accepted installation state, no active placeholders, and an acceptance-
eligible report bound to the observed branch and revision. `--diff-ref` must
identify the pre-update Git base, and each `--approval-record` must identify an
approval record for the current update scope. Repeat `--approval-record` when
the accepted scope uses more than one record.

Change-package enforcement follows the target's enabled capability; disabled
targets need no fabricated package. Preserve legacy evidence unchanged. When
explicitly reviewed and approved, the source verifier accepts
`--historical-evidence-index .ai/assistant/historical-evidence-index.json` for
digest-bound non-authoritative classifications, as described in the
[validator reference](tools/README.md#target-adapter-validator). This never
waives selected current approvals, current scope, original outcomes or closure
checks. An unresolved update remains staged, not accepted.

## Optional Target Adapter Validation

After installation or update, a maintainer may use the source helper
`tools/validate_target_adapter.py` to check an installed target adapter for
machine-detectable structural drift:

```sh
python3 -m pip install -r requirements.txt
```

The dependencies provide standards-compliant YAML parsing and JSON Schema
validation for source tooling; they are not target-project runtime
dependencies.

```sh
python3 tools/validate_target_adapter.py --target /path/to/target-repo
python3 tools/validate_target_adapter.py --target /path/to/target-repo --framework-source /path/to/AlatyrCore
python3 tools/validate_target_adapter.py --target /path/to/target-repo --json --output tmp/alatyr-adapter-report.json
python3 tools/validate_target_adapter.py --target /path/to/target-repo --diff-ref origin/main --approval-record .ai/assistant/approvals/change-approval.json --enforce-approval-scope
python3 tools/validate_target_adapter.py --target /path/to/target-repo --change-package .ai/assistant/change-packages/change-package.json --enforce-change-package
python3 tools/validate_target_adapter.py --target /path/to/target-repo --framework-source /path/to/AlatyrCore --migration-diff /path/to/migration-report.md
python3 tools/validate_target_adapter.py --target /path/to/target-repo --validation-phase migration-staging
python3 tools/validate_target_adapter.py --target /path/to/target-repo --validation-phase acceptance
python3 tools/validate_target_adapter.py --target /path/to/target-repo --validation-scope changed --diff-ref HEAD~1
python3 tools/validate_target_adapter.py --target /path/to/target-repo --validation-scope changed --diff-ref HEAD~1 --approval-archive-mode changed
python3 tools/alatyr.py archive-approvals --target /path/to/target-repo
python3 tools/alatyr.py suggest-knowledge --target /path/to/target-repo
```

The changed validation scope is a bounded development-loop check and cannot
produce final acceptance evidence. Always rerun the default full scope before
accepting an installation or update.

Declare target-local entry points in `.ai/assistant/validation-contract.json`:
adapter health, current-change validation and complete archive audit. Classify
coverage as canonical delegation, target-equivalent, structural-only or manual.
Require the binding and result evidence before claiming canonical acceptance.
The [adapter contract](framework/project-adapter-contract.md#adapter-must-provide)
owns delegate requirements: a direct invocation, correct operation, one target
root, shipped-parser-compatible arguments and matching executable semantics.
A path mention or different operation is not delegation. Complete only absent
runtime bindings in prefixes; never repair supplied arguments or invent a
parallel parser. Exact long-option spelling prevents abbreviated replacement
or duplication. Verify parser parity and stricter contract rules independently.

Large approval histories may be stored under monthly archive directories. The
archive index lets routine changed-scope validation verify unchanged shards by
digest and deep-check only changed records. Full acceptance and explicit
archive audit still inspect the complete history. The knowledge-suggestion
helper is read-only: repeated completed-package summaries are candidates for
owner review, never automatic project knowledge.

Windows users may run the same helper through `py -3` or the provided
Command Prompt and PowerShell wrappers under `tools/`.

`migration-staging` is an intermediate adaptation check. It reports unresolved
active placeholders and always remains non-accepting even when it exits zero.
The default `acceptance` phase rejects those placeholders. Final update
evidence must name the checked-out branch and revision, show manifest/module-
profile agreement, and come from acceptance validation on that same state.
Validation of one branch does not establish that another branch is updated.
For an applying update, run this strict contract once while the state remains
`staged`, record the accepted transition only after that clean pre-acceptance
result, refresh affected projections, then run it again. Only the final
accepted-state report may complete the operation.

This validator can check generated bootstrap and routed-gate drift, router
  references, enabled-module contracts, manifest/module-profile agreement, and
  live enabled-capability placeholders without running every optional module
check. It can also inspect exact registry Fact Type to consistency-map node
coverage, semantic routing context, consistency-map and AI infrastructure
router contracts when enabled, unresolved placeholders and stale enabled-
module claims on live support surfaces, and composed semantic context budgets,
absolute local path leakage, stale checker claims, manifest fields,
target-local checker coverage, advisory legacy approval scope, and strict
complete changed-path enforcement through explicitly selected JSON records
bound to a supplied Git diff. It also checks optional framework baseline drift,
active root-index and explicitly selected change-package refs, incident
lineage, problem-model binding, failed-gate/lifecycle state, hashes, declared
semantic/path scope, companion decisions, correction impact, changed unbound
package plans, provenance strength, and migration-
diff evidence when supplied. Its JSON is current-state structural evidence, not
proof of historical actions. It does not inspect target business truth,
approve protected changes, replace target validation, or replace assistant
logical integrity review. Problem-model validation can prove that declared
machine-contract closure references exist; an adversarial reviewer must still
derive counterexamples from the canonical requirement rather than trust the
implementation's own positive fixture.

## Rejection Criteria

Reject or stop when:

- the assistant has not inspected the target repository
- the plan copies project facts from another repository
- the plan copies source commands, scripts, CI jobs, test folders, fixtures,
  security policies, diagram tooling, lifecycle notes, or adapter owner facts
  as framework core
- target adapter files contain placeholders after the assistant claims
  installation is complete
- existing target AI instructions would be overwritten without approval
- target validation is claimed without evidence
- an explicit `update Alatyr` request is reported complete after assessment,
  migration staging, or file copying without final acceptance eligibility
- an accepted post-update handoff tells the user to request another generic
  recheck instead of having completed convergence in the update operation
