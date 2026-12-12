import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const controllerPath = "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js";
const source = readFileSync(controllerPath, "utf8");
const start = source.indexOf("async function submitSafetyFollowup()");
const end = source.indexOf("\n/* ================================================================", start);
assert.ok(start >= 0 && end > start, "submitSafetyFollowup() must exist");
const submit = source.slice(start, end);

const postFetchGuard = "if (submissionGeneration !== guideSafetySubmissionGeneration) return;";
const postJsonGuard = "if (submissionGeneration !== guideSafetySubmissionGeneration) return;";
const fetchBoundary = submit.indexOf("await fetchUSE");
const jsonBoundary = submit.indexOf("await res.json()");
assert.ok(fetchBoundary >= 0 && jsonBoundary > fetchBoundary, "expected fetch then JSON parse boundary");

function guardAtBoundary(text, boundary, label) {
  const nextGuard = text.indexOf(postFetchGuard, boundary);
  assert.ok(nextGuard > boundary && nextGuard < text.indexOf("await res.json()", boundary),
    label + " guard must immediately follow fetch await and precede JSON parsing");
}
guardAtBoundary(submit, fetchBoundary, "post-fetch");
const jsonGuardIndex = submit.indexOf(postJsonGuard, jsonBoundary);
assert.ok(jsonGuardIndex > jsonBoundary, "post-JSON guard must follow JSON parsing before response processing");

// Mutation-sensitivity checks: removing either boundary guard must make the
// source contract fail independently. These checks intentionally validate the
// regression's guard-specific contract, not a production runtime outcome.
function assertGuardContract(text) {
  const f = text.indexOf("await fetchUSE");
  const j = text.indexOf("await res.json()");
  assert.ok(f >= 0 && j > f, "fetch/JSON boundaries missing");
  const fGuard = text.indexOf(postFetchGuard, f);
  assert.ok(fGuard > f && fGuard < j, "post-fetch generation fence missing");
  const responseProcessing = text.indexOf("/* Safety follow-ups have their own serialized in-flight guard.", j);
  assert.ok(responseProcessing > j, "response-processing boundary missing");
  const jGuard = text.indexOf(postJsonGuard, j);
  assert.ok(jGuard > j && jGuard < responseProcessing, "post-JSON generation fence missing before response processing");
}
assertGuardContract(submit);
const withoutFetchGuard = submit.replace(postFetchGuard, "");
assert.throws(() => assertGuardContract(withoutFetchGuard), /post-fetch generation fence missing/,
  "mutating away only the post-fetch guard must fail its independent contract");
const withoutJsonGuard = submit.slice(0, jsonGuardIndex) + submit.slice(jsonGuardIndex + postJsonGuard.length);
assert.throws(() => assertGuardContract(withoutJsonGuard), /post-JSON generation fence missing/,
  "mutating away only the post-JSON guard must fail its independent contract");

console.log("PASS: safety submission post-fetch and post-JSON guard mutation sensitivity");
