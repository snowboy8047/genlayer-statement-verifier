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
    statuses: gl.storage.TreeMap[str, str]
    submitters: gl.storage.TreeMap[str, Address]
    challengers: gl.storage.TreeMap[str, Address]
    challenge_reasons: gl.storage.TreeMap[str, str]
    challenge_evidence_urls: gl.storage.TreeMap[str, str]
    adjudication_notes: gl.storage.TreeMap[str, str]
    challenge_counts: gl.storage.TreeMap[str, u256]

    def __init__(self, initial_statement: str, initial_domain: str, initial_evidence_urls: str) -> None:
        assert len(initial_statement.strip()) > 0, "Initial statement cannot be empty"
        self.owner = gl.message.sender_address
        self.statements["0"] = initial_statement.strip()
        self.domains["0"] = self._normalize_domain(initial_domain)
        self.evidence_urls["0"] = initial_evidence_urls.strip()
        self.evidence_summaries["0"] = "Initial seed statement"
        self.verdicts["0"] = "UNVERIFIED"
        self.confidences["0"] = u256(0)
        self.rationales["0"] = "Seeded at contract deployment; call submit_statement to run live verification."
        self.statuses["0"] = "PROVISIONAL"
        self.submitters["0"] = gl.message.sender_address
        self.challenge_counts["0"] = u256(0)
        self.statement_count = u256(1)

    def _normalize_domain(self, domain: str) -> str:
        d = domain.strip().lower()
        if d in ("onchain", "scientific", "financial", "governance", "general"):
            return d
        return "general"

    def _domain_rubric(self, domain: str) -> str:
        rubrics = {
            "onchain": "Verify against on-chain state, block explorer records, smart contract specs, or official protocol docs. Reject hearsay.",
            "scientific": "Verify against peer-reviewed studies, DOIs, empirical datasets, or institutional research publications.",
            "financial": "Verify against audited financial filings, regulatory disclosures, or authoritative market data.",
            "governance": "Verify against official governance proposals, quorum/vote tallies, and published DAO/protocol specs.",
            "general": "Verify against primary authoritative sources and corroborating factual records.",
        }
        return rubrics.get(domain, rubrics["general"])

    def _fetch_evidence(self, urls_csv: str) -> str:
        urls = [u.strip() for u in urls_csv.split(",") if u.strip().startswith(("http://", "https://"))]
        if not urls:
            return "No external evidence URLs provided."
        chunks = []
        for url in urls[:3]:
            try:
                content = gl.nondet.web.render(url, mode="text")
                snippet = content[:1500].replace("\n", " ").strip()
                chunks.append(f"[FETCHED {url}]: {snippet}")
            except Exception as e:
                chunks.append(f"[FETCH_FAILED {url}]: {str(e)}")
        return "\n".join(chunks)

    def _parse_json(self, raw: str) -> dict:
        cleaned = raw.strip().replace("```json", "").replace("```", "").strip()
        return json.loads(cleaned)

    @gl.public.write
    def submit_statement(self, statement: str, domain: str, evidence_urls: str) -> str:
        stmt = statement.strip()
        assert len(stmt) > 0, "Statement cannot be empty"
        dom = self._normalize_domain(domain)
        urls = evidence_urls.strip()
        rubric = self._domain_rubric(dom)

        def evaluate() -> str:
            fetched = self._fetch_evidence(urls)
            prompt = (
                f"You are a domain-specific fact adjudicator.\n"
                f"Domain: {dom}\nDomain Rubric: {rubric}\n"
                f"Statement: {stmt}\n"
                f"Live Fetched Evidence:\n{fetched}\n\n"
                f"Return ONLY valid JSON with keys: "
                f'"verdict" ("TRUE", "FALSE", or "UNVERIFIED"), '
                f'"confidence" (integer 0-100), '
                f'"evidence_summary" (concise summary of what the fetched evidence showed), '
                f'"rationale" (clear reasoning tied to the domain rubric).'
            )
            return gl.nondet.exec_prompt(prompt)

        raw = gl.eq_principle.prompt_comparative(
            evaluate,
            "Verdicts must match exactly; confidence within 15 points; evidence summary and rationale must agree on key facts.",
        )
        data = self._parse_json(raw)
        verdict = str(data.get("verdict", "UNVERIFIED")).upper()
        if verdict not in ("TRUE", "FALSE", "UNVERIFIED"):
            verdict = "UNVERIFIED"
        conf = max(0, min(100, int(data.get("confidence", 50))))

        sid = str(self.statement_count)
        self.statements[sid] = stmt
        self.domains[sid] = dom
        self.evidence_urls[sid] = urls
        self.evidence_summaries[sid] = str(data.get("evidence_summary", ""))[:500]
        self.verdicts[sid] = verdict
        self.confidences[sid] = u256(conf)
        self.rationales[sid] = str(data.get("rationale", ""))[:1000]
        self.statuses[sid] = "PROVISIONAL"
        self.submitters[sid] = gl.message.sender_address
        self.challenge_counts[sid] = u256(0)
        self.statement_count = u256(int(self.statement_count) + 1)
        return sid

    @gl.public.write
    def challenge_statement(self, statement_id: str, challenge_reason: str, counter_evidence_urls: str) -> None:
        assert statement_id in self.statements, "Statement not found"
        status = self.statuses[statement_id]
        assert status in ("PROVISIONAL", "ADJUDICATED_UPHELD", "ADJUDICATED_OVERTURNED", "ADJUDICATED_NEEDS_REVIEW"), (
            f"Cannot challenge statement in status {status}"
        )
        reason = challenge_reason.strip()
        assert len(reason) > 0, "Challenge reason cannot be empty"
        self.challengers[statement_id] = gl.message.sender_address
        self.challenge_reasons[statement_id] = reason
        self.challenge_evidence_urls[statement_id] = counter_evidence_urls.strip()
        self.challenge_counts[statement_id] = u256(int(self.challenge_counts.get(statement_id, u256(0))) + 1)
        self.statuses[statement_id] = "CHALLENGED"

    @gl.public.write
    def adjudicate_challenge(self, statement_id: str) -> str:
        assert statement_id in self.statements, "Statement not found"
        assert self.statuses[statement_id] == "CHALLENGED", "Statement must be in CHALLENGED status"

        stmt = self.statements[statement_id]
        dom = self.domains[statement_id]
        rubric = self._domain_rubric(dom)
        orig_verdict = self.verdicts[statement_id]
        orig_rationale = self.rationales[statement_id]
        orig_evidence = self.evidence_summaries.get(statement_id, "")
        reason = self.challenge_reasons[statement_id]
        counter_urls = self.challenge_evidence_urls.get(statement_id, "")

        def adjudicate() -> str:
            counter_fetched = self._fetch_evidence(counter_urls)
            prompt = (
                f"You are an appellate adjudicator resolving a formal challenge.\n"
                f"Domain: {dom}\nDomain Rubric: {rubric}\n"
                f"Statement: {stmt}\n"
                f"Original Verdict: {orig_verdict}\n"
                f"Original Evidence Summary: {orig_evidence}\n"
                f"Original Rationale: {orig_rationale}\n"
                f"Challenge Reason: {reason}\n"
                f"Live Counter-Evidence:\n{counter_fetched}\n\n"
                f"Weigh the original evidence against the counter-evidence and return ONLY valid JSON with keys: "
                f'"decision" ("UPHELD", "OVERTURNED", or "NEEDS_REVIEW"), '
                f'"final_verdict" ("TRUE", "FALSE", or "UNVERIFIED"), '
                f'"confidence" (integer 0-100), '
                f'"adjudication_note" (comparative explanation of why original verdict was upheld or overturned).'
            )
            return gl.nondet.exec_prompt(prompt)

        raw = gl.eq_principle.prompt_comparative(
            adjudicate,
            "Adjudication decision and final_verdict must match; confidence within 15 points; adjudication_note must agree.",
        )
        data = self._parse_json(raw)
        decision = str(data.get("decision", "NEEDS_REVIEW")).upper()
        if decision not in ("UPHELD", "OVERTURNED", "NEEDS_REVIEW"):
            decision = "NEEDS_REVIEW"
        final_verdict = str(data.get("final_verdict", orig_verdict)).upper()
        if final_verdict not in ("TRUE", "FALSE", "UNVERIFIED"):
            final_verdict = orig_verdict
        conf = max(0, min(100, int(data.get("confidence", 50))))
        note = str(data.get("adjudication_note", ""))[:1000]

        self.verdicts[statement_id] = final_verdict
        self.confidences[statement_id] = u256(conf)
        self.adjudication_notes[statement_id] = note
        self.statuses[statement_id] = f"ADJUDICATED_{decision}"
        return self.statuses[statement_id]

    @gl.public.write
    def finalize_statement(self, statement_id: str) -> str:
        assert statement_id in self.statements, "Statement not found"
        assert gl.message.sender_address == self.owner, "Only owner can finalize"
        status = self.statuses[statement_id]
        assert status != "CHALLENGED", "Cannot finalize while CHALLENGED; adjudicate first"
        self.statuses[statement_id] = "FINALIZED"
        return "FINALIZED"

    @gl.public.view
    def get_statement(self, statement_id: str) -> str:
        assert statement_id in self.statements, "Statement not found"
        return json.dumps({
            "id": statement_id,
            "statement": self.statements[statement_id],
            "domain": self.domains[statement_id],
            "evidence_urls": self.evidence_urls.get(statement_id, ""),
            "evidence_summary": self.evidence_summaries.get(statement_id, ""),
            "verdict": self.verdicts[statement_id],
            "confidence": int(self.confidences[statement_id]),
            "rationale": self.rationales[statement_id],
            "status": self.statuses[statement_id],
            "challenge_count": int(self.challenge_counts.get(statement_id, u256(0))),
            "challenge_reason": self.challenge_reasons.get(statement_id, ""),
            "challenge_evidence_urls": self.challenge_evidence_urls.get(statement_id, ""),
            "adjudication_note": self.adjudication_notes.get(statement_id, ""),
        })

    @gl.public.view
    def get_statement_count(self) -> u256:
        return self.statement_count

    @gl.public.view
    def get_status(self, statement_id: str) -> str:
        assert statement_id in self.statements, "Statement not found"
        return self.statuses[statement_id]
