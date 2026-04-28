from __future__ import annotations

import os
from datetime import UTC, datetime

import pytest
from web3 import HTTPProvider, Web3

from aave_history_exporter.blocks import find_block_at_or_before_timestamp

pytestmark = pytest.mark.integration


def test_real_rpc_can_resolve_recent_block() -> None:
    rpc_url = os.environ.get("RPC_URL")
    if not rpc_url:
        pytest.skip("RPC_URL is required for integration tests")

    w3 = Web3(HTTPProvider(rpc_url, request_kwargs={"timeout": 30}))
    assert w3.is_connected()

    block = find_block_at_or_before_timestamp(w3, int(datetime(2024, 1, 1, tzinfo=UTC).timestamp()))
    assert block.number > 0
