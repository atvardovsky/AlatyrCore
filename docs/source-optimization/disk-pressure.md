# Disk Pressure Guard

A read-only audit first, with an explicit dry-run prune path for stale ignored
build and test artifacts.

## Why

A measured `stemacteren-app` inspection found:

- `/tmp` at **125 GB**, mostly repo/test copies, including **33 GB** under
  `/tmp/opencode`
- `/dev/shm` at **9.1 GB** of RAM-backed test copies
- `stemacteren-app` itself at **12 GB**
- `.ai/local/runtime-state` at **7.1 GB**, including a single **3.5 GB**
  `preview/.next` cache
- `.runtime-builds` at **1.5 GB** across six stale builds
- Docker at roughly 40 GB of images, volumes and containers

Disk pressure reached 100% and caused ordinary shell output capture to fail.
The cause is accumulated ephemeral test/build state, not one large product file.

## Audit

```sh
python3.10 tools/alatyr.py disk-guard audit --target /path/to/target \
  --target-root .runtime-builds \
  --cache-root .ai/local/runtime-state \
  --cache-name .next --cache-name node_modules --cache-name runtime-cache \
  --temp-root /tmp --temp-pattern 'stem*' --temp-older-days 7 \
  --top 10
```

The report shows filesystem free space, the largest target entries, stale
candidates, and total reclaimable bytes. `audit` never writes or deletes.

Use `--json` for machine-readable output:

```sh
python3.10 tools/alatyr.py disk-guard audit --target . --json \
  --target-root .runtime-builds
```

## Preflight

```sh
python3.10 tools/alatyr.py disk-guard preflight --target . \
  --min-free-gb 20 --temp-root /tmp --json
```

Exit `1` means a selected filesystem is below the threshold. This is a guard,
not an automatic test runner. A host or target wrapper must call it before a
costly test/build operation to make the check effective.

## Safe prune

Prune is a dry run unless `--apply` is supplied.

```sh
python3.10 tools/alatyr.py disk-guard prune --target . \
  --target-root .runtime-builds --older-than-days 7 --apply
```

Nested preview caches are selected without deleting sibling evidence:

```sh
python3.10 tools/alatyr.py disk-guard prune --target . \
  --cache-root .ai/local/runtime-state \
  --cache-name .next --cache-name node_modules --cache-name runtime-cache \
  --older-than-days 14 --apply
```

Temporary roots are separate and require `--include-temp`:

```sh
python3.10 tools/alatyr.py disk-guard prune --target . \
  --temp-root /tmp --temp-pattern 'stem*' --temp-older-days 7 \
  --include-temp --apply
```

Use `--temp-root /dev/shm` for RAM-backed test copies only after confirming no
test is active. The guard cannot prove that a directory is unused; it only
checks age, path containment, symlinks and mount points.

## Cross-platform behavior

The guard uses `pathlib`, `shutil.disk_usage` and ordinary filesystem walking,
with no `/tmp`, `/dev/shm` or Unix-only default. Pass explicit target roots and
temporary roots that exist on the host. On Windows, use relative target roots
such as `target-work\cache`; escape, symlink and mount-point checks still apply.

## Safety boundaries

- `--target-root` and `--cache-root` must be relative to the target; paths that
  escape it are rejected.
- `--cache-root` requires at least one `--cache-name`.
- Symlinks are never selected or followed for deletion.
- Filesystem roots, mount points, the target root and a selected root itself
  are never removed.
- `--temp-root` requires at least one `--temp-pattern`; `--include-temp` is
  required to delete temporary candidates.
- Evidence files next to a selected cache are preserved. The guard does not
  decide whether an artifact is authoritative.
- Docker, package caches and user session data are not pruned by this tool.

This is optional source tooling, not an installed Alatyr requirement or a
universal cleanup policy. Targets own their retention windows and evidence.
