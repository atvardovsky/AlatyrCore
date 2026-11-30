---
alatyr_doc:
  id: framework.approval-records
  type: framework-rule-owner
  owns_rules:
    - ALATYR-APPROVAL-001
  depends_on:
    - ALATYR-RISK-001
  applies_to:
    - business-change
    - architecture-change
    - data-change
    - security-sensitive
    - ai-infrastructure
    - framework-upgrade
---
# Approval Records

Approval records bind protected changes to a specific plan, scope, and
evidence trail.

They do not authorize an assistant to start implementation, commit, publish,
or perform a live external action. Current user authorization for those phases
is owned separately by `ALATYR-AUTHORIZATION-001`; both gates must pass when
both apply.

They are required when a target adapter needs durable evidence for an approval,
when approval scope covers multiple files or protected categories, or when a
plan may be reused after review.

## When To Use

Use an approval record for:

- architecture changes
- accepted business behavior changes
- destructive, live-service, data-loss, spend-affecting, or production actions
- new production dependencies or external services
- permission, credential, authentication, authorization, privacy, or security
  changes
- importing third-party assistant infrastructure into canonical target files
- overwriting existing AI instructions
- weakening tests, gates, approval rules, validation, or final evidence

Simple chat approval can be enough only when the target adapter explicitly
allows it and the protected change is narrow, immediate, and unambiguous.

## Minimum Record

An approval record should include:

- approval ID
- operation ID
- plan version
- plan hash or content hash when available
- approved plan file or recorded reason when a file is unavailable
- approved diff base when approval is bound to a repository comparison
- patch hash when an exact proposed diff is approved and deterministic hashing
  is practical
- allowed protected changes
- allowed changed-fact IDs, architecture areas, and behavior categories when
  semantic scope is material
- excluded semantic effects and permitted external effects when applicable
- allowed files or surfaces
- excluded files or surfaces, including an explicit `none` when applicable
- excluded actions
- approval source or message reference
- approved by
- approved at
- repository revision at approval when available
- whether reuse is allowed
- scope invalidation rule
- evidence of whether the final patch still matches the approved scope
- use result, result evidence, validation, and residual risk

If the plan changes after approval, the assistant must treat the approval as
stale for any changed protected scope.

For a change package, approval is stale when implementation introduces a
protected changed fact, architecture area, behavior category, external effect,
or path outside the approved scope. Path approval never grants undeclared
semantic scope.

An approval record is `historical-record` evidence. Keep allowed and excluded
files in explicit list fields so a checker can compare them with an actual
diff. A path mentioned only in narrative text does not place it inside the
approved scope.

For deterministic enforcement, use a machine-readable approval record with a
schema version, record kind, approved diff base, target-relative allowed and
excluded path lists, invalidation rule, and approval identity. Markdown may
remain the human explanation surface, but it must not be the only source used
for a strict `changed paths subset of approved scope` check.

Strict scope validation should:

- use only approval records explicitly selected for the operation, not every
  historical record in the approval directory
- verify that each selected record is bound to the requested Git diff base
- include committed, staged, unstaged, renamed, deleted, and untracked paths
- fail when any changed path is outside the union of allowed scopes
- fail when any changed path matches an excluded scope
- report unavailable Git or record evidence instead of treating it as a pass

Repository health checks may audit every stored approval as historical archive
evidence for parseability, required fields, safe target-relative scope, result
declarations, and verifiable plan references. That archive audit must remain
separate from current-operation enforcement: an unselected historical record
must never authorize, constrain, or be compared with the current operation
diff.

An explicitly reviewed, digest-bound historical classification may retain an
incomplete approval or rejected/superseded plan as a non-authoritative witness.
Its gaps stay visible, not reconstructed as success. Classification never
supplies current scope, exempts a selected current approval, or makes a retained
plan active. Stale bindings, conflicting active use, and unreviewed records
remain blocking. Preserve original bytes; adoption requires target approval.

The source target-adapter validator enters strict scope mode automatically
when a caller supplies both a diff base and one or more explicit approval
records. A caller that supplies only a diff base receives advisory protected-
surface review because no operation-specific approval was selected.

The source helper `tools/alatyr.py approval-check --target <target-repo>
--diff-ref <base-ref> --approval-record <record.json>` is the compact
read-only route for this strict check when the AlatyrCore source tools are
available.

