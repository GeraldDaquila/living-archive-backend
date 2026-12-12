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
const resetArchiveStart = source.indexOf("function resetArchiveSearch()");
const resetArchiveEnd = source.indexOf("\n\n(function () {\n  if (typeof renderSafetyResponse !== 'function') return;", resetArchiveStart + 10);
assert.ok(resetArchiveStart >= 0 && resetArchiveEnd > resetArchiveStart, "archive reset function must be present");
const archiveReset = source.slice(resetArchiveStart, resetArchiveEnd);
assert.match(archiveReset, /guideRoot\.__USE_GUIDE_RESET_SUBMIT_OWNER__\(\)/,
  "the UI reset path must release the Woody submit latch through its reset-owner hook");

assert.match(submit, /guideActiveRequestToken !== requestToken \|\| resetGeneration !== guideResetGeneration/,
  "main query must reject continuations from an obsolete request/reset generation");

console.log("PASS: ordinary Guide follow-up reset/new-query generation fencing source contract");


const safetyStart = source.indexOf("/* v489.318 SAFETY EDGE-LOCATION CONTROLLER");
const safetyEnd = source.indexOf("\n\n    return true;", safetyStart);
assert.ok(safetyStart >= 0 && safetyEnd > safetyStart, "scoped safety location controller must be present");
const safety = source.slice(safetyStart, safetyEnd);

assert.match(source, /var guideSafetyUiGeneration\s*=\s*0/,
  "safety UI must own a distinct generation counter");
assert.match(reset, /guideSafetyUiGeneration\+\+/,
  "conversation reset must invalidate safety UI callbacks");
assert.match(safety, /function showCard\(html, delay, generation\)[\s\S]*?ownerGeneration !== guideSafetyUiGeneration/,
  "delayed card renderer must reject stale safety UI owners");
assert.match(safety, /window\.setTimeout\(function\(\)\{\s*if\(ownerGeneration !== guideSafetyUiGeneration\) return;\s*wrap\.innerHTML/,
  "card timer must check generation immediately before DOM mutation");
assert.match(safety, /requestAnimationFrame\(function\(\)\{if\(ownerGeneration !== guideSafetyUiGeneration\) return;/,
  "fade-in callback must be generation fenced");
assert.match(safety, /var data=await res\.json\(\); if\(ownerGeneration !== guideSafetyUiGeneration\) return;/,
  "emergency resolver must reject late parsed fetch responses");
assert.match(safety, /window\.setTimeout\(function\(\)\{\s*if\(ownerGeneration !== guideSafetyUiGeneration\) return;\s*var yes=document/,
  "country-confirmation handlers must not attach after reset");
assert.match(safety, /if\(ownerGeneration === guideSafetyUiGeneration\) locationStep\(ownerGeneration\)/,
  "safety follow-up button must invoke only its current generation");
assert.match(safety, /if\(ownerGeneration !== guideSafetyUiGeneration\) return;[\s\S]*?if\(v\)resolveEI\(v,ownerGeneration\)/,
  "manual-country submission must invoke only its current generation");

console.log("PASS: safety emergency-location UI reset generation source contract");

const safetySubmitStart = source.indexOf("async function submitSafetyFollowup()");
const safetySubmitEnd = source.indexOf("\n/* ================================================================", safetySubmitStart);
assert.ok(safetySubmitStart >= 0 && safetySubmitEnd > safetySubmitStart, "safety follow-up submitter must be present");
const safetySubmit = source.slice(safetySubmitStart, safetySubmitEnd);
assert.match(source, /var guideSafetySubmissionGeneration\s*=\s*0/,
  "safety submit must own an independent submission generation");
assert.match(reset, /guideSafetySubmissionGeneration\+\+/,
  "reset must invalidate pending safety submissions");
assert.match(safetySubmit, /var submissionGeneration = \+\+guideSafetySubmissionGeneration/,
  "safety submission must claim a new owner before awaiting");
assert.match(safetySubmit, /await fetchUSE[\s\S]*?if \(submissionGeneration !== guideSafetySubmissionGeneration\) return;/,
  "late safety fetch must be fenced before response handling");
assert.match(safetySubmit, /await res\.json\(\)[\s\S]*?if \(submissionGeneration !== guideSafetySubmissionGeneration\) return;/,
  "late safety JSON must be fenced before history or rendering");
assert.match(safetySubmit, /catch \(error\) \{\s*if \(submissionGeneration !== guideSafetySubmissionGeneration\) return;/,
  "late safety rejection must not mutate reset history or response UI");
assert.match(safetySubmit, /finally \{\s*if \(submissionGeneration !== guideSafetySubmissionGeneration\) return;/,
  "stale safety finally must not release or rewrite a newer submission latch");

console.log("PASS: safety follow-up submission reset generation source contract");

