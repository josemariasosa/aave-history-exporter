"""CLI configuration and validation."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from web3 import Web3


class ConfigurationError(ValueError):
    """Raised when user-provided CLI configuration is invalid."""


@dataclass(frozen=True)
class ExportConfig:
    address: str
    start: date
    end: date
    out: Path
    interval: str
    rpc_url: str
    max_rpc_calls: int
    dry_run: bool = False
    verbose: bool = False


def parse_iso_date(value: str) -> date:
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ConfigurationError(f"Invalid date {value!r}; expected YYYY-MM-DD.") from exc
    return parsed


def validate_address(address: str) -> str:
    if not Web3.is_address(address):
        raise ConfigurationError(f"Invalid Ethereum address: {address!r}.")

    without_prefix = address[2:] if address.startswith(("0x", "0X")) else address
    has_lower = any(char.isalpha() and char.islower() for char in without_prefix)
    has_upper = any(char.isalpha() and char.isupper() for char in without_prefix)
    if has_lower and has_upper and not Web3.is_checksum_address(address):
        raise ConfigurationError(f"Invalid EIP-55 checksum address: {address!r}.")

    return Web3.to_checksum_address(address)


def build_config(args: object) -> ExportConfig:
    load_dotenv()

    address = validate_address(str(getattr(args, "address")))
    start = parse_iso_date(str(getattr(args, "start")))
    end = parse_iso_date(str(getattr(args, "end")))
    interval = str(getattr(args, "interval"))
    rpc_url = str(getattr(args, "rpc_url") or os.environ.get("RPC_URL") or "").strip()
    max_rpc_calls = int(getattr(args, "max_rpc_calls"))

    if start > end:
        raise ConfigurationError("--start must be earlier than or equal to --end.")
    if interval != "1d":
        raise ConfigurationError("Only --interval 1d is supported in v0.")
    if not rpc_url:
        raise ConfigurationError("Missing RPC URL. Pass --rpc-url or set RPC_URL in .env.")
    if max_rpc_calls <= 0:
        raise ConfigurationError("--max-rpc-calls must be positive.")

    return ExportConfig(
        address=address,
        start=start,
        end=end,
        out=Path(str(getattr(args, "out"))),
        interval=interval,
        rpc_url=rpc_url,
        max_rpc_calls=max_rpc_calls,
        dry_run=bool(getattr(args, "dry_run")),
        verbose=bool(getattr(args, "verbose")),
    )
