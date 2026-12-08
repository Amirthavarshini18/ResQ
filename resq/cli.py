import argparse
import sys
import tempfile
from pathlib import Path
from typing import Sequence

from resq.config import resolve_validation_config
from resq.engine.pipeline import run_validation
from resq.models import BaselineError, ConfigurationError, SmokeTestError
from resq.reporting.json_report import write_json_report
from resq.reporting.markdown_report import write_markdown_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="resq",
        description="Check a database backup using a temporary environment.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="check and restore a database backup")
    validate.add_argument("--backup", type=Path, help="path to the backup file")
    validate.add_argument("--baseline", type=Path, help="path to the expected-data JSON file")
    validate.add_argument("--config", type=Path, help="path to an optional YAML settings file")
    validate.add_argument("--output", type=Path, help="folder for reports (default: ./reports)")
    validate.add_argument(
        "--database",
        choices=("postgres",),
        help="database type to use (default: postgres)",
    )
    validate.add_argument(
        "--postgres-image",
        help="PostgreSQL Docker image to use (default: postgres:16-alpine)",
    )
    validate.add_argument(
        "--smoke",
        type=Path,
        help="YAML file for an optional application Docker smoke test",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = resolve_validation_config(
            backup=args.backup,
            baseline=args.baseline,
            output=args.output,
            database=args.database,
            config_path=args.config,
            postgres_image=args.postgres_image,
            smoke=args.smoke,
        )
        config.output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=config.output):
            pass
        report = run_validation(config)
        json_path = write_json_report(report, config.output)
        markdown_path = write_markdown_report(report, config.output)
    except (ConfigurationError, BaselineError, SmokeTestError, OSError) as exc:
        print(f"resq: error: {exc}", file=sys.stderr)
        return 2

    print(f"Result: {'PASS' if report.passed else 'FAIL'}")
    for check in report.checks:
        marker = "PASS" if check.passed else "FAIL"
        print(f"{marker}: {check.name} - {check.message}")
    if report.restore_duration_seconds is not None:
        print(f"Restore time: {report.restore_duration_seconds:.2f} seconds")
    if report.smoke_duration_seconds is not None:
        print(f"Smoke-test time: {report.smoke_duration_seconds:.2f} seconds")
    print(f"JSON report: {json_path}")
    print(f"Markdown report: {markdown_path}")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
