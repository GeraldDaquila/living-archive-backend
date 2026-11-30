"""Question-scoped integrity contract for narratives that offer hope, agency, and meaning.

This contract protects critical thought and operational clarity. It is intentionally
limited to the question family and does not grant exact-answer or runtime-learning
authority to any response-quality exemplar.
"""
import re
from typing import Any, Dict, List

_VERSION = "1.1.0"
_DANGLING_END = re.compile(
    r"\b(?:that|which|because|although|while|and|or|but|to|of|for|with|between|from|as|than|the|a|an|in|on|by|if|when|where)\s*[.!?,;:…—-]*$",
    re.I,
)
_MIXED_SCRIPT_TOKEN = re.compile(
    r"(?<!\S)[A-Za-z][A-Za-z’'-]*[\u3400-\u9fff]+[^\s]*|"
    r"(?<!\S)[\u3400-\u9fff]+[A-Za-z][A-Za-z’'-]*[^\s]*"
)


def is_narrative_discernment_question(question: str) -> bool:
    q = str(question or "").casefold()
    has_narrative = bool(re.search(r"\b(?:narrative|narratives|story|stories|worldview|frameworks?)\b", q))
    has_hope_agency_meaning = all(
        re.search(pattern, q)
        for pattern in (r"\bhope\b", r"\bagency\b", r"\bmeaning\b")
    )
    has_critical_thought = bool(
        re.search(r"\b(?:critical\s+thought|critical\s+thinking|question(?:ing)?|skepticism|doubt)\b", q)
    )
    return has_narrative and has_hope_agency_meaning and has_critical_thought


def evaluate_narrative_discernment_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_narrative_discernment_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}

    text = str(response or "").strip()
    folded = text.casefold()
    missing: List[str] = []

    if not re.search(r"\bhope\b.{0,120}\b(?:credible|plausible|possibility|possible|workable)\b|\b(?:credible|plausible|possibility)\b.{0,100}\bhope\b", folded):
        missing.append("hope_grounded_as_possibility")
    if not (
        re.search(r"\bagency\b", folded)
        and re.search(r"\b(?:choices?|actions?|capacity)\b", folded)
        and re.search(r"\b(?:constraints?|resources?|authority|power|collective|conditions)\b", folded)
    ):
        missing.append("agency_made_operational_without_blame")
    if not (
        re.search(r"\bmeaning\b", folded)
        and re.search(r"\b(?:interpret|values?|responsibilit|purpose)\w*\b", folded)
        and re.search(r"\b(?:not|without|rather than)\b.{0,100}\b(?:impose|prescribe|official|single|suffering|same meaning)\b", folded)
    ):
        missing.append("meaning_preserved_without_coercion")
    if not re.search(r"\b(?:critical\s+thought|critical\s+thinking|questions?|evidence|doubt|scrutiny)\b", folded):
        missing.append("critical_inquiry_preserved")
    if not re.search(r"\b(?:invite|welcome|withstand|allow|permit)\w*\b.{0,180}\b(?:question|doubt|evidence|disagreement|revision|revise|scrutiny)\w*\b", folded):
        missing.append("inquiry_welcomed")
    if not re.search(r"\b(?:demand|require|surrender|submit|unquestioning|disloyalty|betrayal)\w*\b", folded):
        missing.append("belief_demand_distinguished")
    if not (
        re.search(r"\b(?:not every|not all|vary|varies|differ|widely)\b", folded)
        and re.search(r"\b(?:judge|evaluate|examine)\b.{0,100}\b(?:particular|specific|story|narrative|practices)\b", folded)
    ):
        missing.append("tradition_and_genre_nuance")

    model_checks = (
        (r"\bsynthesis\b.{0,100}\b(?:brings?|bring|combines?|combine|compares?|compare|accounts|together)\b", "model_synthesis_explained"),
        (r"\bcontextualization\b.{0,100}\b(?:places?|place|historical|social|cultural|material|circumstances|context)\b", "model_contextualization_explained"),
        (r"\binterpretation\b.{0,100}\b(?:examines?|examine|meaning|assumptions?|claims?)\b", "model_interpretation_explained"),
        (r"\brelationship[- ]mapping\b.{0,100}\b(?:traces?|trace|people|institutions|events|incentives|consequences|affect)\b", "model_relationship_mapping_explained"),
    )
    for pattern, label in model_checks:
        if not re.search(pattern, folded):
            missing.append(label)
    if not (
        re.search(r"\b(?:discernment|verify|verification)\b", folded)
        and re.search(r"\b(?:evidence|uncertainty|revise|revision|change my view)\b", folded)
        and re.search(r"\bhuman judgment\b", folded)
    ):
        missing.append("discernment_verification_and_human_judgment")
    if not (
        re.search(r"\b(?:consider a|for example|consider|when you encounter)\b", folded)
        and re.search(r"\b(?:ask|write down|test)\b", folded)
        and re.search(r"\b(?:evidence|supporting evidence)\b", folded)
        and re.search(r"\b(?:who|whose)\b", folded)
        and re.search(r"\b(?:action|act)\w*\b", folded)
    ):
        missing.append("practical_discernment_step")

    mixed_script_match = _MIXED_SCRIPT_TOKEN.search(text)
    if mixed_script_match:
        missing.append("language_integrity")
        mixed_token = mixed_script_match.group(0)
        latin_prefix = re.match(r"[A-Za-z][A-Za-z’'-]*", mixed_token)
        if latin_prefix and _DANGLING_END.search(latin_prefix.group(0)):
            missing.append("complete_terminal_clause")
    elif _DANGLING_END.search(text):
        missing.append("complete_terminal_clause")

    return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}


