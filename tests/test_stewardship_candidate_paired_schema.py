import hashlib
import json

from scripts.stewardship_candidate_paired_schema import apply_common_pair_schema


def test_control_and_treatment_use_same_provider_output_schema():
    control, control_requested = apply_common_pair_schema({"messages": [], "schema": None})
    treatment_schema = {
        "mode": "json_schema",
        "schema": {"type": "object", "properties": {"response": {"type": "string"}}},
    }
    treatment, treatment_requested = apply_common_pair_schema(
        {"messages": [], "schema": treatment_schema}
    )

    assert control["schema"] is None
    assert treatment["schema"] is None
    assert control["messages"] == treatment["messages"]
    assert control_requested is None
    assert treatment_requested == hashlib.sha256(
        json.dumps(treatment_schema, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def test_common_schema_policy_does_not_mutate_original_kwargs():
    original = {"schema": {"mode": "json_schema"}, "operation": "general_guide_composition"}
    adjusted, requested = apply_common_pair_schema(original)

    assert original["schema"] == {"mode": "json_schema"}
    assert adjusted is not original
    assert adjusted["schema"] is None
    assert requested
