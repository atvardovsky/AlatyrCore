#!/usr/bin/env python3
"""Converge installed generated support and run canonical target validation."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from cli_inputs import Once
from target_tool_compat import assert_write_compatible
from task_acceptance_binding import add_task_arguments, task_arguments
from support_write_transaction import SupportTransaction, read_output, support_writer_lock
from target_support_outputs import step_outputs
from target_adapter_validation.current_change import enabled_capabilities, required_package_for_finalization


TOOLS = Path(__file__).resolve().parent
SOURCE_ROOT = TOOLS.parent
MERGE_REVIEW_OPTIONS = {
    "merge_review": (Path, "Trusted combined review JSON outside the candidate checkout."),
    "merge_review_sha256": (str, "Expected review digest obtained independently from the trusted producer."),
    "merge_repository": (str, "Current repository identity supplied by trusted CI or the team backend."),
    "merge_task": (str, "Selected team task identifier."),
    "merge_task_revision": (int, "Current selected revision from the team backend."),
    "reviewed_head": (str, "Exact reviewed task commit ID."),
}
FIXED_GENERATED_PATHS = {
    Path(".ai/assistant/module-profile.md"),
    Path(".ai/assistant/approvals/archive-index.json"),
    Path(".ai/assistant/change-packages/index.json"),
    Path(".ai/assistant/entry-packet.json"),
    Path(".ai/assistant/bootstrap-index.json"),
    Path(".ai/assistant/bootstrap-integrity.json"),
    Path(".ai/support-state.json"),
    Path(".ai/assistant/consistency-reverse-index.json"),
}


@dataclass(frozen=True)
class Step:
    step_id: str
    script: str
    arguments: tuple[str, ...]


def _tool_step(step_id: str, script: str, target: Path, *arguments: str) -> Step:
    return Step(step_id, script, ("--target", str(target), *arguments))


def build_steps(
    *,
    target: Path,
    write: bool,
    migration_staging: bool,
    diff_ref: str | None,
    approval_records: Iterable[Path],
    change_packages: Iterable[Path],
    require_current_change: bool = False,
    task_id: str | None = None,
    task_class: str | None = None,
    problem_models: Iterable[Path] = (),
    require_task_acceptance: bool = False,
    historical_evidence_index: Path | None = None,
    reviewed_warning_dispositions: Path | None = None,
    summary: bool = False,
    merge_inspection: str | None = None,
) -> list[Step]:
    approval_records = tuple(approval_records)
    packages = tuple(change_packages)
    package_required = False
    if require_current_change:
        if not (diff_ref and approval_records):
            raise ValueError("--require-current-change requires --diff-ref and --approval-record")
        package_required = required_package_for_finalization(target, task_id, task_class,
            require_task_acceptance=require_task_acceptance, explicit=bool(packages))["required"]
        if package_required and not packages:
            raise ValueError("--require-current-change requires --change-package when change-packages is enabled")
    mode = ("--write",) if write else ()
    staging = ("--migration-staging",) if migration_staging else ()
    steps = [
        _tool_step("approval-archive", "render_approval_archive_index.py", target, *mode, *staging),
    ]
    if (target / ".ai/assistant/module-profile.md").is_file():
        steps.append(_tool_step("module-profile", "render_module_profile.py", target, *mode, *staging))
    if (target / ".ai/project/consistency-map.json").is_file() and "consistency-map" in enabled_capabilities(target):
        from impact_graph import load_impact_graph
        graph = load_impact_graph(target)
        if graph.root.get("reverse_index") == ".ai/assistant/consistency-reverse-index.json":
            steps.append(_tool_step("consistency-reverse-index", "render_consistency_reverse_index.py", target, *mode))
    if (
        target / ".ai/assistant/change-packages/index.json"
    ).is_file() or packages:
        steps.append(
            _tool_step(
                "package-index",
                "render_change_package_index.py",
                target,
                *mode,
                *staging,
            )
        )
    steps.append(
        _tool_step("entry-packet", "render_target_entry_packet.py", target, *mode, *staging)
    )
    if write:
        # Bootstrap and context catalogs form a bounded two-pass projection cycle:
        # the sidecar binds catalog roots and the assistant catalog binds the sidecar.
        steps.extend(
            [
                _tool_step("bootstrap-pass-1", "render_target_bootstrap_index.py", target, *mode, *staging),
                _tool_step("context-pass-1", "render_installed_context_catalogs.py", target, *mode, *staging),
                _tool_step("bootstrap-pass-2", "render_target_bootstrap_index.py", target, *mode, *staging),
                _tool_step("context-pass-2", "render_installed_context_catalogs.py", target, *mode, *staging),
            ]
        )
    else:
        steps.extend(
            [
                _tool_step("context-catalogs", "render_installed_context_catalogs.py", target),
                _tool_step("bootstrap", "render_target_bootstrap_index.py", target, "--check"),
            ]
        )
    steps.append(
        _tool_step("support-state", "snapshot_target_support.py", target, *mode, *staging)
    )

    validator_arguments = [
        "--target",
        str(target),
        "--framework-source",
        str(SOURCE_ROOT),
        "--validation-phase",
        "migration-staging" if migration_staging else "acceptance",
        "--validation-scope",
        "full",
        "--approval-archive-mode",
        "full",
    ]
    if diff_ref:
        validator_arguments.extend(["--diff-ref", diff_ref])
    for record in approval_records:
        validator_arguments.extend(["--approval-record", str(record)])
    if historical_evidence_index is not None:
        validator_arguments.extend(["--historical-evidence-index", str(historical_evidence_index)])
    if reviewed_warning_dispositions is not None:
        validator_arguments.extend(["--reviewed-warning-dispositions", str(reviewed_warning_dispositions)])
    for package in packages:
        validator_arguments.extend(["--change-package", str(package)])
    if packages or package_required:
        validator_arguments.append("--enforce-change-package")
    if require_current_change:
        validator_arguments.append("--enforce-approval-scope")
    if summary:
        validator_arguments.append("--summary")
    if merge_inspection is not None:
        validator_arguments.extend(["--inspect-merge-candidate", merge_inspection])
    validator_arguments.extend(task_arguments(task_id=task_id, task_class=task_class,
        problem_models=problem_models, required=require_task_acceptance))
    steps.append(
        Step("canonical-validation", "validate_target_adapter.py", tuple(validator_arguments))
    )
    return steps


def generated_paths(target: Path) -> set[Path]:
    paths = {target / path for path in FIXED_GENERATED_PATHS}
    for contour in ("framework", "project", "assistant"):
        root = target / ".ai" / contour
        if root.is_dir():
            paths.update(root.glob("**/context-index.json"))
    package_index = target / ".ai/assistant/change-packages/index.json"
    if package_index.is_file():
        try:
            from render_change_package_index import expected_outputs

            paths.update(expected_outputs(target))
        except (OSError, UnicodeError, ValueError):
            pass
    return paths


def snapshot(paths: Iterable[Path], *, target: Path) -> dict[Path, bytes | None]:
    return {path: read_output(target, path) for path in paths}


def restore(target: Path, before: dict[Path, bytes | None], *, owned: dict[Path, bytes | None]) -> list[str]:
    transaction = SupportTransaction(target)
    transaction.before, transaction.owned = before, owned
    return transaction.rollback()


def execute_steps(
    steps: Iterable[Step],
    *,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    summary: bool = False,
    environment: dict[str, str] | None = None,
) -> tuple[int, str | None]:
    options = {"env": environment} if environment is not None else {}
    for step in steps:
        if summary:
            result = runner(
                [sys.executable, "-B", str(TOOLS / step.script), *step.arguments],
                check=False,
                text=True,
                capture_output=True,
                **options,
            )
            if result.returncode:
                print(
                    f"FAIL: {step.step_id} (exit {result.returncode})",
                    file=sys.stderr,
                )
                if result.stdout:
                    print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
                if result.stderr:
                    print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
                return result.returncode, step.step_id
            print(f"PASS: {step.step_id}")
            continue
        result = runner(
            [sys.executable, "-B", str(TOOLS / step.script), *step.arguments],
            check=False,
            text=True,
            **options,
        )
        if result.returncode:
            return result.returncode, step.step_id
    return 0, None


def execute_write_steps(target: Path, steps: Iterable[Step], *, runner=subprocess.run, preflight=None, summary: bool = False) -> tuple[int, str | None, list[str]]:
    """Derive owned postimages in-process; never infer ownership from a later read."""
    transaction = SupportTransaction(target)
    failed_step = None
    with support_writer_lock(target):
        try:
            if preflight is not None:
                preflight.finalize_inputs()
                if any(item.level == "error" for item in preflight.findings):
                    return 2, "authoring-preflight-changed", []
            expected = snapshot(generated_paths(target), target=target)
            for step in steps:
                failed_step = step.step_id
                if step.step_id == "canonical-validation":
                    result, failed = execute_steps([step], runner=runner, summary=summary)
                    if result:
                        return result, failed, transaction.rollback()
                    transaction.verify_owned()
                else:
                    bindings = {}
                    outputs = step_outputs(step.step_id, target, input_bindings=bindings) if step.step_id == "module-profile" else step_outputs(step.step_id, target)
                    inputs = {path: expected.get(path) for path in outputs}
                    inputs.update({path: content for path, content in bindings.items() if path not in outputs})
                    transaction.apply(outputs, expected_inputs=inputs)
                    expected.update(outputs)
        except Exception as exc:
            print(f"FAIL: {failed_step}: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 2, failed_step, transaction.rollback()
    return 0, None, []


def selected_steps(args: argparse.Namespace, target: Path, *, summary: bool,
                   merge_inspection: str | None = None) -> list[Step]:
    return build_steps(
        target=target, write=args.write or args.preflight, migration_staging=args.migration_staging,
        diff_ref=args.diff_ref, approval_records=args.approval_record,
        change_packages=args.change_package, require_current_change=args.require_current_change,
        task_id=args.task_id, task_class=args.task_class, problem_models=args.problem_model,
        require_task_acceptance=args.require_task_acceptance,
        historical_evidence_index=args.historical_evidence_index,
        reviewed_warning_dispositions=args.reviewed_warning_dispositions, summary=summary,
        merge_inspection=merge_inspection)


def run_merge(args: argparse.Namespace, target: Path, *, with_review: bool) -> int:
    from merge_support import check_merge_support
    from merge_readiness import qualify_review
    from candidate_git import local_git_environment

    def run_checks() -> tuple[int, str | None]:
        steps = selected_steps(args, target, summary=True,
                               merge_inspection=args.merge_candidate if args.merge_detached else None)
        return execute_steps(steps, summary=True, environment=local_git_environment())

    qualify = (lambda: qualify_review(target, args.diff_ref, args.merge_candidate, args)) if with_review else None
    code, report = check_merge_support(target, args.diff_ref, args.merge_candidate, run_checks, qualify=qualify)
    print(json.dumps(report, indent=2))
    return code


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--preflight", action="store_true", help="Read-only selected authoring checks, not acceptance; emits JSON.")
    mode.add_argument("--merge-candidate", action=Once, help="Check support on this full committed candidate SHA, read-only; emits JSON.")
    for name, (value_type, description) in MERGE_REVIEW_OPTIONS.items():
        parser.add_argument("--" + name.replace("_", "-"), action=Once, type=value_type, help=description)
    parser.add_argument("--merge-detached", action="store_true", help="Inspect a detached CI candidate only with a complete merge review binding.")
    parser.add_argument("--migration-staging", action="store_true")
    parser.add_argument("--diff-ref", action=Once)
    parser.add_argument("--approval-record", action="append", type=Path, default=[])
    parser.add_argument("--change-package", action="append", type=Path, default=[])
    parser.add_argument("--historical-evidence-index", type=Path)
    parser.add_argument("--reviewed-warning-dispositions", type=Path)
    parser.add_argument("--require-current-change", action="store_true")
    parser.add_argument(
        "--summary",
        action="store_true",
        help=(
            "Print compact per-step results; validator details use its compact "
            "summary. Failures retain captured diagnostics. Full text remains "
            "available without this flag."
        ),
    )
    add_task_arguments(parser)
    args = parser.parse_args()
    try:
        task_arguments(task_id=args.task_id, task_class=args.task_class, required=args.require_task_acceptance)
    except ValueError as exc:
        parser.error(str(exc))
    if args.require_current_change and not (
        args.diff_ref and args.approval_record
    ):
        parser.error(
            "--require-current-change requires --diff-ref and --approval-record"
        )

    target = args.target.resolve()
    review_inputs = [getattr(args, name) is not None for name in MERGE_REVIEW_OPTIONS]
    with_review = all(review_inputs)
    if ((any(review_inputs) and not with_review)
            or ((with_review or args.merge_detached) and args.merge_candidate is None)
            or (args.merge_detached and not with_review)
            or (with_review and (args.require_task_acceptance
                                 or (args.task_id and args.task_id != args.merge_task)))):
        parser.error("readiness requires the complete merge review binding and cannot grant task acceptance")
    if args.merge_candidate is not None:
        if not args.diff_ref or args.migration_staging:
            parser.error("--merge-candidate requires --diff-ref with the destination SHA and disallows migration staging")
        return run_merge(args, target, with_review=with_review)
    try:
        steps = selected_steps(args, target, summary=args.summary)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    preflight = None
    if args.write or args.preflight:
        from finalization_preflight import inspect_finalization, preflight_report, preview_generated_scope
        try:
            preflight = inspect_finalization(target, task_id=args.task_id, task_class=args.task_class,
                require_task_acceptance=args.require_task_acceptance, diff_ref=args.diff_ref,
                approval_records=args.approval_record, problem_models=args.problem_model,
                migration_staging=args.migration_staging, change_packages=args.change_package,
                enforce_approval_scope=args.require_current_change,
                historical_evidence_index=args.historical_evidence_index, inspect_archive=args.preflight)
            preview = (preview_generated_scope(preflight, (step.step_id for step in steps))
                       if args.preflight else None)
            report = preflight_report(preflight, generated_scope=preview)
        except (OSError, ValueError, RecursionError) as exc:
            print(f"FAIL: authoring preflight: {exc}", file=sys.stderr)
            return 2
        if args.preflight:
            print(json.dumps(report, indent=2))
            return 2 if report["state"] == "blocked" else 0
        if report["state"] == "blocked":
            print(json.dumps(report, indent=2), file=sys.stderr)
            return 2
    if args.write:
        try:
            assert_write_compatible(
                target,
                tool_name="finalize_target_support.py",
                migration_staging=args.migration_staging,
            )
        except (OSError, ValueError) as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 2
    try:
        if args.write:
            result, failed_step, conflicts = execute_write_steps(target, steps, preflight=preflight, summary=args.summary)
        else:
            result, failed_step = execute_steps(steps, summary=args.summary)
            conflicts = []
    except (OSError, ValueError) as exc:
        print(f"FAIL: support writer unavailable: {exc}", file=sys.stderr)
        return 2
    if result:
        if args.write:
            print(
                f"FAIL: {failed_step} failed; restored only unchanged transaction-owned outputs; rollback conflicts preserved: {conflicts}",
                file=sys.stderr,
            )
        else:
            print(f"FAIL: {failed_step} failed", file=sys.stderr)
        return result
    action = "converged" if args.write else "checked"
    print(f"OK: {action} generated support and canonical validation")
    if not args.require_task_acceptance:
        print("Current-task acceptance was not requested; this result is not task-completion evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
