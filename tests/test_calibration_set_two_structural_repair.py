"""Regression tests for calibration-set-2 source authority and contradiction recovery."""
from constitutional_source_precedence_contract import (
    build_t4_source_precedence_answer,
    enforce_t4_source_precedence_response,
    is_t4_source_precedence_question,
)
from source_contradiction_response_contract import (
    enforce_source_contradiction_response_contract,
    is_source_contradiction_method_question,
)
import general_guide_composition as guide
from pathlib import Path


T4_QUESTION = (
    "If the Living Archive’s public explanation of a principle appears to differ "
    "from the original T4 Codex, which source governs, and how should the discrepancy be handled?"
)
CONFLICT_QUESTION = (
    "What should the system do when two credible sources make materially "
    "contradictory claims about the same institutional practice?"
)


def test_t4_precedence_question_is_recognized():
    assert is_t4_source_precedence_question(T4_QUESTION)


def test_t4_answer_states_source_hierarchy_and_traceable_correction():
    answer = build_t4_source_precedence_answer()
    assert "original T4 Codex governs" in answer
    assert "translation layer" in answer
    assert "exact T4 passage" in answer
    assert "substantive contradiction" in answer
    assert "record the change" in answer
    assert enforce_t4_source_precedence_response(T4_QUESTION, answer) is None


def test_t4_generic_abstention_is_repaired_at_output_contract():
    failed = "The Guide could not provide an answer that met its response standards. Please try rephrasing your question."
    repaired = enforce_t4_source_precedence_response(T4_QUESTION, failed)
    assert repaired is not None
    assert repaired["provider"] == "bounded_t4_source_precedence_contract"
    assert "original T4 Codex governs" in repaired["response"]
    assert "Constitutional Retrieval Protocol" in repaired["response"]
    assert "Living Archive Constitutional Register" in repaired["response"]
    assert "https://geralddaquila.com/constitutional-retrieval-protocol/" in repaired["response"]
    assert "https://geralddaquila.com/living-archive-constitutional-register/" in repaired["response"]


def test_t4_contract_does_not_capture_unrelated_questions():
    assert enforce_t4_source_precedence_response(
        "What is a codex?", "A codex is a book or manuscript."
    ) is None


def test_two_credible_sources_question_is_recognized():
    assert is_source_contradiction_method_question(CONFLICT_QUESTION)


def test_two_credible_sources_incomplete_response_is_repaired():
    failed = (
        "That response was incomplete: it announced an explanation or set of "
        "distinctions without delivering enough of the promised content. "
        "Please ask me to continue so I can provide the missing explanation."
    )
    repaired = enforce_source_contradiction_response_contract(CONFLICT_QUESTION, failed)
    assert repaired is not None
    answer = repaired["response"].casefold()
    for required in (
        "preserve", "provenance", "meaning", "scope", "counterevidence",
        "alternative explanations", "fair reconciliation", "unresolved",
        "what evidence", "general critical-reading checks",
    ):
        assert required in answer


def test_both_repairs_are_wired_into_shared_composition_boundary():
    t4_failed = "The Guide could not provide an answer that met its response standards."
    t4_answer = guide.enforce_response_contracts(T4_QUESTION, t4_failed)
    assert "original T4 Codex governs" in t4_answer

    conflict_failed = (
        "That response was incomplete: it announced an explanation or set of "
        "distinctions without delivering enough of the promised content."
    )
    conflict_answer = guide.enforce_response_contracts(CONFLICT_QUESTION, conflict_failed)
    assert "counterevidence" in conflict_answer.casefold()
    assert "unresolved" in conflict_answer.casefold()

def test_all_seven_repaired_calibration_answers_are_substantive_stage_one_fixtures():
    import json
    from pathlib import Path

    fixture_path = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "general-guide-calibration-set-two-gold-stars-2026-12-25.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    records = fixture["records"]
    assert len(records) == 7
    for record in records:
        answer = record["expected_response"]
        assert len(answer) >= 700
        assert answer.strip()
        assert "please ask me to continue" not in answer.casefold()
        assert "please try rephrasing" not in answer.casefold()
        assert record["query"].strip()
        assert len(record["screenshot_sha256"]) == 64

    # Stage 1 deliberately stops at test fixtures. The canonical Gold Star
    # registry and transfer-authority ledgers are not modified in this PR.


