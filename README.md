# genlayer-statement-verifier

GenLayer `StatementVerifier` intelligent contract for submitting, fact-checking, and disputing statements using LLM-powered comparative consensus (`gl.eq_principle.prompt_comparative`).

## Contract

- **Name:** `StatementVerifier`
- **Source:** [`WORK.py`](./WORK.py)
- **Methods:**
  - `__init__(self, initial_statement: str) -> None` — Initializes the contract with an initial statement (`id = 0`), sets `owner`, and initializes `statement_count = 1`.
  - `submit_statement(self, statement: str) -> int` — Submits a new statement with `PENDING` verdict and returns its `statement_id`.
  - `verify_statement(self, statement_id: int, context: str) -> str` — Evaluates the statement against provided context/evidence via consensus and updates `verdict` (`VERIFIED`, `REFUTED`, or `UNCERTAIN`), `confidence` (0–100), and `rationale`.
  - `dispute_statement(self, statement_id: int, counter_evidence: str) -> str` — Re-evaluates a statement using counter-evidence, marks `disputed = True`, records `dispute_notes`, and updates the consensus verdict, confidence, and rationale.
  - `get_statement(self, statement_id: int) -> dict` — Returns the stored statement details (`id`, `statement`, `verdict`, `confidence`, `rationale`, `disputed`, `dispute_note`).
  - `get_statement_count(self) -> int` — Returns the total number of submitted statements.

## Deployment

- **Network:** GenLayer Studio (Normal / Full Consensus)
- **Contract Address:** `0x8dF4716027aC90a5eCfDBDBFBF3CF2BfF2780D54`
- **Deploy Transaction:** `0x6616d3c9d781f56fd8285414c37f8af60e34d1f2651aca0764babc6de4a6d36f` ([Explorer](https://explorer-studio.genlayer.com/tx/0x6616d3c9d781f56fd8285414c37f8af60e34d1f2651aca0764babc6de4a6d36f))
- **Status:** Finalized

## Verification & Test Transactions

- Test calls (`verify_statement`, `submit_statement`, `dispute_statement`, `get_statement`, `get_statement_count`) against `0x8dF4716027aC90a5eCfDBDBFBF3CF2BfF2780D54` could not be executed from GenLayer Studio UI because Studio does not expose an attach-by-address option after session reload.
