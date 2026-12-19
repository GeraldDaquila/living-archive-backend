import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const path = "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js";
const source = readFileSync(path, "utf8");
const start = source.indexOf("/* v489.318 SAFETY EDGE-LOCATION CONTROLLER — original visitor sequence with A-01 ownership guards. */");
const end = source.indexOf(String.fromCharCode(10, 10) + "    return true;", start);
assert.ok(start >= 0 && end > start, "restored original EI controller block must be isolated");
const ei = source.slice(start, end);

for (const id of [
  "archive-safety-yes", "archive-safety-no", "archive-ei-country-yes",
  "archive-ei-country-no", "archive-ei-country-refuse",
  "archive-ei-country-input", "archive-ei-country-go"
]) assert.ok(ei.includes(id), "original EI control missing: " + id);
for (const text of [
  "It looks like you may be in ",
  "I would rather not share",
  "To find a verified local emergency contact, what country are you in?",
  "You do not have to share your country.",
  "Please contact your local emergency service or go to the nearest emergency department now."
]) assert.ok(ei.includes(text), "original EI copy missing: " + text);

assert.match(source, /window\.__LAEI_V489324 = true;/, "the current controller must suppress the obsolete standalone EI controller before it loads");
assert.ok(source.indexOf("window.__LAEI_V489324 = true;") < source.indexOf("function bootGuideWoodyController()"), "legacy EI guard must be established before controller boot");
assert.ok(!ei.includes("laei-"), "re-homed laei-* interface must not replace original UI");
assert.ok(!ei.includes("fetchUSE"), "EI provider architecture must remain unchanged");
assert.ok(ei.includes("service_need: 'general_emergency'"));
assert.ok(ei.includes("safety_state: 'acute'"));
assert.ok(ei.includes("location[isManualCountry ? 'explicit_country' : 'browser_country'] = country;"));
assert.ok(ei.includes("location: location"));
assert.ok(ei.includes("location: {}"));
for (const status of ["SELECTED", "MULTIPLE_EQUIVALENT", "LOCATION_REQUIRED", "LOCATION_REFUSED"]) {
  assert.ok(ei.includes("status === '" + status + "'"), "selection status branch missing: " + status);
}
assert.ok(ei.includes("Array.isArray(selection.primary)"), "equivalent resources must be validated as an array");
assert.ok(ei.includes("Array.isArray(resource)"), "resource entries must be validated as objects");
assert.ok(ei.includes("}, { once: once !== false });"), "manual country submission must support retry after empty input");
assert.ok(ei.includes("}, session, operation, false);"), "manual country Continue must remain bound after an empty submission");
assert.ok(!ei.includes("Verified emergency support"), "frontend must not synthesize a verified-resource label");

assert.match(ei, /window\.setTimeout\(function \(\) \{\s*if \(!ownsEI\(session, operation\)\) return;/);
assert.match(ei, /requestAnimationFrame\(function \(\) \{\s*if \(!ownsEI\(session, operation\)\) return;/);
assert.match(ei, /element\.addEventListener\('click', function \(event\) \{\s*if \(!ownsEI\(session, operation\)\) return;/);
assert.match(ei, /var data = await res\.json\(\);\s*if \(!ownsEI\(session, operation\)\) return;/);
assert.equal((ei.match(/await fetch\('\/wp-json\/living-archive\/emergency\/v1\/resolve'/g) || []).length, 2);
assert.ok((ei.match(/if \(!ownsEI\(session, operation\)\) return;/g) || []).length >= 8);
assert.ok(ei.includes("var safetySession = ensureGuideSafetySession();"));
assert.ok(ei.includes("var promptOperation = beginGuideOperation('emergency-protective-prompt', 'emergency-resolver');"));

const resetStart = source.indexOf("function resetArchiveSearch() {");
const resetEnd = source.indexOf("\nfunction ", resetStart + 10);
const reset = source.slice(resetStart, resetEnd > resetStart ? resetEnd : resetStart + 2500);
assert.ok(reset.indexOf("invalidateGuideConversation();") >= 0, "reset must synchronously invalidate conversation children");

console.log("PASS: original EI visitor sequence retained with A-01 operation ownership guards");
