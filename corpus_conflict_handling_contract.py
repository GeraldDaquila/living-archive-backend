"""Question-scoped contract for handling conflicting ideas within a corpus.

This contract supplies a traceable method without claiming that the Living
Archive has formally adopted a procedure unless a canonical source establishes
that fact. It preserves unresolved tensions rather than manufacturing consensus.
"""
import re
from typing import Any, Dict

VERSION = "1.0.0"


def is_corpus_conflict_handling_question(question: str) -> bool:
    q = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    corpus = bool(re.search(r"\b(?:corpus|collection of texts|body of texts|archive texts)\b", q))
    conflict = bool(re.search(r"\b(?:conflict(?:ing)?|contradict(?:ion|ory|ions)?|tension|incompatible|divergent)\b", q))
    handling = bool(re.search(r"\b(?:handle|handled|handling|address|manage|preserve|reconcile|approach)\b", q))
    return corpus and conflict and handling


def _checks(response: str) -> Dict[str, bool]:
    text = re.sub(r"\s+", " ", str(response or "")).strip().casefold()
    return {
        "preserve_original_claims_and_provenance": all(re.search(p, text) for p in (
            r"\b(?:preserve|retain|record)\b", r"\b(?:original wording|exact wording|source)\b",
            r"\b(?:location|passage|author|date|version|provenance)\b",
        )),
        "classify_the_kind_of_tension": all(re.search(p, text) for p in (
            r"\b(?:classify|distinguish|identify)\b",
            r"\b(?:empirical|factual)\b", r"\b(?:interpretive|semantic|definitional)\b",
            r"\b(?:normative|value|ontological)\b",
        )),
        "compare_terms_scope_and_conditions": all(re.search(p, text) for p in (
            r"\b(?:meaning|terms|definitions|referents)\b",
            r"\b(?:scope|time|context|conditions|population|scale)\b",
        )),
        "trace_evidence_and_uncertainty": all(re.search(p, text) for p in (
            r"\b(?:evidence|support)\b", r"\b(?:counterevidence|disconfirming|contrary evidence)\b",
            r"\b(?:quality|independence|independent|uncertainty|confidence)\b",
        )),
        "consider_alternative_explanations": bool(re.search(r"\b(?:alternative explanations?|competing interpretations?|counterexamples?)\b", text)),
        "attempt_fair_nonforced_reconciliation": all(re.search(p, text) for p in (
            r"\b(?:fair|charitable)\b", r"\b(?:reconcil|both claims|both positions)\b",
            r"\b(?:do not|don't|never)\b.{0,100}\b(?:force|invent|manufacture|erase)\b",
        )),
        "preserve_unresolved_tensions_and_revision_conditions": all(re.search(p, text) for p in (
            r"\b(?:unresolved|remain open|retain the tension)\b",
            r"\b(?:what evidence|what would resolve|conditions? for revision|revisit)\b",
        )),
        "distinguish_empirical_from_value_or_ontological_disputes": all(re.search(p, text) for p in (
            r"\bempirical\b", r"\b(?:value|normative|ontological)\b",
            r"\b(?:not settled|cannot be settled|not reducible)\b",
        )),
        "include_an_operational_record_or_example": bool(re.search(r"\b(?:record|ledger|case|example|illustrat)\b", text))
            and bool(re.search(r"\b(?:claim|position|passage)\b", text)),
        "avoid_unverified_archive_doctrine_claims": bool(re.search(r"\b(?:not assume|do not assume|unless a canonical source|verified canonical source|not claim)\b", text)),
    }


def evaluate_corpus_conflict_handling_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_corpus_conflict_handling_question(question)
    if not applies:
        return {"version": VERSION, "applies": False, "passed": True, "missing": []}
    checks = _checks(response)
    missing = [name for name, passed in checks.items() if not passed]
    return {"version": VERSION, "applies": True, "passed": not missing, "checks": checks, "missing": missing}


def build_corpus_conflict_handling_recovery() -> str:
    return (
        "Treat conflicting ideas in a corpus as relationships to investigate, not defects to erase or differences to harmonize automatically. "
        "Begin by preserving each claim in its original wording and recording its source, author or originating context, exact passage or location, "
        "date or version, and the evidence on which it rests. Keep later interpretation separate from what the source itself says.\n\n"
        "1. **Classify the tension.** Identify whether it is factual or empirical, definitional or semantic, interpretive, contextual, methodological, "
        "normative or value-based, or ontological. More than one kind may be present. Do not treat a disagreement about values or what exists as though "
        "it were automatically a factual question that more data alone can settle; these disputes are not reducible to empirical adjudication.\n\n"
        "2. **Compare like with like.** Examine the meaning of key terms and their referents, then compare time, scope, scale, population, context, "
        "and conditions. Check for qualifications, exceptions, changes in terminology, and differences between a source's claim and a later reader's "
        "interpretation. An apparent conflict may depend on unlike terms or unlike conditions.\n\n"
        "3. **Trace the evidence on each side.** Record what supports each position, the strongest counterevidence, source provenance, evidence quality, "
        "independence, and material uncertainty. Consider alternative explanations and counterexamples. Do not give two claims equal evidentiary weight "
        "merely because both are present, and do not dismiss a position simply because it is unfamiliar.\n\n"
        "4. **Attempt a fair reconciliation.** Read each passage in context and ask whether a defensible interpretation can preserve both claims without "
        "changing their meaning or inventing qualifications. If the evidence establishes that one claim is mistaken or narrower than first understood, "
        "record the reason and the limits of that conclusion. Do not force consensus, erase the original wording, or manufacture a synthesis the sources "
        "do not support.\n\n"
        "5. **Record the disposition.** Mark the tension as resolved by evidence, explained by scope or meaning, still contested, or unresolved because "
        "the evidence is incomplete. For an unresolved case, state what is unknown, what evidence or source comparison could change the assessment, and "
        "when it should be revisited. Preserve a revision history so later correction adds to the record rather than silently replacing it.\n\n"
        "For example, one passage may describe a practice as universal while another describes it as context-dependent. Before calling this a contradiction, "
        "check whether they refer to the same practice, population, period, and conditions; then inspect the evidence and qualifications in both passages. "
        "If the scope differs, record that explanation. If the claims remain incompatible under the same conditions, retain the contradiction as established "
        "and document the evidence. If the passages are insufficient, leave the case open.\n\n"
        "This is a general corpus-reading method. Do not assume it is a formally adopted Living Archive procedure unless a canonical source verified for that procedure says so. "
        "The aim is neither forced unity nor the celebration of disagreement: it is a transparent record of what each source says, what the evidence supports, "
        "what remains contested, and what could responsibly change the conclusion."
    )


def build_corpus_conflict_handling_instruction(question: str) -> str:
    if not is_corpus_conflict_handling_question(question):
        return ""
    return (
        "CORPUS-CONFLICT HANDLING — QUESTION-SCOPED: Answer with an operational method. Preserve exact claims and source provenance; classify the tension "
        "(factual/empirical, definitional/semantic, interpretive, contextual, methodological, normative/value-based, ontological); compare terms, referents, "
        "time, scope, scale, population, and conditions; trace support, counterevidence, provenance, quality, independence, and uncertainty for each side; "
        "consider alternatives; attempt fair reconciliation without inventing harmonization; record resolved, contested, or unresolved status, revision "
        "history, and what evidence would change the assessment. Do not equate presence with equal evidentiary weight. Do not reduce value or ontological "
        "differences to empirical disputes. Do not claim this is formal Living Archive doctrine without a verified canonical source. Preserve the visitor's agency."
    )
