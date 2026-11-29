# Bounded Tool Output

A command runner that keeps large output out of the model context.

## Why

The `stemacteren-app` session audit measured:

- **205 MB** of tool output
- **152 MB** from shell commands
- **63.6 MB** of file dumps (`sed`/`cat`/`head`/`tail`)
- **33.9 MB** of broad search/find output
- **2,137** shell calls with at least 10 KB of output
- only **~4.7%** exact duplicate output

Deduplicating repeats therefore does not solve the problem. The problem is the
volume of unique output entering context. `bounded-run` captures the command
output once, stores it under the ignored runtime store up to the store's blob
limit, and returns only a bounded head/tail plus a digest. Truncation is
reported in the result.

## Usage

```sh
python3 tools/alatyr.py bounded-run --target . --write \
  --task POINT-ID --kind command \
  --max-inline-bytes 4096 --tail-lines 20 \
  -- ./node_modules/.bin/vitest run --config vitest.config.ts
```

Use `--json` for an agent-facing result:

```sh
python3 tools/alatyr.py bounded-run --target . --write --json \
  -- npm run typecheck
```

The result contains:

- exit code, timeout state
- stdout/stderr byte counts
- stored bytes and digest
- artifact path under `.ai/.runtime/store`
- compact summary
- bounded inline head/tail

The process exit code is preserved, so a failing test still returns its own
code. Timeout returns `124`; command-not-found returns `127`; configuration
errors return `2`.

## When to use it

Use it for any command expected to produce more than a few kilobytes:

- dependency installs
- builds and typechecks
- test suites
- Playwright/browser runs
- broad `grep`/`find`/`git diff` output
- large `sed`/`cat` dumps
- migration or database checks

For known read-only output, prefer the smaller tool first:

- `context-slice` for a heading, symbol, or line range
- `rg` with explicit paths and excludes
- `--stat`, `--json`, `--porcelain`, or `| tail`

## Boundaries

`bounded-run` is a wrapper, not host interception. It only helps when the
assistant uses it instead of raw shell output. It does not replace session
lifecycle control: long-lived child sessions still need compaction, close, and
summary-only root handling.

No daemon, service, socket, or watcher is used. The full artifact is
content-addressed under the target's ignored `.ai/.runtime/store`; the inline
result is bounded by `--max-inline-bytes`.
