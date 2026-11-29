"""Provider-neutral General Guide composition seam.

This module owns the all-purpose visitor-answer contract for The Guide.
It does not select a provider itself. All generative work crosses the
Provider Bank so no individual LLM is an architectural dependency.

Embodied-resonance answers preserve the distinctions between bodily sensation,
subjective interpretation, and observable relational attunement.
"""

import hashlib
import json
import re
import threading
from contextvars import ContextVar
import logging
import time
from functools import wraps
from collections import OrderedDict
from typing import Any, Dict, List, Optional

from gold_star_question_contract import build_question_contract, validate_question_contract
from gold_star_transfer_evidence_contract import (
    is_gold_star_transfer_evidence_question,
    build_gold_star_transfer_evidence_instruction,
    evaluate_gold_star_transfer_evidence_response,
    build_gold_star_transfer_evidence_recovery,
    apply_gold_star_transfer_evidence_doorway_omission,
)
from contemplative_relational_accountability_contract import (
    is_contemplative_relational_accountability_question,
    evaluate_contemplative_relational_accountability_response,
    contemplative_relational_accountability_recovery,
)
from embodied_resonance_contract import (
    is_embodied_resonance_question,
    has_embodied_resonance_explanation,
    embodied_resonance_recovery,
)

from social_mechanism_grounding_contract import (
    requires_grounded_mechanism_example as _shared_requires_grounded_mechanism_example,
    has_grounded_mechanism_example as _shared_has_grounded_mechanism_example,
)
from inquiry_family_transfer_contract import classify_inquiry_family
from community_rule_decision_contract import (
    build_community_rule_decision_instruction,
    evaluate_community_rule_response,
    is_community_rule_decision_question,
)
from guide_request_budget import composition_provider_deadline
from guide_incomplete_knowledge import build_incomplete_knowledge_plan
from archive_asset_selection_contract import (
    build_archive_asset_selection_instruction,
    build_archive_asset_selection_recovery,
    evaluate_archive_asset_selection_response,
    is_archive_asset_selection_question,
)
from guide_answerability import (
    ARCHITECTURAL_CONTRACT as _LAYERED_ANSWERABILITY_ARCHITECTURAL_CONTRACT,
    build_answerability_plan as _build_layered_answerability_plan,
    is_unjustified_conceptual_abstention as _is_unjustified_conceptual_abstention,
)
from gold_star_adjudication_trace import (
    build_adjudication_trace as _build_gold_star_adjudication_trace,
    mark_composition_result as _mark_gold_star_composition_result,
    mark_guidance_exposure as _mark_gold_star_guidance_exposure,
    validate_trace as _validate_gold_star_adjudication_trace,
    mark_provider_adjudication as _mark_gold_star_provider_adjudication,
    mark_cache_reuse as _mark_gold_star_cache_reuse,
    current_provider_route_context as _current_gold_star_provider_route_context,
    current_request_context as _current_gold_star_request_context,
    current_attempt_trace as _current_gold_star_attempt_trace,
)
from gold_star_provider_adjudication import (
    MAX_CANDIDATES as _GOLD_STAR_MAX_CANDIDATES,
    REASON_CODES as _GOLD_STAR_ADJUDICATION_REASON_CODES,
    build_adjudication_output_contract as _build_gold_star_adjudication_output_contract,
    normalize_provider_adjudication as _normalize_gold_star_provider_adjudication,
)

from humility_spiritual_maturity_contract import evaluate_humility_spiritual_maturity_response
from guide_source_provenance_contract import (
    is_source_provenance_question,
    build_source_provenance_instruction,
    evaluate_source_provenance_response,
)
from free_will_predestination_contract import (
    is_free_will_predestination_question,
    has_free_will_predestination_explanation,
    free_will_predestination_recovery,
)
from nonprofit_mission_care_contract import build_nonprofit_mission_care_instruction
from one_sided_team_conflict_contract import (
    build_one_sided_team_conflict_instruction,
    evaluate_one_sided_team_conflict_response,
    is_one_sided_team_conflict_question,
    recover_one_sided_team_conflict_response,
)
from nonprofit_mission_care_response_contract import (
    evaluate_nonprofit_mission_care_response,
    recover_nonprofit_mission_care_response,
)