import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const path = "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js";
const source = readFileSync(path, "utf8");

assert.match(source, /USE_FRONTEND_BUILD\s*=\s*'v489\.335-inline-ordered-list-normalization'/);
assert.match(source, /response\.clone\(\)\.json\(\)/, "must inspect a clone and preserve the caller's response body");
assert.match(source, /error\.failureKind\s*=\s*'application_contract'/);
assert.match(source, /error\.retryable\s*=\s*false/);
assert.match(source, /data\.visitor_acceptance_contract/);
assert.match(source, /function validateGuideApplicationPayload\(/);
assert.match(source, /function hasAuthoritativeSafetyPayload\(/);
assert.match(source, /function invalidateGuideConversation\(/, "reset must revoke the authoritative parent generation");
assert.match(source, /function beginGuideOperation\(/);
assert.match(source, /function ownsGuideOperation\(/);
assert.match(source, /function releaseGuideOperation\(/);
assert.match(source, /beginGuideConversation\(\);/, "each new main inquiry must establish a fresh parent generation");
assert.match(source, /ownsGuideOperation\(mainOperation\)/, "main response publication and cleanup must require operation ownership");
const mainSubmitStart = source.indexOf("async function useGuideSubmit(event)");
const mainSubmitEnd = source.indexOf("function installGuideSubmitController", mainSubmitStart);
const mainSubmitBlock = source.slice(mainSubmitStart, mainSubmitEnd);
assert.ok(mainSubmitBlock.indexOf("try {") < mainSubmitBlock.indexOf("await new Promise(function (resolve)"),
  "the initial animation-frame wait must be inside the operation's try/finally boundary");
assert.doesNotMatch(source, /var submitInFlight = false/, "the closure-local submit latch must not remain an independent owner");
assert.match(source, /if \(ownsGuideOperation\(guideOperationSlots\['main-submit'\]\)\) return;/,
  "main submission must remain serialized by the authoritative operation slot");
assert.match(source, /var ordinaryOperation = beginGuideOperation\('ordinary-followup', 'ordinary-followup'\)/);
assert.match(source, /var safetySession = guideSafetySessionOperation/);
assert.match(source, /var safetyOperation = beginGuideOperation\('safety-followup', 'safety-followup'\)/);
assert.match(source, /function ensureGuideSafetySession\(/);
assert.match(source, /guideSafetySessionOperation = beginGuideOperation\('safety-session', 'safety-session'\)/);
assert.match(source, /ownsGuideOperation\(focusSession\)/, "deferred safety input focus must be session-owned");
assert.match(source, /if \(!ownsGuideOperation\(session\)\) return;/, "emergency location callbacks must fail closed after reset");
assert.match(source, /beginGuideOperation\('emergency-protective-prompt', 'emergency-resolver'\)/);
assert.match(source, /beginGuideOperation\('emergency-location-inference', 'emergency-resolver'\)/);
const eiStart = source.indexOf("/* v489.318 SAFETY EDGE-LOCATION CONTROLLER — original visitor sequence with A-01 ownership guards. */");
const eiEnd = source.indexOf(String.fromCharCode(10, 10) + "    return true;", eiStart);
assert.ok(eiStart >= 0 && eiEnd > eiStart, "original EI controller must remain an isolated, reviewable block");
const eiSource = source.slice(eiStart, eiEnd);
assert.match(source, /window\.__LAEI_V489324 = true;/, "A-01 must suppress the obsolete standalone EI controller before it can race the original flow");
assert.doesNotMatch(eiSource, /laei-safe|laei-stage-shell/,
  "A-01 must retain the original EI visitor sequence without re-homing its UI");
assert.match(eiSource, /function ownsEI\(session, operation\)/);
assert.match(eiSource, /beginGuideOperation\('emergency-resource-resolution', 'emergency-resolver'\)/);
assert.match(eiSource, /beginGuideOperation\('emergency-location-inference', 'emergency-resolver'\)/);
assert.ok(eiSource.includes("await fetch('/wp-json/living-archive/emergency/v1/resolve'"));
assert.ok(eiSource.includes("if (!ownsEI(session, operation)) return;"));
assert.doesNotMatch(eiSource, /fetchUSE|safety_conversation/,
  "EI resolver/provider architecture must remain the original WordPress flow");
assert.ok(eiSource.includes("archive-ei-country-yes") && eiSource.includes("archive-safety-yes"),
  "original country-confirmation and immediate-safety controls must remain active");
assert.doesNotMatch(source, /guideOrdinaryFollowupInFlight|guideSafetySubmissionInFlight/, "legacy follow-up booleans must not remain independent authorities");
assert.match(source, /if \(ownsGuideOperation\(safetyOperation\)\) \{\s*button\.disabled = false;/,
  "safety child cleanup must still run when a terminal response has already released its parent session");
assert.match(source, /function resetGuideConversationHistory\(\)[\s\S]*?guideSafetyActive = false;[\s\S]*?guideSafetyLocationRequired = false;/,
  "reset must clear safety-lane state so a new main inquiry can be admitted");
assert.match(source, /if \(safetySubmitBtn\) \{\s*safetySubmitBtn\.disabled = false;[\s\S]*?safetySubmitLabel\.textContent = 'Send';/,
  "reset must restore the safety submission control after revoking its operation");
assert.match(source, /if \(buttonLabel\) buttonLabel\.textContent = 'Sending…';/);
assert.match(source, /if \(buttonLabel\) buttonLabel\.textContent = 'Send';/);
assert.match(source, /RELATIONAL_HANDOFF/);
assert.match(source, /GuideApplicationContractError/);
assert.match(source, /GuideTransportError/);
assert.match(source, /The Guide could not provide an answer that met its response standards/);
assert.match(source, /The Guide is temporarily unavailable/);
assert.doesNotMatch(source, /guidePayloadHasRejectedAnswerState/, "old duplicated semantic validator must stay removed");
assert.doesNotMatch(source, /data\.ok === false \|\| data\.failure_kind === 'application_contract' \|\| data\.retryable === false/, 'retryable:false is transport policy, not application rejection');
assert.match(source, /applicationPayload\.ok === false \|\|\s*applicationPayload\.failure_kind === 'application_contract'/, 'fetch gate must accept successful non-retryable recovery payloads');
assert.match(source, /data\.ok === false \|\| data\.failure_kind === 'application_contract'/, 'payload gate must use the same explicit failure semantics');

const start = source.indexOf("async function fetchUSE(payload, requestLabel)");
const end = source.indexOf("\n/* ================================================================", start + 1);
assert.ok(start >= 0 && end > start, "fetchUSE must remain a bounded, inspectable function");
const fetchUse = source.slice(start, end);
const transportCatch = fetchUse.indexOf("} catch (transportError) {");
const applicationReject = fetchUse.indexOf("applicationPayload.failure_kind === 'application_contract'");
const retryStatus = fetchUse.indexOf("useTransportRetryableStatus(response.status)");
assert.ok(transportCatch > 0 && applicationReject > transportCatch,
  "application rejection must be handled outside the transport-only catch");
assert.ok(retryStatus > applicationReject,
  "application rejection must be classified before retryable HTTP status handling");
assert.match(fetchUse, /throw createGuideApplicationContractError\(/,
  "typed application rejection must terminate the request rather than fall through to failover");

console.log("PASS: v489.335 visitor acceptance source contract");

const markup = readFileSync("wordpress/guide/woody-snippet-76926-universal.html", "utf8");
const exemplar = readFileSync("tests/fixtures/feedback_loop_distinction_gold_star.md", "utf8").toLowerCase();

assert.match(source, /function startGuideLoadingInterlude\(responseText, operation\)/);
assert.match(source, /function stopGuideLoadingInterlude\(responseText, operation\)/);
assert.match(source, /GUIDE_LOADING_INTERLUDE_MESSAGES/);
assert.match(source, /prefers-reduced-motion: reduce/);
assert.match(source, /startGuideLoadingInterlude\(responseText, mainOperation\);/);
assert.match(source, /stopGuideLoadingInterlude\(responseText\);/);
assert.match(source, /function showGuideLoadingInterludeMessage\(index, operation\)/);
assert.match(source, /guideLoadingInterludeOperation !== operation/);
assert.match(source, /stopGuideLoadingInterlude\(responseText, mainOperation\)/,
  "main cleanup must stop only the loading interlude owned by its operation");
assert.match(markup, /guide-controller-v489\.335\.js\?ver=489337/);
assert.doesNotMatch(markup, /guide-controller-v489\.329\.js/);
assert.doesNotMatch(markup, /Guide waiting interlude: quality-first latency communication/);

for (const required of [
  "reinforcing loop",
  "amplifies the initial movement",
  "success → more opportunity → more success",
  "power → more influence → more power",
  "balancing loop",
  "rising cost → reduced demand → stabilization",
  "stress → withdrawal → temporary relief",
  "repeated observations over time",
  "direction and timing",
  "causal direction",
  "does not establish",
  "direct archive evidence",
  "conceptual sequences, not reported longitudinal studies"
]) {
  assert.ok(exemplar.includes(required), `feedback-loop exemplar missing: ${required}`);
}

console.log("PASS: feedback-loop distinction and request-owned loading interlude contract");

const resetStart = source.indexOf("function resetArchiveSearch()");
const resetEnd = source.indexOf("\nfunction ", resetStart + 10);
const resetBlock = source.slice(resetStart, resetEnd > resetStart ? resetEnd : undefined);
assert.doesNotMatch(source, /guideRequestSequence|guideActiveRequestToken/, "operation identity must be the sole main-request authority");
assert.match(resetBlock, /stopGuideLoadingInterlude\(/);
assert.match(resetBlock, /invalidateGuideConversation\(\)/, "reset must synchronously invalidate the parent before clearing UI");
assert.ok(resetBlock.indexOf("invalidateGuideConversation()") < resetBlock.indexOf("resetGuideConversationHistory()"),
  "conversation invalidation must precede history and UI reset");
const historyResetStart = source.indexOf("function resetGuideConversationHistory()");
const historyResetEnd = source.indexOf("\nfunction ", historyResetStart + 10);
const historyResetBlock = source.slice(historyResetStart, historyResetEnd > historyResetStart ? historyResetEnd : undefined);
assert.match(historyResetBlock, /guideSafetyActive = false/);
assert.match(historyResetBlock, /guideSafetyLocationRequired = false/);
assert.match(historyResetBlock, /guideSafetyCountry = ''/);
assert.match(historyResetBlock, /guideSafetyLocationRefused = false/);
assert.match(source, /beginGuideConversation\(\);\s*stopGuideLoadingInterlude\(responseText\)/,
  "a new inquiry must retire the previous request's loading interlude before starting its own");
assert.match(source, /removeAttribute\('aria-busy'\)/);

assert.match(source, /interlude\.hidden = false/);
assert.match(source, /interlude\.hidden = true/);
assert.match(markup, /archive-waiting-interlude[^>]*hidden/);
assert.match(markup, /\.archive-waiting-interlude\[hidden\]\s*\{\s*display:\s*none\s*!important/);

assert.match(source, /Some questions are clearer when they are not hurried/);
assert.match(source, /A useful answer sometimes begins by resisting the first conclusion/);
assert.match(source, /}, 2800\)/);
assert.match(source, /document\.createElement\('div'\)/);
assert.match(source, /responseText\.parentNode\.insertBefore\(interlude, responseText\.nextSibling\)/);
assert.match(source, /never degrade silently to a static one-line fallback/);
// The current production interlude completes its fade transition after 540ms.\nassert.match(source, /}, 540\)/);