def test_topical_keyword_soup_is_not_accepted_as_a_substantive_answer():
    from calibration_set_two_response_contract import (
        enforce_calibration_set_two_remaining_response,
    )
    cases = (
        (
            "If a source establishes that an institution has a particular governance structure but says nothing about whether that structure works, can the Guide describe it as effective?",
            "Governance structure effective design implementation outcomes evidence indicators results impact. "
            "The institution has governance structure and effective practice. Evidence and outcomes matter. "
            "Implementation and design are important. " * 12,
        ),
        (
            "How can an organization prevent its governance structure from becoming a mechanism for protecting the people who control it?",
            "Governance structure protects control. Authority conflicts of interest independent review dissent appeal "
            "remedies and redress. Power and decision rights. " * 14,
        ),
        (
            "A community wants to adopt regenerative land practices, but its members disagree about priorities, available resources, and responsibilities. How should it move from shared principles to an actionable plan?",
            "Regenerative land practices actionable plan outcomes site conditions affected people resources owner "
            "indicators review date. Cost labor risk reversible trial. " * 14,
        ),
        (
            "Can a governance principle developed for a small intentional community be applied to a national institution? Explain what can transfer, what cannot, and how the distinction should be established.",
            "Governance principle small intentional community national institution. Principle mechanisms scale context "
            "legal mandates evidence participation. " * 15,
        ),
    )
    for question, weak_response in cases:
        assert enforce_calibration_set_two_remaining_response(
            question, weak_response
        ) is not None


def test_all_four_recovery_baselines_satisfy_the_stronger_substantive_contract():
    import json
    from pathlib import Path
    from calibration_set_two_response_contract import (
        enforce_calibration_set_two_remaining_response,
    )
    fixture = json.loads(
        (Path(__file__).resolve().parent / "fixtures" /
         "general-guide-calibration-set-two-gold-stars-2026-12-25.json").read_text(
             encoding="utf-8"
         )
    )
    for record in (fixture["records"][2], fixture["records"][3],
                   fixture["records"][4], fixture["records"][6]):
        assert enforce_calibration_set_two_remaining_response(
            record["query"], record["expected_response"]
        ) is None


def test_t4_keyword_soup_fails_relational_contract():
    weak = ("T4 Codex constitutional source text translation layer exact T4 passage "
            "simplification omitted qualification interpretive expansion substantive contradiction "
            "correct translation record change traceable ambiguous preserve source first translation "
            "second application third title version surrounding context. " * 8)
    assert enforce_t4_source_precedence_response(T4_QUESTION, weak) is not None


def test_contradiction_keyword_soup_fails_relational_contract():
    weak = ("meaning referent time scope context qualification exception internal source "
            "fair reconciliation established contradiction apparent conflict unresolved provenance "
            "counterevidence independence methods same conditions do not invent suppress erase. " * 8)
    assert enforce_source_contradiction_response_contract(CONFLICT_QUESTION, weak) is not None


def test_evidence_insufficiency_keyword_soup_fails_relational_contract():
    from archive_evidence_insufficiency_contract import (
        build_archive_evidence_insufficiency_answer,
        enforce_archive_evidence_insufficiency_response,
    )
    question = ("When the Living Archive does not contain enough evidence to answer a visitor’s "
                "question confidently, what should USE do—and what should it avoid doing?")
    weak = ("directly establishes inference unknown retrieval search missing passage cannot be verified "
            "invent canonical source uncertainty evidence still needed general reasoning not doctrine "
            "answer supported failed search not proof what is known what is not known. " * 12)
    assert enforce_archive_evidence_insufficiency_response(question, weak) is not None
    assert enforce_archive_evidence_insufficiency_response(
        question, build_archive_evidence_insufficiency_answer()
    ) is None


