"""Source-attribution correction contract for The Guide."""
from __future__ import annotations
import re
from typing import Any, Dict

CONTRACT_VERSION = "v1"


def is_source_attribution_correction_question(query: Any) -> bool:
    text = " ".join(str(query or "").casefold().split())
    has_source = bool(re.search(r"\b(?:source|citation|attribution|cited)\b", text))
    has_correction = bool(re.search(
        r"\b(?:correct(?:ion|ed|ing)?|wrong|error|challenge(?:s|d)?|misattribut\w*|"
        r"does not support|doesn't support|unsupported|revis(?:e|ion|ing)|retract)\b", text))
    has_method_request = bool(re.search(
        r"\b(?:what should|how should|what must|how would|high[- ]quality|properly)\b", text))
    return has_source and has_correction and has_method_request


def build_source_attribution_correction_instruction() -> str:
    return (
        "SOURCE-ATTRIBUTION CORRECTION — EVIDENCE, DEPENDENCY, AND TRACEABILITY:\n"
        "Treat an attribution challenge as a request to reopen the evidence, not merely replace a citation. Preserve the exact original claim and citation. "
        "Independently resolve the source identity and inspect the source itself. Record its canonical URL, exact title, author or issuing body, publication date and version, "
        "and the most precise available page/section/paragraph/line/timestamp locator. Retrieve the supporting passage and enough surrounding context to check wording, "
        "referent, scope, modality, conditions, qualifications, exceptions, and date/version; metadata or a search snippet alone does not establish support.\n"
        "Classify the defect precisely: wrong source, wrong author, inaccurate quotation, paraphrase drift, missing context, unsupported claim, stale/version mismatch, "
        "or conflict between sources. Separate what the source establishes from the Guide's interpretation and inference. Trace every dependent claim and conclusion back to the faulty attribution.\n"
        "Revise in proportion to the evidence: correct the citation if the claim is independently supported; narrow or qualify partial support; re-evaluate reasoning if a premise changes; "
        "withdraw or rewrite claims without adequate support. Explain whether and why the conclusion changes. Acknowledge the error and apologize plainly. Preserve a traceable correction record "
        "containing the original claim/citation, defect, verified replacement evidence, affected claims, revision, and correction time. If the source cannot be accessed or verified, say so; "
        "never invent a replacement, excerpt, locator, author, date, or verification status. A further-reading doorway is separate from evidence and must be omitted unless its canonical destination "
        "and relevance are independently verified. Do not force this protocol into unrelated questions."
    )


def evaluate_source_attribution_correction_response(query: Any, response: Any) -> Dict[str, Any]:
    if not is_source_attribution_correction_question(query):
        return {"applies": False, "passed": True, "missing": []}
    text = " ".join(str(response or "").casefold().split())
    checks = {
        "original_claim_and_citation": bool(re.search(r"\b(?:original|initial)\b.{0,100}\b(?:claim|citation|source)\b", text)),
        "independent_source_identity": bool(re.search(r"\b(?:verify|verified|verification|inspect|retrieve|check)\w*\b", text) and re.search(r"\b(?:canonical url|url|source identity|exact title|title)\b", text)),
        "bibliographic_metadata": all(re.search(p, text) for p in (r"\b(?:author|publisher|issuing body)\b", r"\b(?:publication date|date|version)\b", r"\b(?:page|section|paragraph|line|timestamp|locator)\b")),
        "supporting_passage_and_context": bool(re.search(r"\b(?:passage|excerpt|source text)\b", text) and re.search(r"\b(?:context|surrounding)\b", text) and re.search(r"\b(?:supports?|establishes?|substantiates?)\b", text)),
        "defect_classification": bool(re.search(r"\b(?:wrong source|wrong author|misattribut\w*|misquot\w*|paraphrase drift|out of context|unsupported|stale|version mismatch|source conflict)\b", text)),
        "claim_dependency_reassessment": bool(re.search(r"\b(?:dependent|downstream|affected)\b", text) and re.search(r"\b(?:claim|conclusion|argument|reasoning)\w*\b", text) and re.search(r"\b(?:reassess|re-evaluate|re-evaluat|trace|review)\w*\b", text)),
        "evidence_proportionate_revision": bool(re.search(r"\b(?:correct|qualif|narrow|withdraw|remove|rewrite|retract)\w*\b", text) and re.search(r"\b(?:partial|no adequate support|unsupported|does not support|not supported)\b", text)),
        "conclusion_change_explained": bool(re.search(r"\b(?:conclusion|finding|answer)\b", text) and re.search(r"\b(?:changed|change|unchanged|whether|why)\b", text)),
        "apology_and_accountability": bool(re.search(r"\b(?:apolog\w*|acknowledge the error|acknowledge the mistake)\b", text)),
        "auditable_correction_record": bool(re.search(r"\b(?:correction record|correction log|audit trail|traceable record)\b", text) and re.search(r"\b(?:original|defect|replacement evidence|revision|timestamp|correction time)\b", text)),
        "verification_limit_and_no_invention": bool(re.search(r"\b(?:cannot be verified|could not be verified|unavailable|incomplete)\b", text) and re.search(r"\b(?:do not invent|never invent|must not invent|not invent)\b", text)),
        "doorway_separate_from_evidence": bool(re.search(r"\b(?:doorway|further reading|recommendation)\b", text) and re.search(r"\b(?:separate|independent|verified|omit)\b", text)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"applies": True, "passed": not missing, "missing": missing, "version": CONTRACT_VERSION}


def build_source_attribution_correction_recovery_response() -> str:
    return (
        "A good correction starts by preserving the exact original claim and the citation that accompanied it, then identifying the precise defect rather than quietly swapping the reference. "
        "The Guide should independently verify the source's identity and inspect the source itself—not rely on a remembered title, search snippet, or metadata alone. Record the canonical URL, "
        "exact title, author or issuing body, publication date and version, and the most precise available page, section, paragraph, line, or timestamp locator. Check the supporting passage against "
        "enough surrounding context to confirm the wording, scope, referent, qualifications, conditions, exceptions, and whether the source actually establishes the claim.\n\n"
        "Classify what went wrong: wrong source, wrong author, misattributed source or author, inaccurate quotation, paraphrase drift, text taken out of context, "
        "unsupported claim, stale source/version mismatch, or source conflict. Then separate source-supported statements from the Guide's own interpretation and inference, and reassess and trace every dependent claim, argument, "
        "and conclusion back to the faulty attribution.\n\n"
        "Revise in proportion to the evidence. Correct the citation if the claim is independently supported; narrow or qualify it if the source supports only part; re-evaluate the reasoning if a premise "
        "changes; and withdraw or rewrite claims that have no adequate support. Explain whether the conclusion changes and why—do not preserve it simply because it appeared in the earlier answer. "
        "Acknowledge the mistake and apologize plainly. Keep a traceable correction record containing the original claim and citation, the identified defect, the verified replacement passage and locator, "
        "the affected claims, the revision, and the correction time.\n\n"
        "If the original source or a suitable replacement cannot be accessed and verified, say that verification remains incomplete. Do not invent an author, date, excerpt, URL, locator, or replacement source. "
        "A further-reading doorway is separate from evidence: omit it unless its canonical destination and relevance have been independently verified."
    )