def build_narrative_discernment_recovery() -> str:
    """Return a substantive, bounded answer that operationalizes the contract."""
    return "A narrative can offer hope, agency, and meaning without asking you to surrender critical thought when it functions as an interpretive map, not an unquestionable verdict.\n\nHope, in this sense, is a credible possibility worth working toward—not a guaranteed future or a promise that hardship will disappear. A responsible narrative acknowledges the conditions, uncertainty, costs, and work involved. Agency means more than being told that you can choose: it identifies the real choices available, the skills and relationships that support action, the resources and authority required, and the constraints that individuals or communities cannot remove alone. It should not turn structural barriers into personal blame. Meaning helps people interpret experience, connect it with values, and decide what responsibilities follow. It need not impose one official interpretation, portray suffering as necessary, or demand that everyone find the same meaning.\n\nNo tradition or genre is automatically open to critical thought. Mythic, literary, philosophical, religious, and secular narratives vary widely. Judge a particular story, teaching, institution, or movement by how it behaves: Does it welcome questions, evidence, disagreement, and revision? Can its claims be examined? Does it acknowledge uncertainty and trade-offs? Or does it treat doubt as betrayal, discourage outside evidence, concentrate interpretive authority, or excuse harm in the name of a promised future? The label matters less than the practices and consequences.\n\nThe Living Archive’s Semantic Mediation Model offers a practical way to examine how a narrative makes meaning. Synthesis brings different accounts and pieces of evidence together without pretending that their differences have disappeared. Contextualization places each account in its historical, social, cultural, and material circumstances. Interpretation examines what the claims mean, what assumptions they rely on, and what they leave unsaid. Relationship-mapping traces how people, institutions, events, incentives, and consequences affect one another. Discernment and verification then test the resulting picture against evidence, uncertainty, and human judgment. AI-assisted analysis may help compare information, but it cannot take responsibility for deciding what is true or meaningful.\n\nConsider a community facing a serious water shortage. A hopeful narrative would not promise that unity alone will solve the problem. It would make room for evidence about the water supply, unequal access, available resources, decision-making authority, and the costs of different responses. It would identify actions residents can take together while being honest about what requires institutional support. The meaning might lie in protecting shared life and acting fairly—not in pretending that everyone is affected equally or that disagreement is disloyal.\n\nWhen you encounter a compelling narrative, ask: What exactly is it claiming, and what evidence supports the claim? Whose experience or interests are missing? What conditions make the proposed action possible, and who has the power or resources to act? What evidence would lead me to revise my view? Does this story increase my capacity to understand and act, including the freedom to disagree, or make me more dependent on its authority? A useful next step is to write down one central claim, one piece of supporting evidence, one credible alternative interpretation, and one small action that can be reviewed or changed as new information appears.\n\nThe test is not whether a narrative feels inspiring. It is whether it helps people face reality more honestly, see meaningful choices without denying constraints, and act with responsibility while remaining free to question and revise."
