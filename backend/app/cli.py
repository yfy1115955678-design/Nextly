import argparse
import json
import sys

from app.services.backup_service import BackupError, restore_staged_backup
from app.services.demo_cleanup_service import (
    DemoCleanupError,
    clean_aquapure_project,
    inspect_local_data,
)
from app.services.instance_lock import acquire_instance_lock


def _print_result(result: dict) -> None:
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(prog="nextly")
    subparsers = parser.add_subparsers(dest="command", required=True)

    restore_parser = subparsers.add_parser(
        "restore",
        help="Restore a staged backup. Stop the Nextly API before running this command.",
    )
    restore_parser.add_argument("--staged-id", required=True)

    subparsers.add_parser(
        "inspect-demo-data",
        help="List local projects and inspect AquaPure-related app settings without changing data.",
    )

    cleanup_parser = subparsers.add_parser(
        "clean-demo-data",
        help="Preview or remove only the exact AquaPure S1 project and its dependent records.",
    )
    cleanup_parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the deletion. Without this flag the command is a read-only dry run.",
    )
    cleanup_parser.add_argument(
        "--confirm-project-name",
        default=None,
        help='Required with --apply: --confirm-project-name "AquaPure S1".',
    )

    args = parser.parse_args()

    try:
        with acquire_instance_lock():
            if args.command == "restore":
                result = restore_staged_backup(args.staged_id)
                _print_result(result)
                return 0

            if args.command == "inspect-demo-data":
                _print_result(inspect_local_data())
                return 0

            if args.command == "clean-demo-data":
                result = clean_aquapure_project(
                    apply=args.apply,
                    confirm_project_name=args.confirm_project_name,
                )
                _print_result(result)
                return 2 if result.get("status") == "ambiguous" else 0

    except (BackupError, DemoCleanupError, FileNotFoundError, RuntimeError, OSError) as exc:
        print(f"Nextly maintenance command failed: {exc}", file=sys.stderr)
        return 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
