import assert from "node:assert/strict";
import vm from "node:vm";
import { readFileSync } from "node:fs";

const source = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8");
const start = source.indexOf("/* v489.318 SAFETY EDGE-LOCATION CONTROLLER");
const end = source.indexOf("\n}());", start);
assert.ok(start >= 0 && end > start, "emergency location controller source exists");
const controller = source.slice(start, end + "\n}());".length);

const pendingFetches = [];
let fetchCount = 0;
const timers = [];
const animationFrames = [];
const nodes = new Map();
const responseText = { innerHTML: "" };
const wrap = { innerHTML: "", style: { display: "none", opacity: "1", transition: "" } };
const yesButton = { onclick: null };
const noButton = { onclick: null };
nodes.set("archive-safety-followup", wrap);
nodes.set("archive-response-text", responseText);
const context = {
  guideSafetyGeneration: 0,
  guideSafetyActive: false,
  guideSafetyQuestion: "",
  guideSafetyState: "",
  guideConversationHistory: [{ role: "visitor", content: "help" }],
  document: { getElementById(id) {
    if (nodes.has(id)) return nodes.get(id);
    if (wrap.innerHTML.includes('id="' + id + '"')) {
      if (id === "archive-safety-yes" || id === "archive-ei-country-yes") return yesButton;
      if (id === "archive-safety-no" || id === "archive-ei-country-no") return noButton;
    }
    return null;
  } },
  window: { setTimeout(fn, delay) { timers.push(fn); return timers.length; }, Intl: null },
  navigator: { language: "en" },
  requestAnimationFrame(fn) { animationFrames.push(fn); },
  fetch() { fetchCount++; return new Promise(resolve => { pendingFetches.push(resolve); }); },
  hasAuthoritativeSafetyPayload(data) { return !!data.safety_message; },
  renderSafetyResponse() {},
  escapeHtml(value) { return String(value); },
  console: { warn(){}, info(){}, error(){} }
};
vm.createContext(context);
vm.runInContext(controller, context);

function flushTimers() {
  while (timers.length) timers.shift()();
}
context.renderSafetyResponse({ safety_message: "Support response", safety_question: "Are you safe?", safety_state: "acute" });
flushTimers();
assert.equal(typeof yesButton.onclick, "function", "safety follow-up callback is installed");
const originalSafetyCallback = yesButton.onclick;
yesButton.onclick();
assert.equal(typeof pendingFetches[0], "function", "location lookup started");

context.guideSafetyGeneration += 1; // reset invalidates the pending location request
wrap.innerHTML = "";
wrap.style.display = "none";
pendingFetches[0]({ ok: true, status: 200, json: async () => ({ location: { country: { value: "PH" } } }) });
await Promise.resolve();
await Promise.resolve();
flushTimers();

assert.equal(wrap.innerHTML, "", "late country lookup must not repopulate the reset card");
assert.equal(wrap.style.display, "none", "late country lookup must not reopen safety UI");
assert.equal(yesButton.onclick, originalSafetyCallback, "late country lookup must not replace the original safety callback with a country-confirmation callback");
yesButton.onclick();
assert.equal(fetchCount, 1, "the detached stale safety callback must not launch another lookup after reset");

// Exercise the second network boundary: country confirmation -> verified emergency contact lookup -> reset.
context.renderSafetyResponse({ safety_message: "Support response", safety_question: "Are you safe?", safety_state: "acute" });
flushTimers();
yesButton.onclick();
assert.equal(fetchCount, 2, "country lookup starts after the safety follow-up");
pendingFetches[1]({ ok: true, status: 200, json: async () => ({ location: { country: { value: "PH" } } }) });
await Promise.resolve();
await Promise.resolve();
flushTimers();
assert.equal(typeof yesButton.onclick, "function", "country confirmation callback is installed");
yesButton.onclick();
assert.equal(fetchCount, 3, "verified emergency contact resolution starts after country confirmation");
context.guideSafetyGeneration += 1; // reset invalidates the in-flight verified-contact response
wrap.innerHTML = "";
wrap.style.display = "none";
pendingFetches[2]({ ok: true, status: 200, json: async () => ({ selection: { primary: { number: "911", display_name: "Emergency Support" } }, presentation: { supporting_text: "Call now" } }) });
await Promise.resolve();
await Promise.resolve();
flushTimers();
assert.equal(wrap.innerHTML, "", "late verified-contact response must not repopulate reset card");
assert.equal(wrap.style.display, "none", "late verified-contact response must not reopen safety UI");
// Verify a fade callback queued before reset cannot mutate the reset card afterward.
context.renderSafetyResponse({ safety_message: "Support response", safety_question: "Are you safe?", safety_state: "acute" });
flushTimers(); // delayed safety prompt is installed, with its fade queued separately
assert.ok(animationFrames.length > 0, "safety card fade queues an animation-frame callback");
context.guideSafetyGeneration += 1;
wrap.innerHTML = "";
wrap.style.display = "none";
wrap.style.opacity = "0";
while (animationFrames.length) animationFrames.shift()();
assert.equal(wrap.style.opacity, "0", "stale animation-frame fade must not change reset card opacity");
console.log("PASS: location lookup, verified emergency-contact lookup, and queued safety fade remain inert after reset");
