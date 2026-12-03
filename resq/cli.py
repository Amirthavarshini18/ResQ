import argparse
import sys
from pathlib import Path
from typing import Sequence

from resq.config import resolve_validation_config
from resq.models import ConfigurationError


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
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        resolve_validation_config(
            backup=args.backup,
            baseline=args.baseline,
            output=args.output,
            database=args.database,
            config_path=args.config,
        )
    except ConfigurationError as exc:
        print(f"resq: error: {exc}", file=sys.stderr)
        return 2

    print("ResQ is set up, but backup validation is not implemented yet.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