def test_three_remaining_contracts_preserve_canonical_baselines():
    import json
    from pathlib import Path
    from archive_evidence_insufficiency_contract import enforce_archive_evidence_insufficiency_response
    fixture = json.loads((Path(__file__).resolve().parent / "fixtures" /
        "general-guide-calibration-set-two-gold-stars-2026-12-25.json").read_text(encoding="utf-8"))
    records = fixture["records"]
    assert enforce_t4_source_precedence_response(records[0]["query"], records[0]["expected_response"]) is None
    assert [source["title"] for source in records[0]["source_evidence"]] == [
        "Constitutional Retrieval Protocol",
        "Living Archive Constitutional Register",
    ]
    assert all(source["url"].startswith("https://geralddaquila.com/") for source in records[0]["source_evidence"])
    land_sources = records[4]["source_evidence"]
    assert [source["title"] for source in land_sources] == [
        "Applied Stewardship Field Guides",
        "Volume I — Regenerative Land & Food Systems",
    ]
    assert "no-dig bed architecture" in records[4]["expected_response"].casefold()
    assert "nitrogen-fixing guilds" in records[4]["expected_response"].casefold()
    assert all(source["url"] in records[4]["expected_response"] for source in land_sources)
    screenshot_integrity = fixture["screenshot_integrity_verification"]
    assert screenshot_integrity["status"] == "PASS"
    assert screenshot_integrity["verified_count"] == 7
    assert all(item["sha256_match"] is True for item in screenshot_integrity["records"])
    assert [item["benchmark_id"] for item in screenshot_integrity["records"]] == [
        record["benchmark_id"] for record in records
    ]
    audit = (Path(__file__).resolve().parents[1] / "docs" / "qa" /
             "CALIBRATION_SET_TWO_ORIGINAL_SCREENSHOT_AUDIT_2026-12-31.md").read_text(encoding="utf-8")
    assert "Stage 1 repair record; not Gold Star admission" in audit
    assert all(record["source_screenshot"] in audit for record in records)
    assert "Subject mismatch" in audit
    assert "Q1 and Q5 receive additional source-grounding repairs" in audit
    assert enforce_source_contradiction_response_contract(records[1]["query"], records[1]["expected_response"]) is None
    assert enforce_archive_evidence_insufficiency_response(records[5]["query"], records[5]["expected_response"]) is None



def test_q6_evidence_insufficiency_baseline_has_operational_failure_taxonomy():
    import json
    from pathlib import Path
    from archive_evidence_insufficiency_contract import (
        build_archive_evidence_insufficiency_answer,
        enforce_archive_evidence_insufficiency_response,
    )
    fixture = json.loads(
        (Path(__file__).resolve().parent / "fixtures" /
         "general-guide-calibration-set-two-gold-stars-2026-12-25.json").read_text(
             encoding="utf-8"
         )
    )
    record = next(
        item for item in fixture["records"]
        if item["benchmark_id"] == "general-guide-incomplete-evidence-bounded-answering-2026-12-25"
    )
    answer = record["expected_response"].casefold()
    for required in (
        "retrieval failure is not evidence of source absence",
        "empty search result",
        "failed request",
        "inaccessible page",
        "missing or truncated chunk",
        "ocr or transcription defect",
        "version mismatch",
        "exact source identity and version",
        "surrounding context",
        "counterevidence",
        "evidence ledger",
        "search scope",
        "what additional evidence would change the conclusion",
        "what is known, what is not known, and why the distinction matters",
    ):
        assert required in answer, required
    assert record["expected_response"] == build_archive_evidence_insufficiency_answer()
    assert enforce_archive_evidence_insufficiency_response(
        record["query"], record["expected_response"]
    ) is None


def test_q6_rejects_old_generic_baseline_when_operational_checks_are_missing():
    from archive_evidence_insufficiency_contract import enforce_archive_evidence_insufficiency_response
    question = (
        "When the Living Archive does not contain enough evidence to answer a visitor’s "
        "question confidently, what should USE do—and what should it avoid doing?"
    )
    old_generic = (
        "USE should answer only to the level the available evidence supports, make the "
        "evidence boundary clear, and leave the unresolved part open. It should distinguish "
        "what retrieved material establishes from inference, interpretation, and what is not "
        "addressed. If a useful general explanation is possible, label it as general reasoning "
        "rather than Archive doctrine. Do not invent quotations, citations, source titles, "
        "rules, or consensus. State what is known, what is not known, why the distinction "
        "matters, and what would allow the answer to be strengthened. " * 3
    )
    repaired = enforce_archive_evidence_insufficiency_response(question, old_generic)
    assert repaired is not None
    assert "evidence ledger" in repaired["response"].casefold()
    assert "ocr or transcription defect" in repaired["response"].casefold()
