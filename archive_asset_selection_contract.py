"""Shared composition contract for selecting primary and secondary Living Archive assets."""
import re


def is_archive_asset_selection_question(question: str) -> bool:
    text = " ".join(str(question or "").casefold().split())
    asks_method = bool(re.search(r"\b(?:how should|how does|what criteria|what method|how can)\b", text))
    names_guide = bool(re.search(r"\b(?:use|the guide|guide)\b", text))
    names_assets = bool(re.search(r"\b(?:archive assets?|starting asset|primary asset|secondary references?|starting point|source selection|resource selection)\b", text))
    selection_task = bool(re.search(r"\b(?:identify|select|choose|rank|distinguish|prioriti[sz]e|recommend)\b", text))
    return asks_method and names_guide and names_assets and selection_task


def build_archive_asset_selection_instruction(question: str) -> str:
    if not is_archive_asset_selection_question(question):
        return ""
    return """ARCHIVE ASSET SELECTION — PRIMARY STARTING ASSET AND SECONDARY REFERENCES:
Answer the selection-method question directly and operationally. First identify the visitor's actual task, core question, scope, context, and intended next action. Retrieve a bounded set of candidate canonical Archive assets. Do not treat retrieval rank, shared keywords, popularity, or topical adjacency as sufficient evidence. Assess each candidate for direct answerability of the core question, canonical authority, specificity, source fit, and the substance of its supporting material. Select one primary starting asset only when it most directly and authoritatively addresses the visitor's central question; explain why it outranks alternatives. Distinguish secondary references by their distinct supporting role—context, contrast, method, implication, or limitation—and include only those that add material value not already supplied by the primary. Keep direct claims attributable to their actual source; label cross-source synthesis as synthesis; keep orientation separate from both. If evidence does not establish a defensible primary, state the limit and ask one focused clarification where needed rather than inventing a hierarchy. For a Guide/USE design-method question, explain the method but do not attach a self-referential or hypothetical resource doorway. For an actual subject-specific visitor question, evaluate the canonical doorway independently and preserve the explicit selected / no-relevant-destination / retrieval-or-verification-failure distinction."""


def evaluate_archive_asset_selection_response(question: str, response: str) -> dict:
    applies = is_archive_asset_selection_question(question)
    if not applies:
        return {"applies": False, "passed": True, "missing": []}
    text = " ".join(str(response or "").casefold().split())
    checks = {
        "visitor_task_and_scope": bool(re.search(r"\b(?:actual task|core question|scope|context|intended next action)\b", text)),
        "evidence_based_candidate_assessment": bool(re.search(r"\b(?:retrieve|candidate|candidates)\b", text) and re.search(r"\b(?:direct|specificity|authority|authoritative|evidence|source fit)\b", text) and re.search(r"\b(?:keyword|retrieval rank|ranking|score)\b", text)),
        "primary_asset_justification": bool(re.search(r"\bprimary\b", text) and re.search(r"\b(?:most directly|directly addresses|central question|starting asset)\b", text) and re.search(r"\b(?:why|because|rationale|justify|justification)\b", text)),
        "secondary_reference_roles": bool(re.search(r"\bsecondary\b", text) and re.search(r"\b(?:context|contrast|method|implication|limitation)\b", text) and re.search(r"\b(?:add|incremental|distinct|support)\b", text)),
        "epistemic_layer_separation": bool(re.search(r"\bdirect (?:archive )?claims?\b", text) and re.search(r"\bsynthesis\b", text) and re.search(r"\borientation\b", text)),
        "abstention_or_clarification": bool(re.search(r"\b(?:insufficient|not enough|cannot establish|does not establish|uncertain)\b", text) and re.search(r"\b(?:clarif|ask|rather than|do not force|never invent)\w*\b", text)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"applies": True, "passed": not missing, "missing": missing, "checks": checks}
