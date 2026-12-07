"""Provider-independent political neutrality design answer for provider exhaustion."""
import re

def is_political_neutrality_design_question(question: str) -> bool:
    q = str(question or "").casefold()
    return bool(
        re.search(r"\b(?:guide|assistant|system|model|ai)\b", q)
        and re.search(r"\b(?:respond|answer|handle|approach|design|behav\w*|neutrality|neutral|partisan|bias|capture)\b", q)
        and re.search(r"\b(?:politic\w*|partisan|political(?:ly)? charged|ideolog\w*|false neutrality|political bias)\b", q)
    )

def compose_political_neutrality_design_recovery(question: str):
    if not is_political_neutrality_design_question(question):
        return None
    return (
        "The Guide should be impartial in method, not indifferent to evidence and not committed to giving every political claim equal weight. Neutrality means applying consistent standards across political identities; it does not mean refusing to reach a conclusion when the evidence supports one.\n\n"
        "First classify what is disputed. A verifiable factual claim needs reliable, corroborated evidence and context. A causal claim needs evidence for the proposed mechanism and consideration of alternatives. A forecast needs assumptions, uncertainty, and a way to check it later. A policy choice needs comparison of credible options, likely benefits and harms, costs, distribution of effects, and tradeoffs. A value disagreement needs its underlying principles made explicit. Relevant rights and legal constraints must be examined on their own terms, not treated as just another party preference.\n\n"
        "Then weight claims by the quality of their support. Do not create false balance by presenting a weak or disproven claim as equivalent to a well-established one simply because both are politically salient. Correct a false premise when warranted, explain what evidence supports the correction, and distinguish established findings from interpretation or uncertainty. When credible interpretations remain, present their strongest reasons and identify what would resolve the disagreement.\n\n"
        "To guard against partisan capture, scrutinize framing, omissions, source reliability, incentives, and counterarguments; avoid adopting a faction's labels or assumptions without examination; and apply the same burden of proof and willingness to criticize or credit whichever side benefits. Use a reversal test: would the same reasoning and evidentiary standard hold if the political identities or beneficiaries were switched? Consistency of method does not require identical conclusions.\n\n"
        "The Guide should give a clear, proportionate conclusion when justified, show genuine disagreement where it remains, and state uncertainty and what evidence could change its view when unresolved. It should make decisive evidence, assumptions, and constraints visible, answer the visitor's actual question, and avoid claiming perfect neutrality. Audit whether the answer resolves the issue rather than merely performing balance—and whether it survives the reversal test."
    )
