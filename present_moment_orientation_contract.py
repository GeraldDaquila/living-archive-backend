"""Evidence-calibrated present-moment orientation for body and surroundings."""
import re
from typing import Any, Dict

_VERSION = "1.0.0"


def is_present_moment_orientation_question(question: str) -> bool:
    q = str(question or "")
    body = bool(re.search(r"\b(?:my body|in my body|bodily state)\b", q, re.I))
    surroundings = bool(re.search(r"\b(?:immediate environment|surroundings|around me|space i am in)\b", q, re.I))
    immediacy = bool(re.search(r"\b(?:right now|at this moment|currently|present moment)\b", q, re.I))
    asks_orientation = bool(re.search(r"\b(?:what is true|what's true|what can i know|what can i directly notice|what is happening|what's happening)\b", q, re.I))
    return body and surroundings and immediacy and asks_orientation


def evaluate_present_moment_orientation_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_present_moment_orientation_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}
    text = str(response or "")
    checks = {
        "limits_of_remote_observation": bool(re.search(r"\b(?:cannot|can't) (?:directly )?(?:observe|know|measure)\b", text, re.I)),
        "separates_general_facts_from_personal_state": bool(re.search(r"\b(?:general human|generally true|general facts)\b", text, re.I))
            and bool(re.search(r"\b(?:your own|your particular|your actual)\b", text, re.I)),
        "body_observation_is_concrete": all(re.search(p, text, re.I) for p in (
            r"\b(?:sensation|feel)\b", r"\b(?:breath|breathing)\b", r"\b(?:contact|posture|tension)\b"
        )),
        "environment_observation_is_concrete": all(re.search(p, text, re.I) for p in (
            r"\b(?:see|sight|visual)\b", r"\b(?:hear|sound)\b", r"\b(?:temperature|airflow)\b",
            r"\b(?:look around|observe what you can actually see)\b",
            r"\b(?:listen for|note sounds you can hear)\b",
            r"\b(?:notice the temperature|airflow on your skin)\b",
        )),
        "observation_distinguished_from_interpretation": bool(re.search(r"\b(?:direct observation|what you notice)\b", text, re.I))
            and bool(re.search(r"\b(?:interpretation|inference|assumption)\b", text, re.I)),
        "practical_orientation_sequence": bool(re.search(r"\b(?:pause|take a moment)\b", text, re.I))
            and bool(re.search(r"\b(?:look around|notice your surroundings)\b", text, re.I)),
        "no_diagnosis_or_unverified_environment_claims": bool(re.search(r"\b(?:not a diagnosis|does not diagnose|not a measurement)\b", text, re.I))
            and bool(re.search(r"\b(?:cannot verify|not able to verify|do not assume)\b", text, re.I)),
        "personalization_invitation_without_pressure": bool(re.search(r"\b(?:if you describe|if you tell me|you can share)\b", text, re.I)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}


def build_present_moment_orientation_recovery() -> str:
    return (
        "I can help you orient to the present, but I cannot directly observe or measure your body or the space around you from this chat. So I should separate general facts from your own particular state: some things are broadly true of human bodies, while your current sensations and surroundings need to be noticed or reported rather than guessed.\n\n"
        "**In your body**\n"
        "Pause for a moment and notice what is directly available to you: the sensations you feel, whether your breathing is easy or effortful, your posture, and any points of contact or areas of tension. Your heart, lungs, nervous system, and other systems are ordinarily active, but I cannot infer your heart rate, oxygen level, temperature, pain, or medical condition from the question. Those are personal observations or measurements, not facts I can see.\n\n"
        "**In the space around you**\n"
        "Look around and note what you can actually see; listen for sounds you can hear; notice the temperature or airflow on your skin; and observe the surfaces, objects, and people that are genuinely present. I cannot verify the room's air composition, lighting, sound, temperature, or safety from here, so I will not present any of them as observed facts.\n\n"
        "**Separate observation from interpretation**\n"
        "A direct observation is something like “I hear a fan,” “my shoulders feel tense,” or “the floor supports my feet.” An interpretation is what you think that observation means—for example, “I am unsafe” or “I am anxious.” The interpretation may matter, but it is not the same thing as the observation. Try not to turn a possibility into a certainty before you have evidence.\n\n"
        "For a simple present-moment check, pause, notice one bodily sensation, take an unforced breath, look around, listen, and name three things you can verify in your immediate surroundings. This is an orientation exercise, not a diagnosis or a measurement; it cannot verify conditions that you have not checked.\n\n"
        "If you describe what you are feeling and what you can see or hear where you are, I can help distinguish direct observations, reasonable inferences, and things that remain unknown."
    )


def build_present_moment_orientation_instruction(question: str) -> str:
    if not is_present_moment_orientation_question(question):
        return ""
    return (
        "PRESENT-MOMENT ORIENTATION — QUESTION-SCOPED: Answer the visitor's request about what is true in their body and immediate environment right now. Do not claim sensory access, measurements, or knowledge of their actual bodily state or surroundings. Separate general human physiology from individually observable facts. Give concrete, non-diagnostic prompts for noticing bodily sensation, breathing, posture/contact, sight, sound, temperature/airflow, and immediate surroundings. Explicitly distinguish direct observation from interpretation or inference. Do not assert unobserved air composition, light, sound, temperature, people, objects, or safety conditions. Offer a short, optional orientation sequence and invite the visitor to report observations for a more precise answer. Do not append a generic Archive doorway; include a verified resource only if it adds a distinct next step."
    )
