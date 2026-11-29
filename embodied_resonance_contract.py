"""Question-specific contract for embodied and phenomenological explanations of resonance."""
import re

def is_embodied_resonance_question(question: str) -> bool:
    text = str(question or "")
    return bool(re.search(r"\bresonan\w*\b", text, re.I) and re.search(r"\b(?:body|bodily|breath|breathing|attention|relationships?|feel|experience|embodied)\b", text, re.I))

def has_embodied_resonance_explanation(response: str) -> bool:
    text = str(response or "").casefold()
    required = (
        r"\b(?:physics|physical resonance)\b",
        r"\b(?:subjective|experience|felt sense|phenomenolog)\w*\b",
        r"\b(?:not proof|not by itself|not a medical|not a physiological)\b",
        r"\b(?:breath|breathing)\b",
        r"\b(?:attention|attunement|listening)\b",
        r"\b(?:relationships?|relational)\b",
        r"\b(?:metaphor|interpretation)\b",
    )
    return all(re.search(pattern, text) for pattern in required)

def embodied_resonance_recovery() -> str:
    return "“Resonance” can describe several related experiences, but it helps not to treat them as one literal bodily mechanism. In physics, resonance has a specific meaning: a system responds strongly when it is driven near one of its natural frequencies. In ordinary descriptions of experience, people also use the word for a felt sense of fit, responsiveness, or attunement. That second use is meaningful, but it is not by itself a medical or physiological diagnosis.\n\nIn the body, someone might notice a pulse, warmth, tingling, muscle release, a change in posture, or simply a sense of ease; another person may notice none of these. Breath may feel less forced or easier to follow, but that does not mean an invisible force is carrying it. Attention may settle on a person, idea, activity, or sound because it feels coherent or engaging. These are reports of experience, not proof that the body is literally vibrating in sympathy with an external object. If a sensation is new, persistent, painful, or worrying, it is better treated as a bodily symptom to assess on its own terms rather than interpreted as resonance.\n\nIn relationships, “being in sync” can mean that people are tracking one another: listening, responding, adjusting pace, and finding that their words and actions fit the moment. It is not mind-reading, perfect agreement, or evidence that two people are destined for one another. Attunement can be checked in ordinary ways—does each person feel heard, can either disagree safely, and can the connection tolerate correction? A useful distinction is this: bodily sensations are what you notice; resonance is one possible interpretation of them; relational attunement is something you assess through mutual interaction over time. The experience may feel like things are coming into alignment, but the metaphor should not be mistaken for a measured mechanism."
