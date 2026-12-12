import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const path = "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js";
const source = readFileSync(path, "utf8");

const followupStart = source.indexOf("async function submitOrdinaryFollowup(");
const followupEnd = source.indexOf("\n/* ================================================================", followupStart);
assert.ok(followupStart >= 0 && followupEnd > followupStart, "ordinary follow-up must be present");
const followup = source.slice(followupStart, followupEnd);

const resetStart = source.indexOf("function resetGuideConversationHistory()");
const resetEnd = source.indexOf("\nfunction ", resetStart + 10);
assert.ok(resetStart >= 0 && resetEnd > resetStart, "conversation reset must be present");
const reset = source.slice(resetStart, resetEnd);

assert.match(reset, /guideOrdinaryFollowupGeneration\+\+/,
  "reset must invalidate pending ordinary follow-up generation");
assert.match(reset, /guideOrdinaryFollowupInFlight\s*=\s*false/,
  "reset must release the shared follow-up latch");
assert.match(reset, /guideConversationHistory\s*=\s*\[\]/,
  "reset must clear old shared conversation history");

assert.match(followup, /var interactionGeneration\s*=\s*guideOrdinaryFollowupGeneration/,
  "follow-up must capture the interaction generation before awaiting");
assert.match(followup, /await fetchUSE[\s\S]*?if \(interactionGeneration !== guideOrdinaryFollowupGeneration\) return;/,
  "late fetch result must be fenced");
assert.match(followup, /await res\.json\(\)[\s\S]*?if \(interactionGeneration !== guideOrdinaryFollowupGeneration\) return;/,
  "late parsed response must be fenced");
assert.match(followup, /if \(interactionGeneration !== guideOrdinaryFollowupGeneration\) return;[\s\S]*?renderGuideAnswerContent/,
  "response rendering must occur only after the current-generation check");
assert.match(followup, /if \(interactionGeneration !== guideOrdinaryFollowupGeneration\) return;[\s\S]*?guideConversationHistory\.push\(\{ role: 'assistant'/,
  "late answer must not enter the reset/new-query history");
assert.match(followup, /catch \(error\) \{\s*if \(interactionGeneration !== guideOrdinaryFollowupGeneration\) return;/,
  "late rejection must not pop new history or show stale error UI");
assert.match(followup, /finally \{\s*if \(interactionGeneration !== guideOrdinaryFollowupGeneration\) return;/,
  "stale finally must not release or rewrite a newer submission's UI latch");

const submitStart = source.indexOf("async function useGuideSubmit(event)");
const submitEnd = source.indexOf("\nfunction ", submitStart + 10);
const submit = source.slice(submitStart, submitEnd);
assert.match(submit, /resetGuideConversationHistory\(\);[\s\S]*?var requestToken = \+\+guideRequestSequence/,
  "new main query must reset then claim a fresh request owner");
assert.match(submit, /guideOrdinaryFollowupGeneration\+\+;[\s\S]*?guideOrdinaryFollowupInFlight\s*=\s*false/,
  "new main query must invalidate old follow-up and take over the latch");
assert.match(submit, /guideActiveRequestToken !== requestToken \|\| resetGeneration !== guideResetGeneration/,
  "main query must reject continuations from an obsolete request/reset generation");

console.log("PASS: ordinary Guide follow-up reset/new-query generation fencing source contract");
