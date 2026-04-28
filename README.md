# aave-history-exporter

Small Python CLI for exporting historical Aave V3 Ethereum mainnet account-level
portfolio snapshots for one wallet address into a CSV file.

This first version proves one thing:

> I can reconstruct my historical Aave account-level portfolio into a CSV.

It calls Aave V3 Ethereum `Pool.getUserAccountData(address)` at historical block
numbers and writes the raw returned values.

## What This Does

- Exports one row per day for one wallet address.
- Uses Ethereum mainnet only.
- Uses Aave V3 only.
- Resolves each UTC midnight timestamp to the closest block at or before that time.
- Writes a plain CSV file.

## What This Does Not Do

- No dashboard.
- No database.
- No generalized DeFi intelligence layer.
- No multi-protocol framework.
- No multi-chain support yet.
- No per-reserve positions yet.
- No USD or decimal normalization yet.

## Setup

Install dependencies with `uv`:

```bash
uv sync
```

Create a local `.env` if you want to avoid passing the RPC URL every time:

```bash
cp .env.example .env
```

Then edit `.env`:

```bash
RPC_URL=https://your-archive-ethereum-rpc.example
```

The RPC provider must support archive reads for historical `eth_call`.

## Usage

Dry run:

```bash
uv run aave-history-exporter \
  --address 0xYourAddress \
  --start 2024-01-01 \
  --end 2024-01-31 \
  --out outputs/aave_account_history.csv \
  --dry-run
```

Real export:

```bash
uv run aave-history-exporter \
  --address 0xYourAddress \
  --start 2024-01-01 \
  --end 2024-01-31 \
  --interval 1d \
  --rpc-url "$RPC_URL" \
  --out outputs/aave_account_history.csv \
  --max-rpc-calls 5000
```

## Output CSV Schema

```csv
date,block_number,block_timestamp,address,total_collateral_base,total_debt_base,available_borrows_base,current_liquidation_threshold,ltv,health_factor
```

Columns:

- `date`: UTC date, `YYYY-MM-DD`
- `block_number`: Ethereum block used for the historical call
- `block_timestamp`: block timestamp as Unix seconds
- `address`: normalized checksum wallet address
- `total_collateral_base`: raw Aave V3 return value
- `total_debt_base`: raw Aave V3 return value
- `available_borrows_base`: raw Aave V3 return value
- `current_liquidation_threshold`: raw Aave V3 return value
- `ltv`: raw Aave V3 return value
- `health_factor`: raw Aave V3 return value

Aave base values use Aave's internal base currency units. This tool intentionally
writes raw integers in v0; normalization can come later.

## First Milestone

The first useful milestone is a CSV with at least 7 daily rows for one address,
created from real historical Aave V3 Ethereum mainnet archive reads.

## Future Ideas

Later, not now:

- Per-reserve Aave positions
- Price normalization
- Chart generation
- Database load
- Event-based reconstruction
- Compound, Morpho, and Spark support
- Chains beyond Ethereum mainnet

## Development

```bash
uv run aave-history-exporter --help
uv run pytest
uv run ruff check
```

Integration tests are skipped by default. To run them, provide `RPC_URL` and opt in:

```bash
uv run pytest --run-integration
```
