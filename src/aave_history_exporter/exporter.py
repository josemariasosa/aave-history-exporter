"""Export orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from web3 import HTTPProvider, Web3

from aave_history_exporter.aave import AaveV3PoolClient
from aave_history_exporter.blocks import (
    BlockInfo,
    date_to_utc_timestamp,
    find_block_at_or_before_timestamp,
    generate_daily_dates,
)
from aave_history_exporter.config import ExportConfig
from aave_history_exporter.constants import AAVE_V3_ETHEREUM_DEPLOYMENT_BLOCK
from aave_history_exporter.csv_writer import build_csv_row, write_csv

DRY_RUN_ESTIMATE_PER_DATE = 65
PROGRESS_EVERY_ROWS = 10
ARCHIVE_HINT = "Your RPC provider may not support archive reads for this block."


class ExporterError(RuntimeError):
    """Raised for fatal export errors."""


class RpcBudgetExceeded(ExporterError):
    """Raised when the export would exceed the configured RPC call limit."""


@dataclass
class RpcCallCounter:
    limit: int
    count: int = 0

    def consume(self, calls: int = 1) -> None:
        if calls <= 0:
            return
        if self.count + calls > self.limit:
            raise RpcBudgetExceeded(
                f"RPC call budget exceeded: planned {self.count + calls}, limit {self.limit}."
            )
        self.count += calls


@dataclass(frozen=True)
class ExportResult:
    rows_written: int
    failures: int
    skipped: int
    rpc_calls: int
    dry_run: bool = False


def dry_run_estimate(date_count: int) -> int:
    return 1 + (date_count * DRY_RUN_ESTIMATE_PER_DATE)


def is_before_aave_v3_deployment(block: BlockInfo) -> bool:
    return block.number < AAVE_V3_ETHEREUM_DEPLOYMENT_BLOCK


def run_export(config: ExportConfig) -> ExportResult:
    days = generate_daily_dates(config.start, config.end)
    estimate = dry_run_estimate(len(days))

    if estimate > config.max_rpc_calls:
        raise RpcBudgetExceeded(
            f"Planned job is estimated at {estimate} RPC calls, "
            f"above --max-rpc-calls {config.max_rpc_calls}."
        )

    if config.dry_run:
        _print_dry_run(config, days, estimate)
        return ExportResult(
            rows_written=0,
            failures=0,
            skipped=0,
            rpc_calls=0,
            dry_run=True,
        )

    w3 = Web3(HTTPProvider(config.rpc_url, request_kwargs={"timeout": 30}))
    try:
        connected = w3.is_connected()
    except Exception as exc:
        raise ExporterError(f"RPC connection failed: {exc}") from exc
    if not connected:
        raise ExporterError("RPC connection failed. Check --rpc-url and provider credentials.")

    counter = RpcCallCounter(config.max_rpc_calls)
    block_cache: dict[int, BlockInfo] = {}
    aave = AaveV3PoolClient(w3)
    rows: list[dict[str, Any]] = []
    failures = 0
    skipped = 0

    for index, day in enumerate(days, start=1):
        timestamp = date_to_utc_timestamp(day)
        try:
            block = find_block_at_or_before_timestamp(
                w3,
                timestamp,
                cache=block_cache,
                counter=counter,
            )
        except RpcBudgetExceeded:
            raise
        except Exception as exc:
            if is_fatal_rpc_error(exc):
                raise ExporterError(f"Fatal RPC error while resolving {day}: {exc}") from exc
            failures += 1
            _log(f"{day}: failed to resolve block: {exc}", True)
            continue

        if is_before_aave_v3_deployment(block):
            skipped += 1
            _log(
                f"{day}: skipped block {block.number}; before Aave V3 Ethereum deployment.",
                True,
            )
            continue

        try:
            counter.consume()
            account_data = aave.get_user_account_data(config.address, block.number)
        except RpcBudgetExceeded:
            raise
        except Exception as exc:
            if is_fatal_rpc_error(exc):
                raise ExporterError(f"Fatal RPC error while reading Aave data for {day}: {exc}") from exc
            failures += 1
            _log(f"{day}: Aave historical call failed at block {block.number}: {exc}", True)
            _log(ARCHIVE_HINT, True)
            continue

        rows.append(build_csv_row(day, block, config.address, account_data))
        if len(rows) % PROGRESS_EVERY_ROWS == 0 or index == len(days):
            print(f"Progress: {index}/{len(days)} dates processed, {len(rows)} rows written.")

    write_csv(config.out, rows)
    print(
        f"Wrote {len(rows)} rows to {config.out} "
        f"({failures} failures, {skipped} skipped, {counter.count} RPC calls counted)."
    )
    return ExportResult(
        rows_written=len(rows),
        failures=failures,
        skipped=skipped,
        rpc_calls=counter.count,
    )


def _print_dry_run(config: ExportConfig, days: list[Any], estimate: int) -> None:
    print("Dry run: no contract calls will be made.")
    print(f"Address: {config.address}")
    print(f"Output: {config.out}")
    print(f"Dates: {len(days)}")
    for day in days:
        print(f"- {day.isoformat()}T00:00:00Z")
    print(f"Aave calls: {len(days)}")
    print(f"Conservative RPC call estimate: {estimate}")
    print(f"Max RPC calls: {config.max_rpc_calls}")


def is_fatal_rpc_error(exc: Exception) -> bool:
    message = str(exc).lower()
    fatal_markers = (
        "401",
        "403",
        "unauthorized",
        "forbidden",
        "invalid api key",
        "missing api key",
        "authentication",
        "project id",
        "too many requests",
        "rate limit",
    )
    return any(marker in message for marker in fatal_markers)


def _log(message: str, verbose: bool) -> None:
    if verbose:
        print(message)
