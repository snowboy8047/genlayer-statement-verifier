# genlayer-statement-verifier

GenLayer `StatementVerifier` intelligent contract for domain-specific statement verification, live web evidence retrieval (`gl.nondet.web.render`), and a multi-stage adversarial adjudication lifecycle using LLM-powered comparative consensus (`gl.eq_principle.prompt_comparative`).

## Deployment

- **Network:** GenLayer Studio
- **Contract Address:** `0x241f38442Ef60E4B5baCC61516D7c6706c0F1382`
- **Explorer:** https://explorer-studio.genlayer.com/address/0x241f38442Ef60E4B5baCC61516D7c6706c0F1382
- **Previous (Rejected) Address:** `0x8dF4716027aC90a5eCfDBDBFBF3CF2BfF2780D54`

## Key Improvements (Addressing Steward Feedback)

1. **Domain-Specific Evidence Handling & Rubrics:**
   - Supports explicit domains: `onchain`, `scientific`, `financial`, `governance`, and `general`, each applying tailored verification rubrics.
   - Fetches live evidence from submitted `evidence_urls` (up to 3 URLs per submission/challenge) via `gl.nondet.web.render(url, mode="text")` inside the consensus block, recording `evidence_summary` and handling fetch failures gracefully.
2. **Multi-Stage Adjudication Lifecycle:**
   - `PROVISIONAL` → `CHALLENGED` → `ADJUDICATED_UPHELD` / `ADJUDICATED_OVERTURNED` / `ADJUDICATED_NEEDS_REVIEW` → `FINALIZED`.
   - `adjudicate_challenge(statement_id)` performs comparative appellate adjudication, weighing the original evidence summary and rationale against freshly fetched counter-evidence URLs and challenge reasoning.

## Contract Methods (`WORK.py`)

- `__init__(self, initial_statement: str, initial_domain: str, initial_evidence_urls: str) -> None` — Seeds statement `"0"` in `PROVISIONAL` status and sets `owner`.
- `submit_statement(self, statement: str, domain: str, evidence_urls: str) -> str` — Fetches live evidence URLs, evaluates the statement under the domain rubric via `gl.eq_principle.prompt_comparative`, and stores `PROVISIONAL` verdict, confidence, and evidence summary.
- `challenge_statement(self, statement_id: str, challenge_reason: str, counter_evidence_urls: str) -> None` — Transitions a non-finalized statement to `CHALLENGED` and records challenger counter-evidence URLs and reason.
- `adjudicate_challenge(self, statement_id: str) -> str` — Fetches live counter-evidence, runs comparative appellate adjudication, updates verdict/confidence/notes, and transitions status to `ADJUDICATED_UPHELD`, `ADJUDICATED_OVERTURNED`, or `ADJUDICATED_NEEDS_REVIEW`.
- `finalize_statement(self, statement_id: str) -> str` — Owner-only method to lock a non-challenged statement as `FINALIZED`.
- `get_statement(self, statement_id: str) -> str` — Returns full JSON record including domain, evidence, verdict, status, challenge info, and adjudication notes.
- `get_statement_count() -> u256` / `get_status(statement_id: str) -> str` — Read-only state getters.
