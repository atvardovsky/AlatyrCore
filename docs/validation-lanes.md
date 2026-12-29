# Validation Lanes

Automated tests through the guarded launcher require a lane. For other registered
commands, adopt one when expensive. It extends
the [existing delivery gate](assistant-lifecycle-hooks.md#request-bound-review),
not product test selection, review approval, or required coverage. Unconfigured
non-test commands do not read a lane policy, open a journal, or launch a discovery probe.
Unconfigured automated tests are blocked, not executed via the direct route.

## Adopt an Objective

In both the canonical testing policy and its projection, add
`alatyr:validation-lane:<objective-id>` to the registered command's execution
prerequisites. Reuse the same owner-assigned objective for aliases, wrapped
invocations and retries of the same required evidence. Do not allocate a new ID
to recover budget. Keep the configured read-only metadata commands separate
from fixture provisioning and tests. The ordinary registered launch still
requires current authority, exact argv and an input-bound pre-run record.

Add `.ai/project/testing/validation-lanes.json` to the reviewed target context.
The selected policy and any retry artifacts must be in the retained session
baseline alongside existing execution inputs. Example shape:

```json
{
  "schema_version": 1,
  "objectives": {
    "review-journey": {
      "max_attempts": 3,
      "max_seconds": 180,
      "commands": {
        "review-browser": {
          "probe": "list-review-cases",
          "cleanup_verifier": "check-owned-resources",
          "expected_cases": ["review:open", "review:save"],
          "material_inputs": {"source": "evidence/review-source.json"},
          "artifact": null
        }
      }
    }
  }
}
```

Material input roles must bind the pre-run record's actual input bytes. Use
stable roles for project-owned source, cases, lockfile, toolchain, environment
and fixtures where relevant. Keep wrapper names, checkout paths and request
receipts out of this set. Use verified fingerprint records for large input
closures, with the project probe checking the underlying current material.
Exact reuse is stricter than objective identity and also binds the worktree,
argv, policy, selected input hashes and process environment.

## Admission and Results

The registered read-only probe runs first with no setup effects declared. It
returns `{"schema_version":1,"cases":[...]}`; the exact case set must match
before the runner starts. Use an empty set for a build or other non-test check.
Resolve cheap lint, case selection, fixture readiness and release-input checks
before allocating the build. Registered terminal prerequisites are rechecked
after discovery and before the dependent child starts; an expired receipt
requires review, not an automatic retry.
For managed support generation, use the existing transactional
`finalize-support --write` with current-scope authorization. It rechecks its
authoring inputs under the writer lock. Do not sequence an independent write
after a failed advisory preflight.
Each probe can use at most 30 seconds of the attempt window. For adopted lanes,
the declared `estimated_seconds` is a hard attempt cap. Collect full native
errors outside the compact gate output.

One cooperating expensive launch holds the Git-common lane at a time. A
bounded journal under the Git common directory's `alatyr-validation-lanes/`
tracks each objective across linked worktrees and sessions. It charges
preflight failures and reserves time before launching. If another worktree
holds the lane, `lane-busy` reports that no child started or attempt was
reserved. Continue independent work and recheck admission before retrying.
A policy edit cannot
increase a retained budget. Exhaustion calls for owner reassessment, not a
new objective. After a crash, do not clear a retained reservation unless the
owner verifies the owned child and its resources are stopped.

To repeat, set `validation.lane_retry` to a reviewed target-relative JSON file
with `previous_attempt` (the latest lane attempt ID), `reason`, `condition`,
`condition_input` (an exact `{ "path": "...", "sha256": "..." }` binding),
and Boolean `cleanup_confirmed`. The existing required diagnosis proof
must pass and link both the retry file and its concrete changed-condition
input. The second failure also needs distinct independent review. Use
`changed-input` for different material, `execution-repair` for a repaired
failure, or `distinct-required-evidence` for a genuinely different proof.
Uncertain execution or failed cleanup requires execution repair and a
reviewed cleanup confirmation. Request-level retry policies still apply.

For automated tests, the runner writes its bounded case map to
`ALATYR_VALIDATION_CASE_RESULT` after execution and cleanup:

```json
{"schema_version":1,"cases":{"review:open":"passed","review:save":"failed"},"cleanup":"passed"}
```

Account for every selected ID as `passed`, `failed`, or `not-run`; cleanup
must be `passed`. Neither failure nor `not-applicable` permits continuation.
The runner registers owned resources under `ALATYR_VALIDATION_ATTEMPT`.
Register a distinct read-only metadata command as `cleanup_verifier`. It must
inspect that attempt's actual owned processes and resources, not just echo the
child's report. Return `{"schema_version":1,"attempt_id":"<current id>","cleanup":"passed"}`
only when stopped. Never terminate unrelated processes. The launcher checks
the binding, not the truth of a target-owned probe. A pending cleanup marker
blocks other objectives in the shared Git directory. Reconcile with the owner
after interruption; a reviewed repair must reverify the prior attempt before
relaunch. No budget or permission is renewed. Retained case observations can
inform a separately authorized focused selection when still applicable.
A cleanup failure does not relabel failed or passed assertions, and passed
assertions do not waive cleanup, current proof, coverage or acceptance.

Interrupted builds also reserve the shared lane. A reviewed execution repair
must use the original worktree, objective, cleanup command and bound verifier
inputs. Non-test lanes can register a cleanup verifier; without one, recovery
needs independent review of the attempt's cleanup evidence. Reconcile legacy
reservations with the owner, never by substituting a new probe. Discovery,
cleanup, artifact verification and the child must use distinct argument lists.

## Artifact Reuse

For a registered non-test command with explicit harness inputs, configure
`artifact` as `{"receipt":"path/to/receipt.json","verifier":"registered-metadata-check"}`.
The build must produce a new receipt; the target-owned verifier checks the
actual artifact, compatibility, and provenance, and reports an empty case
set. An identical current receipt and exact binding can return
`artifact-available` after verification instead of running the build.
Move or reconcile a stale receipt before requesting a rebuild. This reports
the build artifact only; no test was run or accepted.

For an already built candidate, a source-stable version 4 automated test with
material harness inputs and writable service and port claims can opt in through
`alatyr:runtime-build:<target-relative-receipt-path>` in its registered command
prerequisites. Bind that receipt in the pre-run test evidence and include its
artifact manifest in the reviewed context. Reuse the same qualified build
receipt from the build lane. It is captured in test-time harness stability, not
in the receipt's own material build inputs. Guarded
launch verifies the receipt, execution revision, input hashes and manifest.
The result must report the same bound receipt and the observed served build.
At the harness observation pointer, supply
`{kind, harness_sha256, build, observed_build_id, resources}` with kind
`alatyr-runtime-harness-v1`. The `build` path/SHA-256 selects the ignored receipt
`{record_kind, repository_revision, build_id, inputs, artifact}` of kind
`target-qualified-build`. Bind the execution revision, all material harness
and configuration input hashes, and the distinct artifact manifest path/SHA-256.
The runner reports the served build identity and writable service and port
claims. Legacy scalar observations are supported outside this opt-in mode.
Core checks bindings; the target verifier checks the artifact payload,
manifest completeness and ownership of the listener.

This is local cooperation, not host-wide process interception, resource
reservation across independent clones, or a sandbox for target commands.
Process timeouts cover the direct child; the target still owns descendant
lifecycle, fixtures, and cleanup. A configured verifier is not proof until
its actual output passes for the current artifact.
