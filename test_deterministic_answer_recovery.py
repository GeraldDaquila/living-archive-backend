import unittest

from deterministic_answer_recovery import compose_recovery, contract_snapshot


class DeterministicAnswerRecoveryTests(unittest.TestCase):
    def test_purpose_misalignment_signs_question_gets_substantive_recovery(self):
        for question in (
            "What are common signs of a system organized around the wrong purpose?",
            "What are indicators of an institution with a purpose mismatch?",
        ):
            with self.subTest(question=question):
                answer = compose_recovery(question)
                paragraphs = [p.strip() for p in answer.split("\n\n") if p.strip()]
                self.assertEqual(len(paragraphs), 3)
                self.assertIn("incentives", answer.casefold())
                self.assertIn("feedback", answer.casefold())
                self.assertIn("not proof", answer.casefold())
                self.assertNotIn("diagnose", answer.casefold())
                self.assertNotIn("clarify", answer.casefold())

    def test_purpose_misalignment_recovery_does_not_match_unrelated_system_signs(self):
        self.assertFalse(
            __import__("deterministic_answer_recovery")._is_purpose_misalignment_signs_question(
                "What are common signs of system software instability?"
            )
        )



    def test_each_question_shape_returns_substantive_text(self):
        cases = {
            "Why do public institutions lose trust?": "evidence",
            "How can a community allocate a limited budget?": "outcome",
            "What is institutional responsibility?": "obligation to answer",
            "Compare personal agency and responsibility.": "comparison",
            "Should we change the policy now?": "decision",
            "Help me understand a difficult situation.": "known",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                answer = compose_recovery(question)
                self.assertGreater(len(answer), 120)
                self.assertIn(expected, answer.casefold())


    def test_competing_stakeholder_obligations_gets_substantive_gold_standard_recovery(self):
        question = "How can leaders hold competing stakeholder obligations?"
        answer = compose_recovery(question)
        paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
        self.assertEqual(len(paragraphs), 3)
        self.assertIn("competing stakeholder obligations", paragraphs[0].casefold())
        self.assertIn("who carries the cost", paragraphs[1].casefold())
        self.assertIn("less power", paragraphs[2].casefold())
        self.assertNotIn("choose one step small enough to test", answer)
        self.assertNotIn("I couldn’t produce a reliable answer", answer)

    def test_substantive_recovery_defaults_to_three_paragraphs_across_question_shapes(self):
        questions = (
            "Why do public institutions lose trust?",
            "How can a community allocate a limited budget?",
            "What is institutional responsibility?",
            "Should we change the policy now?",
            "Help me understand a difficult situation.",
        )
        for question in questions:
            with self.subTest(question=question):
                answer = compose_recovery(question)
                self.assertEqual(len([p for p in answer.split("\n\n") if p.strip()]), 3)

    def test_consequential_action_under_uncertainty_has_a_nonrepetitive_third_paragraph(self):
        question = "How should people act when the future is uncertain but consequential?"
        answer = compose_recovery(question)
        paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
        self.assertEqual(len(paragraphs), 3)
        self.assertIn("serious consequences and the future is uncertain", paragraphs[0])
        self.assertIn("Compare realistic options", paragraphs[1])
        self.assertIn("preserves room to learn and correct", paragraphs[2])
        self.assertIn("signals for review", paragraphs[2])
        self.assertIn("accountable", paragraphs[2])
        self.assertNotIn("Distinguish strain and transition", answer)
        self.assertNotIn("A useful way to examine this is:", answer)
        self.assertNotIn("The limit to keep in view is:", answer)
        self.assertNotIn("AI", answer)
        self.assertNotIn("artificial intelligence", answer.casefold())
        self.assertNotIn("civilizational", answer.casefold())

    def test_hindsight_accountability_precedes_generic_decision_recovery(self):
        question = (
            "If the group made the best decision it could with the information available at the time, "
            "how should it distinguish genuine accountability from unfairly blaming people in hindsight?"
        )
        answer = compose_recovery(question)
        self.assertIn("information, constraints, and alternatives available at the time", answer)
        self.assertIn("Hindsight blame assumes", answer)
        self.assertIn("warnings or dissent", answer)
        self.assertIn("A harmful result, by itself, does not prove", answer)
        self.assertIn("improving the decision process", answer)
        self.assertNotIn("choose one step small enough to test", answer)
        self.assertNotIn("What detail or context", answer)

    def test_hindsight_accountability_classifier_does_not_capture_ordinary_decisions(self):
        answer = compose_recovery("Should we change the policy now?")
        self.assertIn("The decision about", answer)
        self.assertIn("limited trial", answer)
        self.assertNotIn("Hindsight blame assumes", answer)

    def test_shared_obligations_liberty_limits_question_gets_specific_community_rule_recovery(self):
        question = (
            "How should a community decide whether limits on personal liberty are justified "
            "by shared obligations and risks?"
        )
        answer = compose_recovery(question)
        self.assertIn("legitimate shared purpose", answer)
        self.assertIn("demonstrable shared need", answer)
        self.assertIn("meaningful opportunity to shape", answer)
        self.assertIn("reasonable accommodation", answer)
        self.assertIn("least restrictive workable means", answer)
        self.assertIn("question or appeal", answer)
        self.assertNotIn("Competing stakeholder obligations should be assessed", answer)

    def test_individual_freedom_and_shared_responsibility_get_direct_recovery(self):
        question = (
            "When a community faces a difficult trade-off between individual freedom and shared "
            "responsibility, how should it make a decision that is both fair and workable?"
        )
        answer = compose_recovery(question)
        paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
        self.assertEqual(len(paragraphs), 3)
        self.assertIn("individual freedom and shared responsibility", paragraphs[0])
        self.assertIn("less restrictive alternatives", paragraphs[1])
        self.assertIn("proportionate", paragraphs[1])
        self.assertIn("question or appeal", paragraphs[2])
        self.assertIn("meaningful agency", paragraphs[2])
        self.assertNotIn("I couldn’t produce a reliable answer", answer)
        self.assertNotIn("Leadership Foundations", answer)

    def test_ethical_tradeoff_precedes_generic_how_to_recovery(self):
        question = (
            "What if each person sincerely believes they are protecting something important, "
            "but protecting one person's priorities means another person will lose something "
            "they deeply value? How should we decide what to protect?"
        )
        answer = compose_recovery(question)
        self.assertIn("who has the power to decide", answer)
        self.assertIn("can be repaired from those that cannot", answer)
        self.assertIn("least power", answer)
        self.assertIn("justify that choice", answer)
        self.assertNotIn("choose one step small enough to test", answer)
        self.assertNotIn("What detail or context", answer)

    def test_gold_standard_stewardship_question_keeps_its_own_response_shape(self):
        question = "What does stewardship look like when people disagree about what is worth protecting?"
        answer = compose_recovery(question)
        self.assertIn("different values, responsibilities, or fears", answer)
        self.assertIn("who would bear the costs", answer)
        self.assertIn("disagreement responsibly, not to erase it", answer)
        self.assertNotIn("What detail or context", answer)

    def test_ethical_tradeoff_does_not_trigger_for_ordinary_practical_question(self):
        answer = compose_recovery("How can a team coordinate a project rollout?")
        self.assertTrue(answer.startswith("Start by defining the outcome the change must achieve"))
        self.assertNotIn("A practical way to approach", answer)
        self.assertIn("people who will live with its consequences", answer)
        self.assertEqual(len([p for p in answer.split("\n\n") if p.strip()]), 3)
        self.assertNotIn("least power", answer)

    def test_answerable_definition_is_direct_and_not_a_meta_template(self):
        answer = compose_recovery("What is institutional responsibility?")
        self.assertIn("obligation to answer", answer)
        self.assertIn("For example", answer)
        self.assertNotIn("is best understood by what it means", answer)
        self.assertNotIn("Your question asks for a clear account", answer)
        self.assertNotIn("A useful explanation should establish", answer)
        self.assertNotIn("What detail or context would make this question", answer)
    def test_registered_recovery_predicate_is_narrow(self):
        from deterministic_answer_recovery import has_registered_recovery
        self.assertTrue(has_registered_recovery(
            "A government proposes a predictive system for public services. What constitutional questions must precede adoption?"
        ))
        self.assertFalse(has_registered_recovery("How can a city manage a transition between software systems?"))
    def test_public_predictive_system_has_evidence_backed_doorway(self):
        from deterministic_answer_recovery import registered_recovery_recommendation
        doorway = registered_recovery_recommendation(
            "A government proposes a highly efficient predictive system for public services. What constitutional and human questions must precede adoption?"
        )
        self.assertEqual(
            doorway["title"],
            "AI vs. Human Stewardship: Why Conscious Guidance Matters More Than Ever",
        )
        self.assertEqual(
            doorway["url"],
            "https://geralddaquila.com/2026/06/16/ai-vs-human-stewardship-why-conscious-guidance-matters-more-than-ever/",
        )

    def test_public_predictive_system_gets_constitutional_and_human_recovery(self):
        question = (
            "A government proposes a highly efficient predictive system for public services. "
            "What constitutional and human questions must precede adoption?"
        )
        answer = compose_recovery(question)
        paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
        self.assertEqual(len(paragraphs), 3)
        self.assertIn("what kind of public power", answer)
        self.assertIn("what rights place limits on the system", answer)
        self.assertIn("what the system carries forward", answer)
        self.assertIn("challenge it, correct an error", answer)
        self.assertIn("constitutional responsibility or human judgment", answer)
        self.assertNotIn("I couldn't verify a reliable answer", answer)
        self.assertNotIn("What detail or context", answer)

    def test_archive_purpose_question_gets_structural_orientation_recovery(self):
        from deterministic_answer_recovery import registered_recovery_recommendation
        question = "What problem does the Archive exist to address?"
        answer = compose_recovery(question)
        self.assertEqual(len([p for p in answer.split("\n\n") if p.strip()]), 3)
        self.assertIn("problem of fragmentation", answer)
        self.assertIn("finding orientation within an abundance", answer)
        self.assertIn("not to supply one final explanation", answer)
        self.assertIn("conscious judgment and stewardship", answer)
        self.assertNotIn("I couldn't verify a reliable answer", answer)
        doorway = registered_recovery_recommendation(question)
        self.assertEqual(doorway["title"], "When Knowledge Is Everywhere")
        self.assertEqual(
            doorway["url"],
            "https://geralddaquila.com/when-knowledge-is-everywhere/",
        )
        self.assertEqual(doorway["url"], "https://geralddaquila.com/when-knowledge-is-everywhere/")

    def test_archive_purpose_recovery_is_narrow(self):
        answer = compose_recovery("What does the Archive mean by civilizational transition?")
        self.assertNotIn("The Living Archive exists in response to a problem of fragmentation", answer)

    def test_archive_civilizational_transition_meaning_is_answered_during_retrieval_outage(self):
        question = "What does the Archive mean by civilizational transition?"
        answer = compose_recovery(question)
        paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
        self.assertEqual(len(paragraphs), 3)
        self.assertIn("systems that organize collective life are changing together", answer)
        self.assertIn("neither as a guaranteed collapse nor as an inevitable leap", answer)
        self.assertIn("accountable and adaptive governance", answer)
        self.assertIn("not as a perfect model", answer)
        self.assertNotIn("I couldn't verify a reliable answer", answer)
        self.assertNotIn("the Archive officially defines", answer.casefold())

    def test_archive_civilizational_transition_recovery_does_not_capture_unrelated_questions(self):
        answer = compose_recovery("How can a city manage a transition between software systems?")
        self.assertNotIn("In the Living Archive, civilizational transition", answer)
        self.assertTrue(answer.startswith("A city can manage a transition between software systems by protecting service continuity"))

    def test_generic_inquiry_opening_handles_full_question_subject_without_meta_awkwardness(self):
        question = "How can an institution recognize when its formal structure and actual power structure differ?"
        answer = compose_recovery(question)
        self.assertTrue(answer.startswith("An institution can recognize the gap between its formal structure and its actual power structure"))
        self.assertNotIn("For a question like", answer)
        self.assertIn("who sets the available options", answer)
        self.assertEqual(len([p for p in answer.split("\n\n") if p.strip()]), 3)

    def test_complex_institutional_approach_uses_integrated_prose_not_generic_action_template(self):
        question = (
            "A company wants to use AI to reduce staffing costs. How should The Guide analyze this through "
            "operations, governance, human development, ethics, and stewardship?"
        )
        answer = compose_recovery(question)
        paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
        self.assertEqual(len(paragraphs), 3)
        self.assertIn("operations, governance, human development, ethics, and stewardship", answer)
        self.assertIn("compare the real options", answer)
        self.assertIn("AI may inform that work", answer)
        self.assertNotIn("jumping immediately to a generic action plan", answer)
        self.assertNotIn("A practical way to approach", answer)

    def test_institutional_orientation_answers_what_it_is_and_is_not(self):
        answer = compose_recovery("What is the Living Archive, and what is it not?")
        paragraphs = [part for part in answer.split("\n\n") if part.strip()]
        self.assertEqual(len(paragraphs), 3)
        self.assertIn("public knowledge commons", answer)
        self.assertIn("orientation ecosystem", answer)
        self.assertIn("human flourishing", answer)
        self.assertIn("constitutional sensemaking", answer)
        self.assertIn("claims should be distinguishable from interpretation and inference", answer)
        self.assertIn("uncertainty should be acknowledged", answer)
        self.assertIn("human judgment", answer)
        self.assertIn("not a chatbot", answer)
        self.assertIn("not to decide for the visitor", answer)
        self.assertNotIn("A useful response should", answer)
        self.assertNotIn("general institutional orientation", answer)
        self.assertNotIn("material retrieved for any one question", answer)
        self.assertNotIn("Your question asks for a clear account", answer)
        self.assertNotIn("A useful explanation should establish", answer)
        self.assertNotIn("What detail or context would make this question", answer)

    def test_genuinely_missing_subject_is_handled_by_request_boundary_not_generic_recovery(self):
        answer = compose_recovery("What is this problem?")
        self.assertNotIn("What detail or context would make this question", answer)
        self.assertGreater(len(answer), 80)

    def test_never_claims_archive_source_or_provider_success(self):
        answer = compose_recovery("What is institutional responsibility?")
        self.assertNotIn("the Archive says", answer.casefold())
        self.assertNotIn("I found a source", answer.casefold())
        self.assertNotIn("provider bank", answer.casefold())

    def test_empty_question_is_humane_and_bounded(self):
        self.assertEqual(compose_recovery(""), "What would you like to understand or work through?")

    def test_contract_snapshot_is_provider_independent(self):
        snapshot = contract_snapshot()
        self.assertTrue(snapshot["provider_independent"])
        self.assertTrue(snapshot["does_not_invent_archive_evidence"])
        self.assertIn("hindsight_accountability", snapshot["question_shapes"])
        self.assertIn("ethical_tradeoff", snapshot["question_shapes"])
        self.assertIn("general", snapshot["question_shapes"])


if __name__ == "__main__":
    unittest.main()


def test_modes_of_knowing_dialogue_recovery_preserves_distinctions():
    from deterministic_answer_recovery import compose_recovery, has_registered_recovery, registered_recovery_recommendation
    q = "How should these modes of knowing be placed in dialogue without being confused with one another?"
    answer = compose_recovery(q)
    assert has_registered_recovery(q)
    assert "do not need to be made identical" in answer
    assert "what each mode can illuminate" in answer
    assert answer.index("Different modes of knowing") < answer.index("Only then should the conversation move toward a decision")
    doorway = registered_recovery_recommendation(q)
    assert doorway["title"] == "Being in the Driver's Seat (Without Pretending You Control the Road)"


def test_provider_exhaustion_recovery_does_not_append_gold_star_guidance(monkeypatch):
    import gold_star_lessons
    guidance = {
        "benchmark_id": "test-approved-guidance",
        "score": 1.0,
        "reasoning_family": "test_family",
        "discipline": "Keep the distinction between evidence and interpretation visible.",
        "abstention_boundary": "Do not present interpretation as established fact.",
        "authority_mode": "deterministic_structural_guidance_only",
    }
    monkeypatch.setattr(
        gold_star_lessons,
        "deterministic_fallback_contribution",
        lambda query: guidance,
    )
    answer = compose_recovery("What is a useful way to understand a difficult situation?")
    assert guidance["discipline"] not in answer
    assert guidance["abstention_boundary"] not in answer
    assert len([p for p in answer.split("\n\n") if p.strip()]) == 3



def test_consequential_action_under_uncertainty_has_grounded_doorway_and_rationale():
    import main
    query = "How should people act when the future is uncertain but consequential?"
    assert main._select_verified_doorway_conceptual_family(query) == "consequential_action_under_uncertainty"
    payload = {
        "response": "A proportionate, correctable decision is better than pretending to know the future.",
        "recommendation": {
            "title": "An unrelated upstream candidate",
            "url": "https://geralddaquila.com/unrelated-resource/",
        },
    }
    result = main._guide_restore_verified_doorway(payload, query)
    doorway = result["recommendation"]
    assert doorway is not None
    assert doorway["title"] == "The Sovereign Sensemaking Compass"
    assert doorway["url"] == "https://geralddaquila.com/the-sovereign-sensemaking-compass/"
    assert "uncertainty" in doorway["rationale"].lower()
    assert "clarity" in doorway["rationale"].lower()
    assert result["canonical_doorway"] == doorway
    assert result["doorway_rationale"] == doorway["rationale"]


def test_uncertainty_without_consequential_action_does_not_claim_compass_family():
    import main
    query = "How should people respond when the future is uncertain?"
    assert main._select_verified_doorway_conceptual_family(query) != "consequential_action_under_uncertainty"


def test_authoritative_recommendation_preserves_bounded_rationale():
    import main
    candidate = {
        "title": "Sovereign Sensemaking Compass",
        "url": "https://geralddaquila.com/the-sovereign-sensemaking-compass/",
        "rationale": "A grounded map for navigating uncertainty while preserving clarity and agency.",
    }
    assert main._normalize_authoritative_recommendation(candidate) == candidate


def test_authoritative_recommendation_rejects_markup_in_rationale():
    import main
    candidate = {
        "title": "Sovereign Sensemaking Compass",
        "url": "https://geralddaquila.com/the-sovereign-sensemaking-compass/",
        "rationale": "<script>alert(1)</script>",
    }
    assert main._normalize_authoritative_recommendation(candidate) is None


def test_weekly_stewardship_action_question_gets_bounded_concrete_practice():
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        is_weekly_stewardship_action_question,
        registered_recovery_recommendation,
    )
    question = "What is one concrete act of stewardship I can complete this week that makes an inner insight real?"
    assert is_weekly_stewardship_action_question(question)
    assert has_registered_recovery(question)
    answer = compose_recovery(question)
    assert "choose one responsibility already entrusted to you" in answer
    assert "20 minutes" in answer
    assert "ask for consent" in answer
    assert "rest, withdraw, or relinquish" in answer
    assert "not a prescribed Archive rule" in answer
    doorway = registered_recovery_recommendation(question)
    assert doorway["title"] == "Stewardship"
    assert doorway["url"] == "https://geralddaquila.com/stewardship/"


