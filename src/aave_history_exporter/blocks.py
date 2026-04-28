"""Date generation and timestamp-to-block lookup helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any, Protocol


@dataclass(frozen=True)
class BlockInfo:
    number: int
    timestamp: int


class RpcCounter(Protocol):
    def consume(self, calls: int = 1) -> None:
        """Record planned RPC calls or raise if the budget would be exceeded."""


def generate_daily_dates(start: date, end: date) -> list[date]:
    days: list[date] = []
    current = start
    while current <= end:
        days.append(current)
        current += timedelta(days=1)
    return days


def date_to_utc_timestamp(day: date) -> int:
    return int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp())


def find_block_at_or_before_timestamp(
    w3: Any,
    target_ts: int,
    *,
    cache: dict[int, BlockInfo] | None = None,
    counter: RpcCounter | None = None,
) -> BlockInfo:
    """Return the highest block whose timestamp is less than or equal to target_ts."""

    block_cache = cache if cache is not None else {}

    latest = _get_block(w3, "latest", block_cache, counter)
    genesis = _get_block(w3, 0, block_cache, counter)

    if target_ts < genesis.timestamp:
        raise ValueError(f"Target timestamp {target_ts} is before Ethereum genesis.")
    if target_ts >= latest.timestamp:
        return latest

    low = genesis.number
    high = latest.number
    best = genesis

    while low <= high:
        midpoint = (low + high) // 2
        block = _get_block(w3, midpoint, block_cache, counter)

        if block.timestamp <= target_ts:
            best = block
            low = midpoint + 1
        else:
            high = midpoint - 1

    return best


def _get_block(
    w3: Any,
    block_identifier: int | str,
    cache: dict[int, BlockInfo],
    counter: RpcCounter | None,
) -> BlockInfo:
    if isinstance(block_identifier, int) and block_identifier in cache:
        return cache[block_identifier]

    if counter is not None:
        counter.consume()

    raw_block = w3.eth.get_block(block_identifier)
    block = _to_block_info(raw_block)

    if isinstance(block_identifier, int):
        cache[block_identifier] = block

    return block


def _to_block_info(raw_block: Any) -> BlockInfo:
    return BlockInfo(
        number=int(_block_value(raw_block, "number")),
        timestamp=int(_block_value(raw_block, "timestamp")),
    )


def _block_value(raw_block: Any, key: str) -> Any:
    if isinstance(raw_block, dict):
        return raw_block[key]
    return getattr(raw_block, key)
