from calibration_set_two_land_practice_evidence_contract import (
    build_regenerative_land_practice_answer_basis,
    build_regenerative_land_practice_retrieval_query,
    is_regenerative_land_practice_question,
    select_regenerative_land_practice_evidence,
)


QUESTION = (
    "A community wants to adopt regenerative land practices, but its members disagree "
    "about priorities, available resources, and responsibilities. How should it move "
    "from shared principles to an actionable plan?"
)


def _guides():
    return {
        "title": "Applied Stewardship Field Guides",
        "url": "https://geralddaquila.com/applied-stewardship/applied-stewardship2/",
        "content": (
            "Research-informed guidance that communities can thoughtfully adapt to "
            "their own landscapes, climates, cultures, and circumstances."
        ),
    }


def _volume_i():
    return {
        "title": "Volume I — Regenerative Land & Food Systems",
        "url": "https://geralddaquila.com/applied-stewardship/volume-i-regenerative-land-food-systems/",
        "content": (
            "Soil regeneration and compost system design; no-dig bed architecture; "
            "companion planting and biodiversity integration; ecological nutrient "
            "cycling; nitrogen-fixing guild systems; seasonal rotation planning."
        ),
    }


def test_land_practice_question_expands_retrieval_to_the_applied_field_guides():
    assert is_regenerative_land_practice_question(QUESTION)
    query = build_regenerative_land_practice_retrieval_query(QUESTION)
    assert "Applied Stewardship Field Guides" in query
    assert "Volume I Regenerative Land" in query


def test_archive_attribution_requires_both_exact_canonical_land_sources():
    assert select_regenerative_land_practice_evidence([_guides()]) == []
    assert build_regenerative_land_practice_answer_basis([_guides()])["kind"] == "general_knowledge"


def test_archive_attribution_passes_only_with_field_guides_and_volume_i():
    selected = select_regenerative_land_practice_evidence([_guides(), _volume_i()])
    assert [item["title"] for item in selected] == [
        "Applied Stewardship Field Guides",
        "Volume I — Regenerative Land & Food Systems",
    ]
    assert build_regenerative_land_practice_answer_basis(selected)["kind"] == "archive_supported"


def test_related_or_wrong_url_documents_cannot_establish_land_source_provenance():
    wrong = dict(_volume_i(), url="https://geralddaquila.com/another-volume/")
    assert select_regenerative_land_practice_evidence([_guides(), wrong]) == []
    assert build_regenerative_land_practice_answer_basis([_guides(), wrong])["kind"] == "general_knowledge"


def test_bounded_wordpress_recovery_fetches_only_verified_field_guide_pages(monkeypatch):
    import json
    import urllib.request
    from calibration_set_two_land_practice_evidence_contract import fetch_regenerative_land_practice_evidence

    pages = {
        34192: {
            "status": "publish",
            "link": "https://geralddaquila.com/applied-stewardship/applied-stewardship2/",
            "title": {"rendered": "Applied Stewardship Field Guides"},
            "content": {"rendered": "<p>Research-informed guidance that communities can adapt to their own landscapes, climates, cultures, and circumstances.</p>"},
        },
        34195: {
            "status": "publish",
            "link": "https://geralddaquila.com/applied-stewardship/volume-i-regenerative-land-food-systems/",
            "title": {"rendered": "Volume I — Regenerative Land &amp; Food Systems"},
            "content": {"rendered": "<p>Soil regeneration, no-dig bed architecture, companion planting, biodiversity, ecological nutrient cycling, nitrogen-fixing guild systems, seasonal rotation planning.</p>"},
        },
    }

    class Response:
        status = 200
        def __init__(self, payload):
            self.payload = payload
        def read(self):
            return json.dumps(self.payload).encode("utf-8")
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    def fake_urlopen(request, timeout):
        page_id = int(request.full_url.rsplit("/", 1)[1])
        return Response(pages[page_id])

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    selected = fetch_regenerative_land_practice_evidence(timeout=3.0)
    assert len(selected) == 2
    assert selected[0]["url"].endswith("/applied-stewardship2/")
    assert selected[1]["url"].endswith("/volume-i-regenerative-land-food-systems/")