def test_weekly_stewardship_action_matcher_does_not_capture_generic_stewardship_questions():
    from deterministic_answer_recovery import is_weekly_stewardship_action_question
    assert not is_weekly_stewardship_action_question("What is stewardship?")
    assert not is_weekly_stewardship_action_question("What is one act of kindness I can do today?")
    assert not is_weekly_stewardship_action_question("What is one concrete act of stewardship I can complete this month?")


def test_weekly_stewardship_action_uses_api_deterministic_boundary():
    import main
    query = "What is one concrete act of stewardship I can complete this week that makes an inner insight real?"
    result = main._basic_inquiry_round1_deterministic_response(
        query, {}, {"context_blocks": ""}, recommendation_available=False
    )
    assert result["provider"] == "bounded_weekly_stewardship_action_recovery"
    assert "One concrete act you can complete this week" in result["response"]
    assert result["recommendation"]["title"] == "Stewardship"
    assert result["recommendation"]["url"] == "https://geralddaquila.com/stewardship/"


def test_weekly_stewardship_action_final_boundary_restores_answer_and_doorway():
    import main
    query = "What is one concrete act of stewardship I can complete this week that makes an inner insight real?"
    result = main._weekly_stewardship_action_final_boundary(query)
    assert result is not None
    assert result["provider"] == "bounded_weekly_stewardship_action_recovery"
    assert "One concrete act you can complete this week" in result["response"]
    assert result["answer_basis"]["kind"] == "practical_application"
    assert result["recommendation"]["title"] == "Stewardship"
    assert result["recommendation"]["url"] == "https://geralddaquila.com/stewardship/"


