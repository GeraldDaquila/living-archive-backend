"""Multi-asset synthesis and traceable Archive navigation contract.

This contract governs Guide-design questions about connecting several canonical
Living Archive assets. It is intentionally distinct from source attribution:
it requires source-role mapping, relationship explanation, claim provenance,
and a verified ordered navigation path. It never fabricates retrieved assets.
"""
import re


def is_archive_asset_selection_question(question: str) -> bool:
    text = " ".join(str(question or "").casefold().split())
    asks_method = bool(re.search(r"\b(?:how should|how does|what criteria|what method|how can|how would)\b", text))
    names_guide = bool(re.search(r"\b(?:use|the guide|guide)\b", text))
    names_assets = bool(re.search(
        r"\b(?:archive assets?|three assets?|multiple assets?|several assets?|"
        r"starting asset|primary asset|secondary references?|starting point|"
        r"source selection|resource selection|cross[- ]asset)\b", text
    ))
    selection_or_synthesis = bool(re.search(
        r"\b(?:identify|select|choose|rank|distinguish|prioriti[sz]e|recommend|"
        r"connect|connecting|synthesi[sz]e|relationship|navigation path|traceable)\b", text
    ))
    return asks_method and names_guide and names_assets and selection_or_synthesis


def build_archive_asset_selection_instruction(question: str) -> str:
    if not is_archive_asset_selection_question(question):
        return ""
    return """MULTI-ASSET ARCHIVE SYNTHESIS AND TRACEABLE NAVIGATION:
Answer the Guide-design question directly. Explain an operational method, not a hypothetical completed retrieval and not a generic essay. First decompose the visitor's question into the distinct informational needs or subquestions it contains. Retrieve a bounded candidate set from the canonical Archive and inspect the actual asset content, not only titles, snippets, embeddings, ranking scores, or shared keywords. Select assets only where each makes a distinct, necessary contribution to one or more subquestions. Build an explicit source-role map: for every selected asset state (a) the question component it addresses, (b) the source-supported contribution, (c) what it does not establish, and (d) how it relates to the other selected assets. Explain the connecting logic across the assets; distinguish direct source claims from Guide synthesis and from orientation. Do not flatten different concepts, authorities, scales, or limits into a false consensus. Produce an ordered navigation path: give each asset's verified canonical title and URL, a concise reason to open it, and the recommended reading order; explain why that order helps the visitor move from one part of the question to the next. Verify each destination against the canonical Archive record before displaying it. A link is not verified merely because a provider suggested it or a search result contains it. If an asset, title, locator, relationship, or URL cannot be verified, disclose the gap and omit the unsupported item rather than inventing it. If fewer than three assets materially contribute, use fewer; never pad the path to meet a number. If no sufficient set is found, state what is missing and ask one focused clarification or offer a transparent retrieval limitation. Do not attach a self-referential resource doorway to a Guide-design question."""


def build_archive_asset_selection_recovery(question: str) -> str:
    """Return a bounded method answer without pretending retrieval occurred."""
    if not is_archive_asset_selection_question(question):
        return ""
    return (
        "USE should begin by breaking the visitor's question into the distinct things it needs to explain. "
        "It should then search the canonical Living Archive for a bounded set of candidate assets and inspect "
        "their actual contents. Search rank, shared keywords, titles, or topical similarity can help discover "
        "material, but they do not establish that an asset answers the question.\n\n"
        "For each asset that materially contributes, USE should record the part of the question it addresses, "
        "the specific contribution supported by that source, the limits of what it establishes, and its "
        "relationship to the other assets. The connection must be explained, not merely asserted: show how "
        "the sources complement, qualify, contextualize, or distinguish one another. Preserve differences in "
        "authority, scope, scale, and meaning rather than forcing them into a single claim.\n\n"
        "The final answer should separate three layers: claims directly supported by each Archive asset; "
        "the Guide's cross-source synthesis, with the reasoning that connects those claims; and brief "
        "orientation that helps the visitor understand the whole. Each source-derived claim should point to "
        "the asset that supports it.\n\n"
        "Then provide an ordered navigation path using each asset's verified canonical title and URL. Explain "
        "what the visitor will find there and why to read it in that order. Verify every destination against "
        "the canonical Archive record; never infer a URL from a title or trust an unverified search result. "
        "Use only the assets that add distinct value—three are appropriate when three are genuinely needed, "
        "not as a quota. If a source, relationship, or destination cannot be verified, say so and omit it. "
        "If the available material is insufficient, identify the gap and ask one focused clarification rather "
        "than fabricating a connection or navigation path. This is the method USE should follow; no actual "
        "three-asset retrieval is claimed in answering this design question."
    )


def evaluate_archive_asset_selection_response(question: str, response: str) -> dict:
    applies = is_archive_asset_selection_question(question)
    if not applies:
        return {"applies": False, "passed": True, "missing": []}
    text = " ".join(str(response or "").casefold().split())
    checks = {
        "question_decomposition": bool(re.search(r"\b(?:decompos\w*|distinct|subquestion|parts? of the question|informational needs)\b", text)),
        "content_based_retrieval": bool(re.search(r"\b(?:retrieve|search|candidate|candidates)\b", text) and re.search(r"\b(?:actual contents?|substance|inspect|source material)\b", text)),
        "distinct_source_roles": bool(re.search(r"\b(?:each|per) asset\b", text) and re.search(r"\b(?:contribution|role|addresses|supports)\b", text) and re.search(r"\b(?:distinct|different|complement)\b", text)),
        "relationship_explanation": bool(re.search(r"\b(?:relationship|connect|connection|complement|qualif|contextualiz|distinguish)\w*\b", text)),
        "claim_synthesis_orientation_separation": all(re.search(p, text) for p in (r"\b(?:(?:direct|source-supported) claims?|claims? directly supported)\b", r"\bsynthesis\b", r"\borientation\b")),
        "claim_level_provenance": bool(re.search(r"\b(?:claim|claims)\b", text) and re.search(r"\b(?:source|asset)\b", text) and re.search(r"\b(?:support|attribute|trace|point)\w*\b", text)),
        "ordered_navigation_path": bool(re.search(r"\b(?:ordered|reading order|order to read|sequence)\b", text) and re.search(r"\b(?:navigation path|navigate|open)\b", text)),
        "canonical_link_verification": bool(re.search(r"\bcanonical\b", text) and re.search(r"\b(?:verify|verified|verification)\w*\b", text) and re.search(r"\burl\b", text)),
        "no_asset_quota_or_padding": bool(re.search(r"\b(?:only|fewer|less than three|not a quota|not pad|materially contribute|distinct value)\b", text)),
        "transparent_failure": bool(re.search(r"\b(?:cannot be verified|cannot verify|insufficient|unavailable|missing|uncertain)\b", text) and re.search(r"\b(?:disclose|state|omit|clarif|rather than|never invent)\w*\b", text)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"applies": True, "passed": not missing, "missing": missing, "checks": checks}


def is_archive_asset_selection_guide_design_question(question: str) -> bool:
    """The request asks how USE should work, not for an actual subject retrieval."""
    text = " ".join(str(question or "").casefold().split())
    return is_archive_asset_selection_question(text) and bool(re.search(
        r"\b(?:how should use|how should the guide|how does use|how can use)\b", text
    ))
