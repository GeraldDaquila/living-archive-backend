import assert from "node:assert/strict";
import vm from "node:vm";
import { readFileSync } from "node:fs";

const prompt = readFileSync("general_guide_composition.py", "utf8");
const css = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.css", "utf8");
const controller = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8");
const answerDoorway = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.js", "utf8");

assert.match(prompt, /VISITOR IDEA-CHUNKING AND READABILITY:/);
assert.match(prompt, /one main idea each/);
assert.match(prompt, /Preserve reasoning and qualifications/);
assert.match(css, /#archive-response-text[\s\S]*?font-size: 19px !important/);
assert.match(css, /@media \(max-width: 700px\)[\s\S]*?font-size: 20px !important/);
assert.match(css, /max-width: 66ch/);
assert.match(css, /line-height: 1\.78 !important/);
assert.match(controller, /USE_FRONTEND_BUILD = 'v489\.335-inline-ordered-list-normalization'/);
assert.match(controller, /function normalizeGuideInlineOrderedListItems\(/);\nassert.match(controller, /function renderGuideAnswerContent\(/);
assert.equal((controller.match(/renderGuideAnswerContent\(responseText, data\.response\)/g) || []).length, 2,
  "main answers and ordinary follow-ups must share the same renderer");
assert.match(controller, /sanitizeMarkdown\(html\)/);
assert.match(controller, /target\.replaceChildren\(fragment\)/);
console.log("PASS: Guide semantic chunking, shared rendering, and mobile typography contract");

const observerStart = answerDoorway.indexOf("function observeVisitorAnswer()");
const observerEnd = answerDoorway.indexOf("\n  if (document.readyState", observerStart);
assert.ok(observerStart >= 0 && observerEnd > observerStart, "answer observer boundaries must be present");
const observerSource = answerDoorway.slice(observerStart, observerEnd) + "\nthis.observeVisitorAnswer = observeVisitorAnswer;";
let mountedAnswer = null;
const observed = [];
const formatCalls = [];
class FakeMutationObserver {
  constructor(callback) { this.callback = callback; this.target = null; this.options = null; this.disconnected = false; observed.push(this); }
  observe(target, options) { this.target = target; this.options = options; }
  disconnect() { this.disconnected = true; }
}
const fakeDocument = { documentElement: { dataset: {} }, querySelector() { return mountedAnswer; } };
const observerContext = {
  document: fakeDocument,
  MutationObserver: FakeMutationObserver,
  formatLongSingleBlockParagraphs(target) { formatCalls.push(["paragraphs", target]); },
  formatInlineOrderedSteps(target) { formatCalls.push(["steps", target]); }
};
vm.createContext(observerContext);
vm.runInContext(observerSource, observerContext);
observerContext.observeVisitorAnswer();
assert.equal(observed.length, 1, "late-mount discovery observer must be installed when answer is absent");
assert.equal(observed[0].target, fakeDocument.documentElement);
mountedAnswer = { dataset: {} };
observed[0].callback();
assert.equal(mountedAnswer.dataset.laReadableAnswerObserver, "1", "late-mounted answer must receive the scoped observer");
assert.equal(observed[0].disconnected, true, "discovery observer must disconnect after the answer mounts");
assert.equal(observed.length, 2, "one scoped answer observer must replace discovery");
assert.equal(observed[1].target, mountedAnswer);
assert.equal(observed[1].options.characterData, true, "text-node updates must be observed");
assert.deepEqual(formatCalls.map(call => call[0]), ["paragraphs", "steps"]);
observed[1].callback();
assert.deepEqual(formatCalls.map(call => call[0]), ["paragraphs", "steps", "paragraphs", "steps"]);
console.log("PASS: late-mounted Guide answers receive the scoped visitor-formatting observer");
