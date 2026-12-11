# genlayer-statement-verifier

GenLayer `StatementVerifier` intelligent contract.

## Contract

- **Name:** `StatementVerifier`
- **Source:** [`WORK.py`](./WORK.py)
- **Methods:**
  - `__init__(self, statement: str)` — Initializes the contract with a statement and sets `is_verified` to `False`.
  - `verify_statement(self, expected: str) -> None` — Compares `statement` against `expected` (trimmed and case-insensitive) and updates `is_verified`.
  - `get_statement(self) -> str` — Returns the stored statement.
  - `get_verified(self) -> bool` — Returns whether the statement is verified.

## Deployment

- **Deployed Address:** `0x16247e11A7178644e94CCa61Fe028fbBdAeb2C51`

## Finalized Test Transactions

- `0x0bc335ec7c4a41674717cef37c1c28cd97afe5043d98d7b8ca1e85347d823cf9`
- `0xe8ec57b93ad21317f296a367d46ce3df04b1269831e374f6cfff7115684e9b7f`
