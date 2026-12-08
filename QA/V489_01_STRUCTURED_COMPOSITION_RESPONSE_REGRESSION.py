"""Regression check for structured provider payloads at the visitor composition boundary."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import general_guide_composition as composition


def main():
    for field in ("response", "answer"):
        envelope = (
            '{"' + field + '":{"completion_criteria":'
            '["answer_the_actual_request","respect_explicit_constraints",'
            '"state_material_limits"],"shape":"task_adaptive"}}'
        )
        try:
            composition._parse_factory(
                [],
                "What safeguards help local decision-making remain accountable?",
            )(envelope)
        except ValueError as exc:
            assert "must be visitor-facing text" in str(exc), (
                f"structured {field} payload rejected for unexpected reason: {exc}"
            )
        else:
            raise AssertionError(
                f"structured {field} payload was rendered as visitor prose"
            )

    valid = composition._parse_factory(
        [],
        "What is the relationship between local authority and accountability?",
    )(
        '{"response":"Local authority places decisions close to affected people, '
        'while accountability keeps those decisions answerable to them. '
        'Clear reasons and independent review help preserve that relationship.",'
        '"response_shape":"explanatory"}'
    )
    assert isinstance(valid.get("response"), str)
    assert len(valid["response"]) >= 40
    print("Structured composition response regression PASS")


if __name__ == "__main__":
    main()