def test_human_development_four_concept_comparison_has_a_source_grounded_recovery_contract():
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        human_development_comparison_final_contract,
        is_human_development_comparison_question,
        registered_recovery_recommendation,
    )

    query = "What is the difference between growth, adaptation, maturity, and integration?"
    assert is_human_development_comparison_question(query)
    assert has_registered_recovery(query)

    answer = compose_recovery(query)
    for concept in ("growth", "adaptation", "maturity", "integration"):
        assert concept in answer.casefold()
    assert "whereas" in answer.casefold()
    assert "by contrast" in answer.casefold()
    assert "not as a fixed four-step ladder" in answer.casefold()
    assert "challenge, feedback" in answer.casefold()
    assert "coherent whole" in answer.casefold()

    contract = human_development_comparison_final_contract(query)
    assert contract["answer_basis"]["kind"] == "archive_supported"
    assert contract["evidence_document"]["title"] == "Becoming Fully Human"
    assert contract["evidence_document"]["url"] == "https://geralddaquila.com/2026/10/05/the-architecture-of-human-development/"
    assert contract["evidence_document"]["text"]
    assert registered_recovery_recommendation(query)["url"] == contract["evidence_document"]["url"]


def test_human_development_comparison_is_not_an_exact_wording_only_match():
    from deterministic_answer_recovery import (
        compose_recovery,
        is_human_development_comparison_question,
    )

    query = (
        "Can you compare integration with growth, and explain how maturity and adaptation "
        "fit into the relationship?"
    )
    assert is_human_development_comparison_question(query)
    answer = compose_recovery(query)
    assert "Growth, adaptation, maturity, and integration" in answer


def test_decline_without_romanticizing_recovery_handles_natural_wording_variants():
    from deterministic_answer_recovery import compose_recovery

    variants = [
        "How should the Guide discuss decline without romanticizing it?",
        "How can we discuss social decline without romanticising the past?",
        "How do we understand decline without becoming nostalgic?",
        "How should we frame declining communities without romanticising their past?",
        "How can the Guide describe decline without turning memory into nostalgia?",
    ]
    for question in variants:
        answer = compose_recovery(question)
        lowered = answer.casefold()
        assert "lost golden age" in lowered
        assert "nostalgia" in lowered
        assert "what changed" in lowered
        assert "what changed that" in lowered
        assert not answer.startswith("For a question like")


def test_generic_decline_question_does_not_trigger_reflective_recovery():
    from deterministic_answer_recovery import compose_recovery

    answer = compose_recovery("What causes economic decline in a company?")
    assert "lost golden age" not in answer.casefold()
