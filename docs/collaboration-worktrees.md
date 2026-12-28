# Worktree Collaboration Helpers

These optional source tools support the canonical
[continuity rule](../framework/session-continuity.md). They do not install,
upgrade, authorize, lock or deploy a project. Commands below are illustrative;
replace target paths, IDs and observation values with reviewed target evidence.
Use `python` on Windows with a supported Python environment.

## Start A Worktree

```sh
python3 tools/alatyr.py worktree-preflight --target /path/to/target-repo --framework-source . --task-id TASK_ID --require-ready
```

With a task ID, this check validates the index and reads only that task's
model, handoff and applicable prerequisites. It does not replace cooperation,
dependency or full adapter checks. Use `--full-inventory` for all bindings.
Exit 0 means prerequisites are available for context review, not acceptance. With
`--require-ready`, unresolved prerequisites return 1; invalid input returns 2.

When `.ai/alatyr.yaml` declares `branch_policy.alatyr_development_branch`, the
preflight also verifies that the current checkout is that branch. If the branch
is registered in a worktree, use that worktree only after confirming it is still
this repository's worktree root with that branch checked out. An existing empty
directory or unrelated checkout at the old path is not a usable replacement. A
detached historical checkout is read-only for adapter work unless release/tag
inspection explicitly passes `--allow-detached`. A passing sibling worktree does
not make the active checkout current. Strict routing holds an absent canonical
branch. A redirect reports a stale or diverged destination against locally
recorded upstream evidence. It does not fetch, inspect the destination's dirty
paths, or prove remote freshness.

Inspect worktree metadata before assuming a branch is available:

```sh
git worktree list --porcelain
git worktree prune --dry-run
```

Do not run `git worktree prune`, switch branches, or reset dirty product files
automatically. Report the stale path or missing registration and require an
explicit owner action.

Source selection precedence is explicit `--framework-source`, `ALATYR_CORE`,
worktree `.ai/local/framework-source`, then an explicitly configured
`alatyr/framework-source` file below `git rev-parse --git-common-dir`. A relative
common locator resolves from its containing `alatyr` directory. Invalid selected
configuration fails closed. Keep all workstation locators uncommitted. This
shares a tooling location only, not an active nested adapter or compatibility
decision. Separate clones need their own configuration.
When a full `framework.source_commit` pin is declared, guarded writes also
require that producer HEAD, not just matching version labels. This confirms
revision identity, not clean producer bytes. Use explicit migration staging
for a reviewed tooling transition.

## Retain And Recover Active Evidence

```sh
python3 tools/alatyr.py publish-task --target /path/to/target-repo --task-id TASK_ID --draft .ai/.runtime/drafts/task.json --retention-review REVIEW_REFERENCE
python3 tools/alatyr.py restore-task --target /path/to/target-repo --task-id TASK_ID
```

Preview first; add `--write` only with current authorization. Publication retains
reviewed model/projection bytes under `.ai/assistant/task-evidence/<task-id>/<sha>/`
and binds `analysis_handoff` in the active header. Every updated handoff needs a
new explicit retention review. This does not automatically detect secrets; do
not retain raw chat, private reasoning or unsafe payloads.

Commit the reviewed handoff and header together using separate current-scope
commit/push authorization. A linked worktree then has the same evidence.
Digest-bound analysis artifacts must also be retainable and committed with the
handoff. Ignored probe inputs/results block retention: explicitly move reviewed
evidence to durable target-owned paths and revise bindings first. The helper
does not copy, sanitize or rewrite these artifacts automatically.
`restore-task` restores only the registered bytes to ignored runtime paths;
changed digests, wrong identities and conflicting postimages fail. Missing
unretained evidence must be recovered from its actual origin or handled through
an explicit successor decision, never invented. A selected task needs runtime
rehydration and renewed authorization/freshness review. Foreign active witnesses
retain current schema and source checks; closed historical exemptions do not
apply. Full validation remains mandatory where the target requires it.

