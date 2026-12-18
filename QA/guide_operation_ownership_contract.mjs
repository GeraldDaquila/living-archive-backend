import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const controllerPath = "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js";
const source = readFileSync(controllerPath, "utf8");
const startMarker = "var guideConversationGeneration = 0;";
const endMarker = "\n/* ================================================================\n   QUERY FIELD PRESENTATION";
const start = source.indexOf(startMarker);
const end = source.indexOf(endMarker, start);
assert.ok(start >= 0 && end > start, "unified ownership primitive must remain an isolated source block");

const ownershipSource = source.slice(start, end);
const sandbox = {};
vm.runInNewContext(ownershipSource + `
  globalThis.api = {
    beginGuideConversation: beginGuideConversation,
    invalidateGuideConversation: invalidateGuideConversation,
    beginGuideOperation: beginGuideOperation,
    ownsGuideOperation: ownsGuideOperation,
    releaseGuideOperation: releaseGuideOperation,
    generation: function () { return guideConversationGeneration; }
  };
`, sandbox);

const api = sandbox.api;

// Ordinary and safety child operations share their parent generation.
const parent = api.generation();
const main = api.beginGuideOperation("main-submit", "main-submit");
const safetySession = api.beginGuideOperation("safety-session", "safety-session");
assert.equal(main.generation, parent);
assert.equal(safetySession.generation, parent);
assert.equal(api.ownsGuideOperation(main), true);
assert.equal(api.ownsGuideOperation(safetySession), true);

// Completing the main request must not terminate the parent or safety session.
assert.equal(api.releaseGuideOperation(main), true);
assert.equal(api.ownsGuideOperation(main), false);
assert.equal(api.ownsGuideOperation(safetySession), true);
assert.equal(api.generation(), parent);

// A terminal safety response may close the session before the child request's
// finally runs. The child retains authority for its own cleanup, but not for
// any session-bound focus or emergency callback.
const safetySubmission = api.beginGuideOperation("safety-followup", "safety-followup");
assert.equal(api.releaseGuideOperation(safetySession), true);
assert.equal(api.ownsGuideOperation(safetySession), false);
assert.equal(api.ownsGuideOperation(safetySubmission), true);
assert.equal(api.releaseGuideOperation(safetySubmission), true);

// Replacing a slot revokes only its former owner.
const first = api.beginGuideOperation("ordinary-followup", "ordinary-followup");
const replacement = api.beginGuideOperation("ordinary-followup", "ordinary-followup");
assert.equal(api.ownsGuideOperation(first), false);
assert.equal(api.ownsGuideOperation(replacement), true);
assert.equal(api.releaseGuideOperation(first), false, "stale finally must not release replacement slot");
assert.equal(api.ownsGuideOperation(replacement), true);
const activeSafetySession = api.beginGuideOperation("safety-session", "safety-session");
const activeSafetyChild = api.beginGuideOperation("safety-followup", "safety-followup");

// Reset invalidates every child synchronously, including the safety session.
const beforeReset = api.generation();
const nextGeneration = api.invalidateGuideConversation();
assert.equal(nextGeneration, beforeReset + 1);
assert.equal(api.ownsGuideOperation(safetySession), false);
assert.equal(api.ownsGuideOperation(activeSafetySession), false);
assert.equal(api.ownsGuideOperation(activeSafetyChild), false);
assert.equal(api.ownsGuideOperation(replacement), false);
assert.equal(api.releaseGuideOperation(replacement), false);

// A new main inquiry starts a fresh parent; its child is immediately admissible.
const newParent = api.beginGuideConversation();
assert.equal(newParent, nextGeneration + 1);
const newMain = api.beginGuideOperation("main-submit", "main-submit");
assert.equal(api.ownsGuideOperation(newMain), true);
assert.equal(newMain.generation, newParent);

console.log("PASS: A-01 unified conversation/operation ownership primitive");
