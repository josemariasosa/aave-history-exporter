from __future__ import annotations

from datetime import date

from aave_history_exporter.blocks import (
    BlockInfo,
    date_to_utc_timestamp,
    find_block_at_or_before_timestamp,
    generate_daily_dates,
)
from aave_history_exporter.exporter import RpcCallCounter


class FakeEth:
    def __init__(self, blocks: list[dict[str, int]]) -> None:
        self.blocks = blocks

    def get_block(self, block_identifier: int | str) -> dict[str, int]:
        if block_identifier == "latest":
            return self.blocks[-1]
        return self.blocks[int(block_identifier)]


class FakeWeb3:
    def __init__(self, blocks: list[dict[str, int]]) -> None:
        self.eth = FakeEth(blocks)


def test_generate_daily_dates_inclusive() -> None:
    assert generate_daily_dates(date(2024, 1, 1), date(2024, 1, 3)) == [
        date(2024, 1, 1),
        date(2024, 1, 2),
        date(2024, 1, 3),
    ]


def test_date_to_utc_timestamp_uses_midnight_utc() -> None:
    assert date_to_utc_timestamp(date(1970, 1, 2)) == 86_400


def test_find_block_at_or_before_timestamp_binary_search() -> None:
    w3 = FakeWeb3(
        [
            {"number": 0, "timestamp": 0},
            {"number": 1, "timestamp": 10},
            {"number": 2, "timestamp": 20},
            {"number": 3, "timestamp": 30},
            {"number": 4, "timestamp": 40},
        ]
    )

    block = find_block_at_or_before_timestamp(w3, 29)

    assert block == BlockInfo(number=2, timestamp=20)


def test_find_block_uses_cache_for_repeated_number_fetches() -> None:
    w3 = FakeWeb3(
        [
            {"number": 0, "timestamp": 0},
            {"number": 1, "timestamp": 10},
            {"number": 2, "timestamp": 20},
            {"number": 3, "timestamp": 30},
        ]
    )
    cache: dict[int, BlockInfo] = {}
    counter = RpcCallCounter(limit=100)

    find_block_at_or_before_timestamp(w3, 19, cache=cache, counter=counter)
    first_count = counter.count
    find_block_at_or_before_timestamp(w3, 19, cache=cache, counter=counter)

    assert counter.count < first_count * 2
