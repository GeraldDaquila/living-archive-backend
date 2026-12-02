import assert from "node:assert/strict";
import vm from "node:vm";
import { readFileSync } from "node:fs";

const source = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8");
const start = source.indexOf("function normalizeGuideInlineOrderedListItems(");
const end = source.indexOf("\nfunction renderGuideAnswerContent", start);
assert.ok(start >= 0 && end > start, "primary renderer must expose the inline-list normalizer");
const helperSource = source.slice(start, end);
const context = {};
vm.runInNewContext(helperSource + "\nthis.normalize = normalizeGuideInlineOrderedListItems;", context);

const inline = "In practice, a knowledge steward might: 1. Audit a collection to identify gaps. 2. Implement preservation measures. 3. Design access policies.";
assert.equal(
  context.normalize(inline),
  "In practice, a knowledge steward might:\n\n1. Audit a collection to identify gaps.\n2. Implement preservation measures.\n3. Design access policies."
);
assert.equal(context.normalize("A sentence with the number 2.5 stays unchanged."), "A sentence with the number 2.5 stays unchanged.");
assert.equal(context.normalize("A simple paragraph without a numbered list."), "A simple paragraph without a numbered list.");

const rendererStart = source.indexOf("function renderGuideAnswerContent(");
const rendererEnd = source.indexOf("\nfunction escapeHtml", rendererStart);
const renderer = source.slice(rendererStart, rendererEnd);
assert.ok(renderer.indexOf("normalizeGuideInlineOrderedListItems(text)") < renderer.indexOf("marked.parse(text)"),
  "normalize list markers before Markdown parsing");
console.log("PASS: v489.335 primary renderer inline ordered-list behavior");
