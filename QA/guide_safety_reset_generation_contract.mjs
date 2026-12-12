import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const path = "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js";
const source = readFileSync(path, "utf8");
assert.ok(source.includes("var guideSafetyGeneration = 0;"));
assert.ok(source.includes("var guideSafetySubmissionToken = 0;"));

const submitStart = source.indexOf("async function submitSafetyFollowup()");
const submitEnd = source.indexOf("\n/* ================================================================\n   SAFETY CONTROLLER", submitStart);
assert.ok(submitStart >= 0 && submitEnd > submitStart);
const submit = source.slice(submitStart, submitEnd);
assert.ok(submit.includes("var safetyGeneration = guideSafetyGeneration;"));
assert.ok(submit.includes("var safetySubmissionToken = ++guideSafetySubmissionToken;"));
assert.ok(submit.includes("safetyGeneration !== guideSafetyGeneration || safetySubmissionToken !== guideSafetySubmissionToken"));
assert.ok(submit.includes("catch (error) {\n\n    if (safetyGeneration !== guideSafetyGeneration"));
assert.ok(submit.includes("finally {\n\n    if (safetyGeneration !== guideSafetyGeneration"));

const resetStart = source.indexOf("function resetGuideConversationHistory()");
const resetEnd = source.indexOf("\nfunction ", resetStart + 10);
const reset = source.slice(resetStart, resetEnd);
assert.ok(reset.includes("guideSafetyGeneration++;"));
assert.ok(reset.includes("guideSafetySubmissionToken++;"));

const archiveResetStart = source.indexOf("function resetArchiveSearch()");
const archiveResetEnd = source.indexOf("\nfunction ", archiveResetStart + 10);
assert.ok(source.slice(archiveResetStart, archiveResetEnd).includes("safetyFollowup.innerHTML = ''"));

const focusStart = source.indexOf("function setSafetyFollowupVisible(");
const focusEnd = source.indexOf("\nfunction ", focusStart + 10);
const focus = source.slice(focusStart, focusEnd);
assert.ok(focus.includes("var safetyGeneration = guideSafetyGeneration;"));
assert.ok(focus.includes("safetyGeneration !== guideSafetyGeneration || wrapper.style.display === 'none'"));

const eiStart = source.indexOf("/* v489.318 SAFETY EDGE-LOCATION CONTROLLER");
const eiEnd = source.indexOf("\n    return true;", eiStart);
assert.ok(eiStart >= 0 && eiEnd > eiStart);
const ei = source.slice(eiStart, eiEnd);
assert.ok(ei.includes("function showCard(html, delay, generation)"));
assert.ok(ei.includes("ownerGeneration !== guideSafetyGeneration"));
assert.ok(ei.includes("requestAnimationFrame(function(){if(ownerGeneration === guideSafetyGeneration)"));
assert.ok(ei.includes("if(ownerGeneration !== guideSafetyGeneration) return;"));
assert.ok(ei.includes("if(ownerGeneration === guideSafetyGeneration) manualCountry(ownerGeneration)"));

console.log("PASS: safety follow-up and emergency UI reset generation source contract");
