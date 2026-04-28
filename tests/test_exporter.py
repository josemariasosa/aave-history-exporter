from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import pytest

from aave_history_exporter.aave import AaveAccountData
from aave_history_exporter.blocks import BlockInfo
from aave_history_exporter.config import ConfigurationError, ExportConfig, build_config, validate_address
from aave_history_exporter.constants import AAVE_V3_ETHEREUM_DEPLOYMENT_BLOCK, CSV_HEADERS
from aave_history_exporter.csv_writer import build_csv_row
from aave_history_exporter.exporter import (
    RpcBudgetExceeded,
    dry_run_estimate,
    is_before_aave_v3_deployment,
    run_export,
)


def test_validate_address_normalizes_lowercase_address() -> None:
    assert validate_address("0x000000000000000000000000000000000000dead") == (
        "0x000000000000000000000000000000000000dEaD"
    )


def test_validate_address_rejects_invalid_address() -> None:
    with pytest.raises(ConfigurationError):
        validate_address("0x123")


def test_build_config_rejects_invalid_range() -> None:
    args = argparse.Namespace(
        address="0x000000000000000000000000000000000000dead",
        start="2024-01-02",
        end="2024-01-01",
        out="outputs/test.csv",
        interval="1d",
        rpc_url="https://example.invalid",
        max_rpc_calls=5000,
        dry_run=False,
        verbose=False,
    )

    with pytest.raises(ConfigurationError):
        build_config(args)


def test_csv_row_construction_matches_schema() -> None:
    row = build_csv_row(
        date(2024, 1, 1),
        BlockInfo(number=123, timestamp=1_704_067_200),
        "0x000000000000000000000000000000000000dEaD",
        AaveAccountData(1, 2, 3, 4, 5, 6),
    )

    assert list(row) == CSV_HEADERS
    assert row["date"] == "2024-01-01"
    assert row["block_number"] == 123
    assert row["health_factor"] == 6


def test_dry_run_estimate_is_conservative_shape() -> None:
    assert dry_run_estimate(0) == 1
    assert dry_run_estimate(3) == 196


def test_max_rpc_call_guard_fails_fast_for_dry_run(tmp_path: Path) -> None:
    config = ExportConfig(
        address="0x000000000000000000000000000000000000dEaD",
        start=date(2024, 1, 1),
        end=date(2024, 1, 2),
        out=tmp_path / "out.csv",
        interval="1d",
        rpc_url="https://example.invalid",
        max_rpc_calls=2,
        dry_run=True,
    )

    with pytest.raises(RpcBudgetExceeded):
        run_export(config)


def test_deployment_before_range_guard() -> None:
    assert is_before_aave_v3_deployment(
        BlockInfo(number=AAVE_V3_ETHEREUM_DEPLOYMENT_BLOCK - 1, timestamp=1)
    )
    assert not is_before_aave_v3_deployment(
        BlockInfo(number=AAVE_V3_ETHEREUM_DEPLOYMENT_BLOCK, timestamp=1)
    )
