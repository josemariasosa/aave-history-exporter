"""Command line entry point."""

from __future__ import annotations

import argparse
import sys

from aave_history_exporter.config import ConfigurationError, build_config
from aave_history_exporter.exporter import ExporterError, run_export


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aave-history-exporter",
        description="Export daily Aave V3 Ethereum account snapshots to CSV.",
    )
    parser.add_argument("--address", required=True, help="Ethereum wallet address.")
    parser.add_argument("--start", required=True, help="Start date, YYYY-MM-DD.")
    parser.add_argument("--end", required=True, help="End date, YYYY-MM-DD.")
    parser.add_argument("--out", required=True, help="Output CSV path.")
    parser.add_argument("--interval", default="1d", help="Interval. Only 1d is supported.")
    parser.add_argument(
        "--rpc-url",
        default=None,
        help="Archive-capable Ethereum RPC URL. Falls back to RPC_URL from .env.",
    )
    parser.add_argument(
        "--max-rpc-calls",
        type=int,
        default=5000,
        help="Maximum RPC calls allowed for this run.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned dates and estimated calls without contract calls.",
    )
    parser.add_argument("--verbose", action="store_true", help="Print detailed progress logs.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = build_config(args)
        run_export(config)
    except (ConfigurationError, ExporterError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