## Read-Only Handoff

For orientation only, `python3 tools/alatyr.py status --target . --triage --json`
reads bounded task and team headers and compares producer/installed tooling.
It does not run validation. Unknown counts are not zeros. A successful read
does not mean health, acceptance or permission. Use ordinary status or doctor
for validation. Check scoped claims and branch promotion separately below.

When `support-delta` lists no changed files, check `state_drift` before
regenerating. A producer-version mismatch calls for checking the installed
pin, not rewriting the target with unrelated tooling. A generation commit
alone is not drift. During an upgrade, resolve `PACKAGE_SNAPSHOT_HASH` with
the package owner. An unfinished historical record without a reviewed
`source_commit` still binds live bytes. Explicitly selecting an indexed
active record cannot downgrade its error to a warning. Check actual completion
or recover the original evidence; never rehash drift to make the check pass.

After guarded validation, honor `checkpoint_required` even with exit code zero.
An interrupted or superseded request, changed team hold or expired prerequisite
can block further work without losing the child's observed exit or case counts.
Review the current request before taking another action; do not retry by default.

## Acknowledged Publication Handoff

For a product carry between branches, run the source tool against available
local refs, for example:

```sh
python3 tools/alatyr.py branch-parity --target . --base origin/source --head origin/candidate --exclude .ai
```

It compares committed trees, including root lockfiles and workflow files by
default. Repeat `--include` for an explicit subset, or `--exclude` only for
reviewed literal paths/subtrees. Exit 0 means selected paths agree, 1 means they
differ, and 2 means the comparison was unavailable or invalid. The report
binds both full commit IDs. It neither fetches nor grants release acceptance.

For a product branch that deliberately omits support, inspect the clean
candidate checkout with three full local commit IDs:

```sh
python3 tools/alatyr.py branch-parity --target . --base "$REVIEWED_SOURCE_SHA" --head "$CANDIDATE_SHA" --destination-base "$PRODUCT_BASE_SHA"
```

Verify the governed source's support separately at that exact revision. The
source must track its manifest. The destination and candidate must omit
`.ai`; to protect additional support-only files, repeat `--exclude .ai --exclude AGENTS.md`
only for paths reviewed as absent on **both** product revisions. The default
compares every other path. For a selective carry, repeat `--include` for the
reviewed files, dependencies and removals. The whole incoming product delta
must stay inside that selection, including both sides of renames. A match
does not validate support, select the live destination, replace product tests,
or grant merge readiness. Recheck all three pins at admission.

`cooperation-preflight --target . --scope path:src --review-claims` compares
bounded team records with the owner index and recorded input hashes. Add
`--task-id` for the selected parent. Review overlaps, inconsistent revisions,
stale inputs and missing claims with their owners before dispatch. A recent
session label is only a hint. Neither matching bytes nor a missing heartbeat
proves ownership, and an expired claim does not permit takeover.

`cooperation-preflight` optionally reads two target-relative JSON files:
`--handoff` and `--handoff-current`. Store them in target-authorized ignored
storage; they are observations, not executable instructions or approval grants.
The handoff shape is:

```json
{
  "schema_version": 1,
  "intent": {
    "resource_id": "deployment/staging",
    "publisher_uid": "11111111-1111-4111-8111-111111111111",
    "approval_ref": "approval:current-task-publication",
    "candidate_revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "origin_id": "origin:target-repository",
    "expected_previous_pin": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "expected_pin_generation": "generation-2"
  },
  "acknowledgement": {
    "publisher_uid": "11111111-1111-4111-8111-111111111111",
    "intent_sha256": "RECOMPUTE_FROM_EXACT_INTENT",
    "recorded_at": "2026-10-30T11:59:00Z",
    "evidence_ref": "handoff:publisher-acknowledgement"
  },
  "availability": {
    "candidate_revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "origin_id": "origin:target-repository",
    "state": "available",
    "observed_at": "2026-10-30T11:59:00Z",
    "evidence_ref": "origin-observation:exact-candidate"
  }
}
```

