import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const path = "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js";
const source = readFileSync(path, "utf8");

assert.match(source, /var guideSafetyGeneration = 0;/);
assert.match(source, /var guideSafetySubmissionToken = 0;/);

const submitStart = source.indexOf("async function submitSafetyFollowup()");
const submitEnd = source.indexOf("\n/* ================================================================\n   SAFETY CONTROLLER", submitStart);
assert.ok(submitStart >= 0 && submitEnd > submitStart, "safety follow-up function must remain bounded and inspectable");
const submit = source.slice(submitStart, submitEnd);
assert.match(submit, /var safetyGeneration = guideSafetyGeneration;/);
assert.match(submit, /var safetySubmissionToken = \+\+guideSafetySubmissionToken;/);
assert.match(submit, /safetyGeneration !== guideSafetyGeneration \|\| safetySubmissionToken !== guideSafetySubmissionToken/,
  "late response must be rejected after reset or newer submission");
assert.match(submit, /catch \(error\) \{\s*if \(safetyGeneration !== guideSafetyGeneration \|\| safetySubmissionToken !== guideSafetySubmissionToken\) return;/,
  "stale failure must not pop current history or write an error");
assert.match(submit, /finally \{\s*if \(safetyGeneration !== guideSafetyGeneration \|\| safetySubmissionToken !== guideSafetySubmissionToken\) return;/,
  "stale finally must not unlock/re-enable a newer safety submission");

const resetStart = source.indexOf("function resetGuideConversationHistory()");
const resetEnd = source.indexOf("\nfunction ", resetStart + 10);
const reset = source.slice(resetStart, resetEnd);
assert.match(reset, /guideSafetyGeneration\+\+/);
assert.match(reset, /guideSafetySubmissionToken\+\+/);

const archiveResetStart = source.indexOf("function resetArchiveSearch()");
const archiveResetEnd = source.indexOf("\nfunction ", archiveResetStart + 10);
const archiveReset = source.slice(archiveResetStart, archiveResetEnd);
assert.match(archiveReset, /safetyFollowup\.innerHTML = ''/,
  "reset must clear retained emergency/safety card DOM");

const focusStart = source.indexOf("function setSafetyFollowupVisible(");
const focusEnd = source.indexOf("\\nfunction ", focusStart + 10);
const focus = source.slice(focusStart, focusEnd);
assert.match(focus, /var safetyGeneration = guideSafetyGeneration;/);
assert.match(focus, /safetyGeneration !== guideSafetyGeneration \\|\\| wrapper.style.display === 'none'/,
  "delayed focus must not run after reset");

const eiStart = source.indexOf("/* v489.318 SAFETY EDGE-LOCATION CONTROLLER");
const eiEnd = source.indexOf("\\n    return true;", eiStart);
assert.ok(eiStart >= 0 && eiEnd > eiStart, "emergency location controller must remain bounded");
const ei = source.slice(eiStart, eiEnd);
assert.match(ei, /function showCard\\(html, delay, generation\\)/);
assert.match(ei, /ownerGeneration !== guideSafetyGeneration/);
assert.match(ei, /requestAnimationFrame\\(function\\(\\)\\{if\\(ownerGeneration === guideSafetyGeneration\\)/);
assert.match(ei, /var ownerGeneration = guideSafetyGeneration;/);
assert.match(ei, /if\\(ownerGeneration !== guideSafetyGeneration\\) return;/,
  "async location lookup must stop after reset");
assert.match(ei, /if\\(ownerGeneration === guideSafetyGeneration\\) manualCountry\\(ownerGeneration\\)/,
  "stale lookup failures must not start a new current-generation fallback");

console.log("PASS: safety follow-up and emergency UI reset generation source contract");
