# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import json
import genlayer as gl
from genlayer.types import *


class StatementVerifier(gl.contract.Contract):
    owner: Address
    statement_count: u256
    statements: gl.storage.TreeMap[str, str]
    domains: gl.storage.TreeMap[str, str]
    evidence_urls: gl.storage.TreeMap[str, str]
    evidence_summaries: gl.storage.TreeMap[str, str]
    verdicts: gl.storage.TreeMap[str, str]
    confidences: gl.storage.TreeMap[str, u256]
    rationales: gl.storage.TreeMap[str, str]
    submitters: gl.storage.TreeMap[str, Address]
    challengers: gl.storage.TreeMap[str, str]
    challenge_reasons: gl.storage.TreeMap[str, str]
    challenge_outcomes: gl.storage.TreeMap[str, str]
    statuses: gl.storage.TreeMap[str, str]

    def __init__(self):
        self.owner = gl.message.sender_address
        self.statement_count = u256(0)

    def _safe_json_loads(self, raw: str) -> dict:
        text = raw.strip()
        if "```json" in text:
            text = text.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in text:
            text = text.split("```", 1)[1].split("```", 1)[0].strip()
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end >= start:
            text = text[start:end + 1]
        return json.loads(text)

    def _parse_verdict_payload(self, raw: str) -> dict:
        data = self._safe_json_loads(raw)
        verdict = str(data.get("verdict", "UNVERIFIED")).upper()
        if verdict not in ("TRUE", "FALSE", "UNVERIFIED"):
            verdict = "UNVERIFIED"
        try:
            confidence = int(data.get("confidence", 0))
        except Exception:
            confidence = 0
        if confidence < 0:
            confidence = 0
        if confidence > 100:
            confidence = 100
        rationale = str(data.get("rationale", "No rationale provided.")).strip()
        if not rationale:
            rationale = "No rationale provided."
        return {"verdict": verdict, "confidence": confidence, "rationale": rationale}

    @gl.public.write
    def submit_and_verify_statement(self, statement: str, domain: str, evidence_url: str) -> str:
        stmt = statement.strip()
        dom = domain.strip()
        url = evidence_url.strip()
        if not stmt:
            raise ValueError("Statement cannot be empty.")
        if not dom:
            raise ValueError("Domain cannot be empty.")
        if not (url.startswith("http://") or url.startswith("https://")):
            raise ValueError("Evidence URL must start with http:// or https://.")

        self.statement_count = u256(int(self.statement_count) + 1)
        sid = str(int(self.statement_count))

        self.statements[sid] = stmt
        self.domains[sid] = dom
        self.evidence_urls[sid] = url
        self.submitters[sid] = gl.message.sender_address
        self.challengers[sid] = ""
        self.challenge_reasons[sid] = ""
        self.challenge_outcomes[sid] = ""

        def fetch_and_evaluate() -> str:
            page_text = gl.nondet.web.render(url, mode="text")
            prompt = (
                "You are an objective fact-checking verifier.\n"
                f"Domain: {dom}\n"
                f"Statement: {stmt}\n"
                f"Evidence URL: {url}\n"
                f"Retrieved Evidence:\n{page_text[:6000]}\n\n"
                "Evaluate whether the retrieved evidence supports, contradicts, or is insufficient "
                "to verify the statement.\n"
                "Respond ONLY with valid JSON matching this schema:\n"
                '{"verdict": "TRUE" | "FALSE" | "UNVERIFIED", "confidence": 0-100, "rationale": "concise explanation"}'
            )
            return gl.nondet.exec_prompt(prompt)

        raw = gl.eq_principle.strict_eq(fetch_and_evaluate)
        parsed = self._parse_verdict_payload(raw)
        self.evidence_summaries[sid] = "Fetched from " + url
        self.verdicts[sid] = parsed["verdict"]
        self.confidences[sid] = u256(parsed["confidence"])
        self.rationales[sid] = parsed["rationale"]
        self.statuses[sid] = "VERIFIED"

        return json.dumps({
            "statement_id": sid,
            "verdict": parsed["verdict"],
            "confidence": parsed["confidence"],
            "rationale": parsed["rationale"],
            "status": "VERIFIED",
        })

    @gl.public.write
    def challenge_statement(self, statement_id: str, reason: str, counter_evidence_url: str) -> str:
        sid = statement_id.strip()
        rsn = reason.strip()
        curl = counter_evidence_url.strip()
        if sid not in self.statements:
            raise ValueError("Statement ID not found.")
        if self.statuses[sid] != "VERIFIED":
            raise ValueError("Only VERIFIED statements can be challenged.")
        if not rsn:
            raise ValueError("Challenge reason cannot be empty.")
        if not (curl.startswith("http://") or curl.startswith("https://")):
            raise ValueError("Counter-evidence URL must start with http:// or https://.")

        self.challengers[sid] = str(gl.message.sender_address)
        self.challenge_reasons[sid] = rsn
        self.statuses[sid] = "CHALLENGED"

        stmt = self.statements[sid]
        dom = self.domains[sid]
        orig_url = self.evidence_urls[sid]
        orig_verdict = self.verdicts[sid]
        orig_rationale = self.rationales[sid]

        def adjudicate_challenge() -> str:
            orig_text = gl.nondet.web.render(orig_url, mode="text")
            counter_text = gl.nondet.web.render(curl, mode="text")
            prompt = (
                "You are an appellate fact-checking adjudicator.\n"
                f"Domain: {dom}\n"
                f"Statement: {stmt}\n"
                f"Original Verdict: {orig_verdict}\n"
                f"Original Rationale: {orig_rationale}\n"
                f"Original Evidence URL: {orig_url}\n"
                f"Original Evidence:\n{orig_text[:3500]}\n\n"
                f"Challenge Reason: {rsn}\n"
                f"Counter-Evidence URL: {curl}\n"
                f"Counter-Evidence:\n{counter_text[:3500]}\n\n"
                "Decide whether the original verdict is UPHELD or OVERTURNED.\n"
                "Respond ONLY with valid JSON matching this schema:\n"
                '{"decision": "UPHELD" | "OVERTURNED", "final_verdict": "TRUE" | "FALSE" | "UNVERIFIED", "confidence": 0-100, "rationale": "concise explanation"}'
            )
            return gl.nondet.exec_prompt(prompt)

        raw = gl.eq_principle.strict_eq(adjudicate_challenge)
        data = self._safe_json_loads(raw)
        decision = str(data.get("decision", "UPHELD")).upper()
        if decision not in ("UPHELD", "OVERTURNED"):
            decision = "UPHELD"
        final_verdict = str(data.get("final_verdict", orig_verdict)).upper()
        if final_verdict not in ("TRUE", "FALSE", "UNVERIFIED"):
            final_verdict = orig_verdict
        if decision == "UPHELD":
            final_verdict = orig_verdict
        elif decision == "OVERTURNED":
            if final_verdict == orig_verdict:
                if orig_verdict == "TRUE":
                    final_verdict = "FALSE"
                elif orig_verdict == "FALSE":
                    final_verdict = "TRUE"

        try:
            confidence = int(data.get("confidence", int(self.confidences[sid])))
        except Exception:
            confidence = int(self.confidences[sid])
        if confidence < 0:
            confidence = 0
        if confidence > 100:
            confidence = 100
        rationale = str(data.get("rationale", orig_rationale)).strip()
        if not rationale:
            rationale = orig_rationale

        self.verdicts[sid] = final_verdict
        self.confidences[sid] = u256(confidence)
        self.rationales[sid] = rationale
        self.challenge_outcomes[sid] = decision
        self.statuses[sid] = "FINALIZED"

        return json.dumps({
            "statement_id": sid,
            "decision": decision,
            "final_verdict": final_verdict,
            "confidence": confidence,
            "rationale": rationale,
            "status": "FINALIZED",
        })

    @gl.public.view
    def get_statement(self, statement_id: str) -> str:
        sid = statement_id.strip()
        if sid not in self.statements:
            raise ValueError("Statement ID not found.")
        return json.dumps({
            "statement_id": sid,
            "statement": self.statements[sid],
            "domain": self.domains[sid],
            "evidence_url": self.evidence_urls[sid],
            "verdict": self.verdicts[sid],
            "confidence": int(self.confidences[sid]),
            "rationale": self.rationales[sid],
            "submitter": str(self.submitters[sid]),
            "challenger": self.challengers[sid],
            "challenge_reason": self.challenge_reasons[sid],
            "challenge_outcome": self.challenge_outcomes[sid],
            "status": self.statuses[sid],
        })

    @gl.public.view
    def get_statement_count(self) -> int:
        return int(self.statement_count)
