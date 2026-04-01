from __future__ import annotations

import argparse
import sys

from config.logging import configure_logging
from config.settings import get_settings
from dependencies import build_runtime


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Matrix call notifier")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("run", help="Run daemon loop")

    run_once_parser = subparsers.add_parser("run-once", help="Process one polling iteration")
    run_once_parser.add_argument(
        "--bootstrap-from-stream-ordering",
        type=int,
        default=None,
        help="Set initial cursor for state DB and continue processing from there.",
    )

    send_test_notice_parser = subparsers.add_parser("send-test-notice", help="Send one test server notice")
    send_test_notice_parser.add_argument("--user-id", required=True, help="Target local Matrix user id.")
    send_test_notice_parser.add_argument("--body", default=None, help="Optional custom notice body.")

    subparsers.add_parser("healthcheck", help="Check DB, state DB and admin auth")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    settings = get_settings()
    configure_logging(settings.log_level)
    runtime = build_runtime(settings)

    command = args.command or "run"
    try:
        if command == "run":
            runtime.notifier_service.run_forever()
            return 0

        if command == "run-once":
            runtime.notifier_service.run_once(
                bootstrap_from_stream_ordering=args.bootstrap_from_stream_ordering,
            )
            return 0

        if command == "send-test-notice":
            runtime.notifier_service.send_test_notice(user_id=args.user_id, body=args.body)
            return 0

        if command == "healthcheck":
            runtime.notifier_service.healthcheck()
            return 0

        parser.error(f"Unsupported command: {command}")
        return 2
    finally:
        runtime.close()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
