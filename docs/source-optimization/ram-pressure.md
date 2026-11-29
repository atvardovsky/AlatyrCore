# RAM Pressure Guard

A cross-platform audit for host memory and shared-memory test artifacts, with a
dry-run prune path that requires explicit `--apply`.

## Why

A measured `stemacteren-app` run left:

- `/dev/shm` at **9.1 GB**, including a **7.2 GB** test copy and several
  **600–900 MB** copies
- memory availability around **6 GB** with swap almost fully consumed
- no cleanup or free-space preflight around RAM-backed test copies

RAM-backed test state is worse than disk state when it is abandoned: it competes
with running services and can trigger swap, OOM, or a full `/dev/shm` failure.

## Cross-platform behavior

| Platform | Memory source | Default shared-memory root |
|---|---|---|
| Linux | `/proc/meminfo` | `/dev/shm` when present |
| macOS | `sysctl` and `vm_stat` | none; pass `--shm-root` for a RAM disk |
| Windows | `GlobalMemoryStatusEx` | none; pass `--shm-root` for a RAM disk |
| Other | optional `psutil`, otherwise unavailable | explicit `--shm-root` |

`--shm-root` accepts any directory, so a platform-specific RAM disk or a
user-selected temporary directory can be guarded without pretending it is
`/dev/shm`. Filesystem stats use `shutil.disk_usage`, not a Unix-only API.

Active-file detection uses Linux `/proc/*/fd`. On other platforms it is
unavailable and the audit reports that explicitly; run only when no test is
using the selected root, or inspect the root before applying a prune.

## Audit

```sh
python3.10 tools/alatyr.py ram-guard audit --pattern 'stem*' --older-than-days 1
```

The report includes available and total RAM, free swap, shared-memory usage,
largest matching entries, active markers, stale candidates and reclaimable
bytes. `audit` never writes or deletes.

Use `--json` for a machine-readable result. `--meminfo PATH` is available for
tests and diagnostics; normal Linux use reads `/proc/meminfo`.

On macOS or Windows with a RAM disk:

```sh
python3.10 tools/alatyr.py ram-guard audit \
  --shm-root /Volumes/RamDisk --pattern 'stem*' --json
```

## Preflight

```sh
python3.10 tools/alatyr.py ram-guard preflight \
  --min-available-gb 4 --min-shm-free-gb 2 --min-swap-free-gb 1 --json
```

Exit `1` means one of the selected thresholds is not met. Shared-memory checks
apply only when a shared-memory root is configured or auto-detected.

## Safe prune

Prune is a dry run unless `--apply` is supplied. A pattern is mandatory.

```sh
python3.10 tools/alatyr.py ram-guard prune \
  --pattern 'stem*' --older-than-days 1
```

```sh
python3.10 tools/alatyr.py ram-guard prune \
  --pattern 'stem*' --older-than-days 1 --apply
```

On Windows or macOS:

```sh
python3.10 tools/alatyr.py ram-guard prune \
  --shm-root /Volumes/RamDisk --pattern 'stem*' --older-than-days 1 --apply
```

Safety boundaries:

- a pattern is required for prune
- active Linux candidates are skipped
- symlinks are never selected or removed
- the selected root, filesystem roots and mount points are never removed
- candidate paths must remain inside the selected shared-memory root
- the tool never kills processes or changes memory pressure by itself
- Docker, process supervision, swap configuration and OS limits are not changed

`ram-guard` is optional source tooling, not an installed framework requirement.
Targets and hosts own their retention windows and active-run checks.