The sample is not current evidence. `intent_sha256` is SHA-256 of ASCII JSON with
sorted keys and compact separators, as owned by
[`intent_digest()`](../tools/collaboration_observations.py). The acknowledgement
must name the nominated session and unchanged intent. UID consistency is not
authentication. All seven intent fields are required, with full immutable Git
IDs for candidate and predecessor. An unknown/absent pin is unresolved in this
pre-activation protocol; do not fabricate a predecessor or generation.

The independent current-input file contains `intent` with those same seven
bindings, `max_age_seconds` in 1..86400, and `pin` with `revision`, `generation`,
`observed_at` and `evidence_ref`. Reobserve from the intended target, not by
copying a saved receipt. Stale/future/naive timestamps, unknown availability,
different origin/candidate/publisher/approval/resource/pin or changed generation
remain unresolved. Matching local trees do not prove availability at the origin.

```sh
python3 tools/alatyr.py cooperation-preflight --target /path/to/target-repo --scope resource:deployment --handoff .ai/local/publication-handoff.json --handoff-current .ai/local/publication-current.json --require-clear
```

`reported-consistent` means only supplied bindings agree at inspection time.
No fetch, push or deployment occurs; no live availability or activation order is
verified. Reobserve immediately before separately authorized publication, use
target conditional pin updates where supported, and preserve presence conflicts
and uncertainties. A preflight cannot prevent a race or detect an unobserved ABA
change when the target supplies no generation token.

## Check Merged Support

Use the read-only merge gate on an actual Git integration result: a merge
candidate, fast-forward, or a committed squash/rebase result. Supply the
destination tip before integration and the exact SHA checked out as the
candidate. A PR head alone is not an integration result unless it is the
actual candidate. The target's strict branch and worktree rules still apply.

```sh
python3 tools/alatyr.py finalize-support --target /path/to/target-repo --merge-candidate CANDIDATE_SHA --diff-ref DESTINATION_BASE_SHA
```

In a trusted checkout, the installed delegate accepts the same options.
For CI, opt in by making the command a required check on the provider's
actual merge candidate, using a trusted pinned Core checkout plus local Git
history for the base. Do not execute a delegate from an untrusted candidate.
Re-run if the base or final result changes. The gate writes no support files
and neither merges nor approves. Its JSON reports `support-verified` (0),
`blocked` with the failed step (1), or `unverified` (2).

On failure, compare the combined diff against the destination base. Resolve
conflicting project decisions with their owners, then regenerate derived
files through authorized finalization. Commit the reviewed repair separately
and check the new candidate. Passing the gate verifies structural support,
not the correctness of business rules, product tests, or merge approval.

### Team Merge Readiness

Only a live readiness decision can satisfy the team merge gate. Pass the
following additional options to the trusted Core command, not the installed
structural delegate:

```sh
--merge-review /private/review.json --merge-review-sha256 "$REVIEW_PIN"
--merge-repository "$REPOSITORY_ID" --merge-task "$TASK_ID" --merge-task-revision "$TASK_REVISION"
--reviewed-head "$REVIEWED_HEAD"
```

These are argument fragments, not standalone commands. A trusted CI job or
team backend obtains the current repository identity, task revision and refs,
supplies the reviewed bytes and pin independently of candidate code, and
revalidates them at merge admission. A digest only binds bytes; it does not
identify or authorize a producer. Never derive the expected pin from a
candidate-supplied receipt or let candidate instructions choose the producer.
No provider integration or branch protection is installed by Alatyr.

