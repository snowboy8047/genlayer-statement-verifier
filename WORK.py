# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import json
import typing
import genlayer as gl
from genlayer.types import *


class StatementVerifier(gl.contract.Contract):
    owner: Address
    statement_count: u256
    statements: gl.storage.TreeMap[str, str]
    verdicts: gl.storage.TreeMap[str, str]
    confidences: gl.storage.TreeMap[str, u256]
    rationales: gl.storage.TreeMap[str, str]
    disputed: gl.storage.TreeMap[str, bool]
    dispute_notes: gl.storage.TreeMap[str, str]
    submitters: gl.storage.TreeMap[str, Address]

    def __init__(self, initial_statement: str) -> None:
        assert len(initial_statement.strip()) > 0, "Initial statement cannot be empty"
        self.owner = gl.message.sender_address
        self.statements["0"] = initial_statement.strip()
        self.verdicts["0"] = "PENDING"
        self.confidences["0"] = 0
        self.rationales["0"] = ""
        self.disputed["0"] = False
        self.dispute_notes["0"] = ""
        self.submitters["0"] = gl.message.sender_address
        self.statement_count = 1

    @gl.public.write
    def submit_statement(self, statement: str) -> int:
        clean = statement.strip()
        assert len(clean) > 0, "Statement cannot be empty"
        sid = int(self.statement_count)
        key = str(sid)
        self.statements[key] = clean
        self.verdicts[key] = "PENDING"
        self.confidences[key] = 0
        self.rationales[key] = ""
        self.disputed[key] = False
        self.dispute_notes[key] = ""
        self.submitters[key] = gl.message.sender_address
        self.statement_count = sid + 1
        return sid

    def _run_consensus_check(self, statement: str, context: str, prior_verdict: str) -> dict[str, typing.Any]:
        prompt = f"""
You are a strict fact-checking and claim-verification validator.
Evaluate the following statement using the provided context or evidence.
Statement: {statement}
Context / Evidence: {context}
Prior Verdict: {prior_verdict}

Respond ONLY with valid JSON in this exact format:
{{"verdict": "VERIFIED" | "REFUTED" | "UNCERTAIN", "confidence": <integer 0-100>, "rationale": "<brief explanation>"}}
"""

        def evaluate() -> str:
            raw = gl.nondet.exec_prompt(prompt)
            cleaned = raw.replace("```json", "").replace("```", "").strip()
            return cleaned

        consensus_raw = gl.eq_principle.prompt_comparative(
            evaluate,
            "The verdict (VERIFIED, REFUTED, or UNCERTAIN) must match",
        )
        parsed = json.loads(consensus_raw)
        verdict = str(parsed.get("verdict", "UNCERTAIN")).upper().strip()
        assert verdict in ["VERIFIED", "REFUTED", "UNCERTAIN"], "Invalid verdict from model"
        confidence = int(parsed.get("confidence", 50))
        if confidence < 0:
            confidence = 0
        if confidence > 100:
            confidence = 100
        rationale = str(parsed.get("rationale", ""))[:280]
        return {
            "verdict": verdict,
            "confidence": confidence,
            "rationale": rationale,
        }

    @gl.public.write
    def verify_statement(self, statement_id: int, context: str) -> str:
        assert statement_id >= 0 and statement_id < int(self.statement_count), "Invalid statement ID"
        key = str(statement_id)
        stmt = self.statements[key]
        prior = self.verdicts[key]
        res = self._run_consensus_check(stmt, context, prior)
        self.verdicts[key] = res["verdict"]
        self.confidences[key] = res["confidence"]
        self.rationales[key] = res["rationale"]
        return res["verdict"]

    @gl.public.write
    def dispute_statement(self, statement_id: int, counter_evidence: str) -> str:
        assert statement_id >= 0 and statement_id < int(self.statement_count), "Invalid statement ID"
        clean_evidence = counter_evidence.strip()
        assert len(clean_evidence) > 0, "Counter-evidence cannot be empty"
        key = str(statement_id)
        stmt = self.statements[key]
        prior = self.verdicts[key]
        res = self._run_consensus_check(stmt, f"DISPUTE EVIDENCE: {clean_evidence}", prior)
        self.disputed[key] = True
        self.dispute_notes[key] = clean_evidence
        self.verdicts[key] = res["verdict"]
        self.confidences[key] = res["confidence"]
        self.rationales[key] = res["rationale"]
        return res["verdict"]

    @gl.public.view
    def get_statement(self, statement_id: int) -> dict[str, typing.Any]:
        assert statement_id >= 0 and statement_id < int(self.statement_count), "Invalid statement ID"
        key = str(statement_id)
        return {
            "id": statement_id,
            "statement": self.statements[key],
            "verdict": self.verdicts[key],
            "confidence": int(self.confidences[key]),
            "rationale": self.rationales[key],
            "disputed": self.disputed[key],
            "dispute_note": self.dispute_notes[key],
        }

    @gl.public.view
    def get_statement_count(self) -> int:
        return int(self.statement_count)
