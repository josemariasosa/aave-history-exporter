"""CSV row construction and writing."""

from __future__ import annotations

import csv
from collections.abc import Iterable, Mapping
from datetime import date
from pathlib import Path
from typing import Any

from aave_history_exporter.aave import AaveAccountData
from aave_history_exporter.blocks import BlockInfo
from aave_history_exporter.constants import CSV_HEADERS


def build_csv_row(day: date, block: BlockInfo, address: str, data: AaveAccountData) -> dict[str, Any]:
    return {
        "date": day.isoformat(),
        "block_number": block.number,
        "block_timestamp": block.timestamp,
        "address": address,
        "total_collateral_base": data.total_collateral_base,
        "total_debt_base": data.total_debt_base,
        "available_borrows_base": data.available_borrows_base,
        "current_liquidation_threshold": data.current_liquidation_threshold,
        "ltv": data.ltv,
        "health_factor": data.health_factor,
    }


def write_csv(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=CSV_HEADERS)
        writer.writeheader()
        writer.writerows(rows)
