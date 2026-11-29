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


def build_archive_asset_selection_recovery(question: str) -> str:
    """Return a bounded method answer when the final visitor response misses the contract.

    This answers the Guide-design question only. It does not fabricate a specific
    Archive destination or claim that an asset has been retrieved or verified.
    """
    if not is_archive_asset_selection_question(question):
        return ""
    return (
        "Begin with the visitor's actual task: identify the core question, its scope and context, "
        "and what the visitor is trying to understand or do next. Then retrieve a bounded set of "
        "candidate Archive assets that could answer that question. Assess the substance of each "
        "candidate for direct answerability, canonical authority, specificity, source fit, and "
        "supporting evidence. Retrieval rank, ranking scores, popularity, or shared keywords can "
        "help discover candidates, but they cannot decide relevance on their own.\\n\\n"
        "Choose one primary starting asset when it most directly and authoritatively addresses the "
        "visitor's central question. Explain why it is the best starting point and what part of the "
        "question it answers. Add a secondary reference only when it contributes a distinct role "
        "that the primary does not already perform—for example, context, contrast, method, "
        "implication, or limitation. Each secondary reference should add material value, not merely "
        "repeat the same topic or appear because it ranked nearby.\\n\\n"
        "Keep direct Archive claims traceable to the source that makes them; label relationships "
        "drawn across sources as the Guide's synthesis; and keep orientation visibly separate from "
        "both. If the retrieved candidates or evidence do not establish a defensible primary, say "
        "what remains uncertain and ask one focused clarification rather than inventing a hierarchy "
        "or forcing a doorway. For a Guide-design question like this one, explain the method without "
        "attaching a self-referential resource card."
    )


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