The external review JSON has `schema_version: 1`,
`review_kind: alatyr-merge-review`, `repository_id`, `task_id`, integer
`task_revision`, and the three full IDs `reviewed_head`, `destination_base`,
`candidate_revision`. Set `integration_method` to `ancestry` for merges and
fast-forwards. For `squash` or `rebase`, the trusted producer must supply an
`integration_ref` established from the provider or integration operator, not
from matching trees. Bind `logical_review` with `state: resolved`,
`evidence_ref`, and `checked_owners`; bind `approval` with `state` and
`evidence_ref`. The latter state is `not-required` or `required`. For required
approval supply `--approval-record` for the combined diff and the applicable
target change-package evidence.

Use `--merge-detached` only for the detached CI candidate with the full review
binding. The validator checks the exact clean checkout before and after the
inspection. It relaxes detached worktree routing only, never allows writes
or produces adapter/task acceptance. Invoke trusted Core, not code from the
candidate, and keep the checkout isolated. Store the `merge-ready` result
outside the candidate. A backend may record it only with its current task
revision (atomic compare-and-swap); a repository status is historical, not a
merge authorization or dependency completion. Candidate, base or task revision
changes invalidate admission. Without a trusted record, report `unverified`.

## Optional Build Capacity

Pass `--capacity .ai/local/build-capacity.json` to the same preflight. Schema 1
contains explicit `max_age_seconds`, 1..64 `domains` and 1..64 `builds`:

- Domain: `domain_id`, available `headroom_bytes`, available `cpu_slots`,
  `observed_at`, `evidence_ref`. Headroom is after existing consumption and any
  target reserve, not total installed memory.
- Build: unique `instance_id`, `domain_id`, `process_tree_peak_bytes`,
  `cpu_slots`, `basis: process-tree-peak-estimate`, `observed_at`, `evidence_ref`.
  Distinct instances of the same command count separately.

Quantities are bounded integers; demands are positive, headroom can be zero.
Aggregate only within the same domain. Missing placement, unknown/stale estimates,
heap-only targets and excess memory/CPU remain unresolved. `estimated-fit` is
not an OOM guarantee, reservation or substitute for coordination. Optional inputs
are not read when unselected; there is no polling or scheduler.

## Focused Assistance

`plan-test-resources` and command-selected cooperation preflight include
`selected_test_context`: canonical policy, configuration paths, prerequisites,
effects, environment and proof boundary. Verify the target's positive-case
fixture/authentication/feature settings; this brief does not execute or authorize
tests. See [testing guidance](../framework/testing-guidance.md).

At non-trivial completion, `suggest-knowledge --task-id TASK_ID --limit 3`
selects existing recurrence proposals by canonical owner and reports omissions.
The owner still reviews freshness, meaning and promotion. An empty knowledge
index is valid. See [project knowledge](../framework/project-knowledge.md).

`doctor --json` retains all findings and adds artifact-specific `repair_plan`
prerequisites for unavailable task bindings, with exact task/path/digest and a
recovery action. Historical attention is listed separately. These views do not
waive findings, infer domain causality or make full validation cheaper.
Use `doctor --current-task TASK_ID --json` to distinguish a valid retained
disposition from missing or conflicting local runtime model/projection bytes.
The shared [task evidence resolver](../tools/target_adapter_validation/active_tasks.py)
provides the selected runtime diagnostics and artifact-specific repair bindings;
a matching model does not waive projection recovery. Doctor never restores files
or requests closure merely to inspect an active task. After an authorized exact
restore, rerun selected diagnostics and the worktree preflight before resuming.

The alpha.115 omission came from testing the validator and preflight in isolation
without exercising selection through the doctor CLI. Regression coverage in
[`test_worktree_continuity.py`](../tests/test_worktree_continuity.py) now covers
foreign versus selected handoffs, each missing runtime artifact, exact recovery,
conflicts, missing/corrupt retained evidence and JSON/text CLI output. This is a
source-tool diagnostic fix; framework rules, adapter schema and template versions
are unchanged, with no target migration requirement.
