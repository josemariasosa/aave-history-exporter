"""Minimal Aave V3 Pool client."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from web3 import Web3

from aave_history_exporter.constants import (
    AAVE_V3_ETHEREUM_POOL_ADDRESS,
    POOL_GET_USER_ACCOUNT_DATA_ABI,
)


@dataclass(frozen=True)
class AaveAccountData:
    total_collateral_base: int
    total_debt_base: int
    available_borrows_base: int
    current_liquidation_threshold: int
    ltv: int
    health_factor: int


class AaveV3PoolClient:
    def __init__(self, w3: Web3, pool_address: str = AAVE_V3_ETHEREUM_POOL_ADDRESS) -> None:
        self.contract = w3.eth.contract(
            address=Web3.to_checksum_address(pool_address),
            abi=POOL_GET_USER_ACCOUNT_DATA_ABI,
        )

    def get_user_account_data(self, address: str, block_number: int) -> AaveAccountData:
        values: Any = self.contract.functions.getUserAccountData(address).call(
            block_identifier=block_number
        )
        return AaveAccountData(*(int(value) for value in values))
