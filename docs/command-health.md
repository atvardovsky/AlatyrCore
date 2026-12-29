# When a command wastes time

Follow [request-bound work](../framework/task-state-delivery.md#request-bound-work)
without waiting for a user complaint. For example, when a file filter previews
one file but native discovery selects the suite, stop before setup. Check the
runner's local help and project overrides, fix the filter, then compare the
actual case IDs. Do not substitute a different test, skip a gate or rerun the
whole suite to diagnose the filter.

The [validation lane](validation-lanes.md) automatically reports elapsed time,
time by phase, the largest measured phase and a next step. The earlier of the
attempt estimate and 30 seconds triggers review, not cancellation or a claim
that time was wasted. For longer budgets a single stderr reminder identifies the
active phase at 30 seconds. A failing command can be fast; a slow command can be necessary.

For other tools, use host completion events or the agent's own timing. From
the source checkout, a host with permission to keep local diagnostics can pass
an exit code, elapsed seconds and a small sanitized diagnostic on stdin:

```sh
python3 tools/command_health.py --target . --tool rg --exit-code 2 --seconds 0.1
```

Terminal input is never requested. A diagnostic pipe needs only one bounded read. The helper classifies at most 4 KiB; it
does not execute, retry or intercept commands. Supply `--signal stalled`,
`duplicate` or `output` instead for observed waits, repeated equivalent work
or excessive output. Use `--review-seconds` for the expected interval. Record
the corrected result too. A recurring class within 15 minutes is a clue,
not proof that two commands were identical or that a repair worked.

Only the last 48 observations (timestamps, tool classes, signals, phase and review times)
are kept in the Git common directory under
`alatyr-validation-lanes/command-health.events.json`. No raw command, output,
paths, environment, session text or user IDs. Worktrees share the bounded file.
Keep the specific safe correction and comparison in the task's existing
evidence. If local writes are prohibited or unavailable, use session evidence.
No shell-wide listener, logging permission or automatic repair is implied.