When semantic scope fields are present, deterministic validation should also
compare declared actual fact IDs, areas, behavior categories, and external
effects with the approved lists. This detects declared scope drift; it does
not infer undeclared effects or replace logical integrity review.

The strict comparison covers the complete operation diff, including code,
tests, docs, diagrams, adapter files, and approval evidence. Protected-change
classification decides whether approval is required; once a scoped approval is
used, companion files do not silently fall outside that scope.

## Repository Storage

Installed adapters should reserve a target-owned approval directory, commonly:

```text
.ai/assistant/approvals/
```

Keep active or reusable records directly addressable. When a flat directory or
its generated context index approaches the target context budget, move only
completed historical records into monthly shards such as
`.ai/assistant/approvals/archive/2026-09/`. Generate
`.ai/assistant/approvals/archive-index.json` after the move. The index binds
each shard by record count and content digest so routine changed-scope checks
can verify unchanged history without loading every record.

Archive movement does not change an approval's meaning, scope, identity, or
authorization state. A complete acceptance or explicit archive audit still
deep-validates every record. Changed-scope validation may deep-check active and
changed records while verifying unchanged shards by digest, but that reduced
mode is not complete historical acceptance evidence.

Validators should report record-count and byte pressure when completed records
accumulate in the directly addressable approval root. Pressure is an advisory
to review monthly sharding; it never authorizes automatic movement, deletion,
or a change to approval meaning.

Approval records are target adapter evidence, not portable framework core.
The target may choose whether committed records are allowed, redacted, or
stored outside the repository.

## Hash Guidance

When practical, deterministically hash approved plan text or the validator's
canonical Git change-set payload: one resolved merge base, committed changes
through observed HEAD, staged/unstaged layers, changed paths and untracked
content digests. One payload owns approval-scope paths/content identity.
Otherwise record exact plan version/reason hashes are unavailable.

Installed validators may compare plan hashes with approved files and legacy-named
`patch_sha256` with the recorded-base canonical payload. New records require
`canonical-git-change-set-v1`; never silently compare legacy/unknown hashes under
that contract. Unverifiable hashes require explanations, not cryptographic-binding claims.

Approved plan file references used for hash verification should be
target-relative paths. Do not point approval records at arbitrary absolute
local paths.

Do not include secrets in approval records or hash inputs that must remain
private.

Path-scope checks cannot prove content approval; hashes omitting committed/index/worktree/untracked
layers cannot prove complete selected changes. Report the exact verified contract.

## Final Evidence

When an approval record was used, final evidence should name:

- approval ID
- protected categories covered
- files or surfaces changed under approval
- whether the implementation stayed within scope
- whether declared semantic scope stayed within the approved fact, area,
  behavior, and external-effect boundaries
- whether the approval remained valid after plan, patch, or scope changes
- validation run or skipped
- result or evidence reference
- residual risk

## Exact Historical Storage And Reviewed Notices

Explicit target `.ai/assistant/retained-evidence-index.json`
(`alatyr-retained-evidence-index`): original identity/monthly destination/SHA-256/kind/reason,
independent hash-bound target decision; qualified readers only, no current authority.
Active `records/YYYY-MM/` approvals require literal regular-file selection,
all current-scope/hash/approval checks; old-name authorization aliases forbidden.
Current-source/selected-completion snapshots stay literal. Verified monthly
active-package storage preserves logical index identity/all validators;
retrieval grants no action/acceptance.
Preserve bytes/IDs/statuses/outcomes; no unfinished-work completion.
Unknown/still-active consumers block moves; qualify every actual consumer,
not merely resolver unit tests. Duplicate identities/coexisting originals/chains/traversal/symlinks/hardlinks/stale hashes/exceeded
byte limits fail closed; shard digests stay physical-file digests.

Explicit `--reviewed-warning-dispositions`: visible non-authorizing notices,
only exact unchanged advisories from the closed eligible historical set.
Bind source SHA-256/code/literal message/target owner/human decision;
retain original severity/disposition details in full output.
Current findings/errors/blocking warnings/archive pressure/oversized artifacts stay strict.
Missing/stale/unobserved/duplicate/unsafe entries reject the whole review,
restoring warnings. Full validation/archive audit mandatory;
no missing-past-approval substitution or failed-outcome resolution.
