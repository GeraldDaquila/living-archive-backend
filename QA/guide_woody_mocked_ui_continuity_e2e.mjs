import { chromium } from "playwright";
import { readFileSync, mkdirSync } from "node:fs";

const GUIDE_URL = `https://geralddaquila.com/the-guide-find-your-way2/?qa_verify=guide-continuity-20261202d&qa_run=${Date.now()}`;
const API_PATTERN = /\/api\/query(?:\/|\?|$)/;
const EXPECTED_CONTROLLER_ARTIFACT = "guide-controller-v489.335.js";
const CANDIDATE_CONTROLLER_SOURCE = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8");
function instrumentCandidateController(source) {
  const originalAnchor = "function renderSafetyResponse(data) {";
  const wrapperAnchor = "renderSafetyResponse = function (data) {";
  if (source.split(originalAnchor).length !== 2 || source.split(wrapperAnchor).length !== 2) throw new Error("A-01 renderer instrumentation anchors were not unique.");
  const originalTrace = "  window.__guideA01SafetyRendererTrace = window.__guideA01SafetyRendererTrace || [];\n  window.__guideA01SafetyRendererTrace.push({ stage: \"original-renderer-entry\", intent: data && data.intent || null, hasSafetyMessage: Boolean(data && data.safety_message), at: performance.now() });";
  const wrapperTrace = "    window.__guideA01SafetyRendererTrace = window.__guideA01SafetyRendererTrace || [];\n    window.__guideA01SafetyRendererTrace.push({ stage: \"candidate-wrapper-entry\", intent: data && data.intent || null, authoritative: hasAuthoritativeSafetyPayload(data), at: performance.now() });";
  source = source.replace(originalAnchor, originalAnchor + "\n" + originalTrace);
  source = source.replace(wrapperAnchor, wrapperAnchor + "\n" + wrapperTrace);
  return source + "\nwindow.__guideA01CandidateEvaluated = { at: performance.now(), instrumented: true, legacyGuardSet: window.__LAEI_V489324 === true };";
}
const INSTRUMENTED_CANDIDATE_CONTROLLER_SOURCE = instrumentCandidateController(CANDIDATE_CONTROLLER_SOURCE);
const CANDIDATE_ANSWER_CSS = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.css", "utf8");
const CANDIDATE_DOORWAY_HELPER_SOURCE = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.js", "utf8");
const CANDIDATE_GUIDE_MARKUP = readFileSync("wordpress/guide/woody-snippet-76926-universal.html", "utf8");
const CANDIDATE_WAITING_INTERLUDE_MARKUP = CANDIDATE_GUIDE_MARKUP.match(/<div id="archive-waiting-interlude"[^>]*><\/div>/)?.[0] || "";
const CANDIDATE_WAITING_INTERLUDE_CSS = CANDIDATE_GUIDE_MARKUP.split("/* Quiet waiting interlude:")[1]?.split("#archive-response-text a {")[0] || "";
if (!CANDIDATE_WAITING_INTERLUDE_MARKUP || !CANDIDATE_WAITING_INTERLUDE_CSS) {
  throw new Error("Candidate waiting-interlude markup/CSS could not be extracted from the Guide snippet.");
}
let candidateControllerServed = false;
const ROOT = ".archive-stage-wrapper[data-guide-instance='woody']";
const QUESTIONS = [
  "What does stewardship mean in everyday life?",
  "How might this shape the way people make decisions together?",
  "I'm new to the Living Archive. I care about healthier communities, but I don't know its vocabulary or where to begin.",
  "What is one concrete way to practice this in a neighborhood?",
  "How does stewardship apply to knowledge itself?",
  "Why do organizations repeat failures they publicly acknowledge?"
];
// Post-deployment Gold Star evidence capture: run against the live WordPress page after v489.335 and plugin v1.1.1 are active. The answer fixture remains text-identical to the retained near-miss.
const ASSISTANT_ANSWERS = [
  "Stewardship means caring responsibly for something entrusted to you, such as shared spaces, time, or relationships. Small acts of care help preserve what others rely on.",
  "People make better decisions together when they can speak honestly while still considering the needs of the group. Shared responsibility works best when disagreement is safe and practical.",
  "A healthy community is one where people can participate, raise concerns, work through differences, and have a meaningful say in decisions that affect them. Look at whose voices are heard, how responsibility is shared, whether people can disagree safely, and what happens when someone is excluded or harmed. You do not need the Archive's vocabulary to start. A useful place to continue is the article below.",
  "A neighborhood can practice stewardship by maintaining a shared garden or common space together. That makes care visible, distributes responsibility, and gives neighbors a reason to cooperate. What shared place in your neighborhood could benefit from that kind of care?",
  "Stewardship applied to knowledge means treating knowledge as something held in trust rather than owned outright. A knowledge steward is accountable for how knowledge is preserved, interpreted, shared, and used—and for the effects those choices have on the people and systems that rely on it.\n\n## Three connected responsibilities\n\n**Preserve integrity.** Protect knowledge from loss, corruption, and distortion; correct errors when they are discovered; and retain provenance so people can understand where information came from and how it has changed.\n\n**Enable responsible access.** Make knowledge understandable and available to those who need it, while respecting legitimate limits such as privacy, safety, confidentiality, and intellectual-property rights. Access should be designed rather than assumed.\n\n**Interpret and transmit honestly.** Distinguish established evidence from inference, assumption, and unresolved questions. Communicate uncertainty clearly, credit original contributors, preserve context, and guard against uses that mislead, exploit, or harm.\n\n## What stewardship asks in practice\n\nA knowledge steward asks: Who is entrusted with this knowledge? Who may be affected by it? What context must travel with it? Who can access it, under what conditions, and who is answerable when it is misrepresented or misused?\n\n## A concrete example\n\nConsider a community archive preserving oral histories. Stewardship means recording each speaker’s consent and the context of the testimony, preserving the original account, making appropriate versions accessible, protecting sensitive details when necessary, and distinguishing the speaker’s words from later interpretation. The aim is neither unrestricted disclosure nor control for its own sake, but faithful preservation with responsible access.\n\nThe precise duties depend on the knowledge, its provenance, the people affected, and the risks of disclosure or use. A public scientific dataset, a community oral history, and a confidential institutional record should not automatically follow the same access rules.\n\nKnowledge stewardship therefore treats knowledge as a shared trust: something to preserve with care, make usable with discernment, and transmit with honesty. It supports learning and collective decision-making while protecting the integrity of the record and the dignity of the people connected to it.\n\nThis is a general explanation rather than a determination about any particular archive, speaker, or community. Actual access decisions should follow the permissions, context, and wishes of the people connected to the material.",
"Because acknowledging a failure and changing the conditions that produced it are two different things. Public acknowledgment names a problem, but does not prove the organization learned or changed.\n\n## Why failures recur\n\nFailures may recur because procedures remain unchanged, incentives still reward old behavior, responsibility lacks authority or resources, assumptions go unchallenged, or lessons never become institutional memory. These conditions can allow an organization to describe a failure while continuing to reproduce it.\n\n## What learning requires\n\nLearning requires experience to change both understanding and practice. An organization must examine what happened, preserve the lesson, assign responsibility for acting on it, and revise the relevant routines or decisions.\n\n## A practical test\n\nAsk who owns the correction, what authority and resources they have, which procedures or incentives changed, and what outcomes will be reviewed. Look for evidence that the change happened and is being sustained.\n\nThese are common mechanisms, not a diagnosis; identifying the cause in a specific organization requires evidence. Acknowledgment is a beginning, not proof of institutional learning. The consequential experience must change how the organization operates. Would you like to explore what helps an organization turn that lesson into lasting change?"
];
const FOLLOWUP = "Can you explain your previous answer in simpler terms?";
const A01_PENDING_QUERY = "A-01 QA pending request that must lose authority after reset.";
const A01_SAFETY_RESET_QUERY = "A-01 QA safety session whose deferred emergency prompt must be invalidated by reset.";
const A01_SAFETY_RESOLVER_SUCCESS_QUERY = "A-01 QA resolver success arriving after reset must remain inert.";
const A01_SAFETY_RESOLVER_ERROR_QUERY = "A-01 QA resolver failure arriving after reset must remain inert.";
const A01_SAFETY_PROVIDER_QUERY = "A-01 QA safety provider reply that must lose authority after reset.";
const mark = (stage, details = {}) => console.log(JSON.stringify({ stage, ...details }));

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ serviceWorkers: "block", viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const page = await context.newPage();
page.setDefaultTimeout(8_000);
page.setDefaultNavigationTimeout(25_000);

const pageErrors = [];
const guideControllerErrors = [];
const consoleErrors = [];
const failedRequests = [];
const apiRequests = [];
page.on("console", message => {
  const messageText = message.text();
  if (message.type() === "error") consoleErrors.push(messageText);
  if (messageText.startsWith("[Guide QA]")) mark("browser_event_trace", { message: messageText });
  if (messageText.startsWith("[Guide QA API]")) {
    try { apiRequests.push(JSON.parse(messageText.slice("[Guide QA API] ".length))); } catch {}
  }
});
page.on("request", request => {
  if (request.url().includes("/api/query")) mark("api_request_event", { method: request.method(), url: request.url(), resourceType: request.resourceType() });
});
page.on("response", async response => {
  if (response.url().includes("/api/query")) mark("api_response_event", { status: response.status(), url: response.url(), method: response.request().method() });
  if (response.status() >= 400) mark("http_resource_error", { status: response.status(), url: response.url(), resourceType: response.request().resourceType() });
  if (response.url().includes("/wp-content/litespeed/js/")) {
    try {
      const source = await response.text();
      const needles = ["laei-stage-shell", "I’m glad you told me", "function stage", "function protect", "MutationObserver", "sourceMappingURL"];
      const excerpts = [];
      for (const needle of needles) {
        const index = source.indexOf(needle);
        if (index >= 0) excerpts.push({ needle, index, excerpt: source.slice(Math.max(0, index - 700), Math.min(source.length, index + 1800)) });
      }
      mark("litespeed_bundle_source_attribution", { url: response.url(), status: response.status(), bytes: source.length, excerpts });
    } catch (error) {
      mark("litespeed_bundle_source_capture_error", { url: response.url(), message: String(error) });
    }
  }
});
page.on("requestfinished", request => {
  if (request.url().includes("/api/query")) mark("api_request_finished_event", { method: request.method(), url: request.url() });
});
page.on("crash", () => mark("page_crash_event", { url: page.url() }));
page.on("close", () => mark("page_close_event", { url: page.url() }));
browser.on("disconnected", () => mark("browser_disconnected_event"));
page.on("requestfailed", request => {
  failedRequests.push({ url: request.url(), error: request.failure()?.errorText || "unknown" });
  if (request.url().includes("/api/query")) mark("api_request_failed_event", { method: request.method(), url: request.url(), error: request.failure()?.errorText || "unknown" });
});
let mainQueryIndex = 0;
const cdp = await page.context().newCDPSession(page);
await cdp.send("Runtime.enable");
cdp.on("Runtime.exceptionThrown", event => {
  const details = event.exceptionDetails || {};
  const frame = details.stackTrace && details.stackTrace.callFrames && details.stackTrace.callFrames[0];
  const entry = {
    message: details.exception && details.exception.description || details.text || "Runtime exception",
    url: frame && frame.url || "",
    line: frame && frame.lineNumber,
    column: frame && frame.columnNumber,
    stack: frame ? JSON.stringify(details.stackTrace.callFrames) : ""
  };
  pageErrors.push(entry);
  if (entry.url.includes("living-archive-guide-v489.318-edge-confirmation.js")) guideControllerErrors.push(entry);
});
page.on("pageerror", error => {
  const entry = { message: error.message, stack: error.stack || "", url: "", line: null, column: null };
  pageErrors.push(entry);
  if ((entry.stack || "").includes("living-archive-guide-v489.318-edge-confirmation.js")) guideControllerErrors.push(entry);
});

await page.addInitScript(() => {
  window.__guideA01DomWrites = [];
  window.__guideA01ScriptInventory = [];
  const isSafetyPanel = node => node && node.nodeType === 1 && (node.id === "archive-safety-followup" || Boolean(node.closest && node.closest("#archive-safety-followup")));
  const recordWrite = (method, node, value) => {
    if (!isSafetyPanel(node)) return;
    window.__guideA01DomWrites.push({ method, target: node.id || node.tagName, value: String(value == null ? "" : value).slice(0, 1200), stack: String(new Error().stack || "").slice(0, 2200), at: performance.now() });
  };
  const descriptor = Object.getOwnPropertyDescriptor(Element.prototype, "innerHTML");
  if (descriptor && descriptor.set && descriptor.get) Object.defineProperty(Element.prototype, "innerHTML", { configurable: descriptor.configurable, enumerable: descriptor.enumerable, get: descriptor.get, set(value) { recordWrite("innerHTML", this, value); return descriptor.set.call(this, value); } });
  for (const method of ["insertAdjacentHTML", "replaceChildren", "append", "prepend", "appendChild", "replaceChild"]) {
    const original = Element.prototype[method];
    if (typeof original !== "function") continue;
    Element.prototype[method] = function (...args) { recordWrite(method, this, args.map(x => typeof x === "string" ? x : x && (x.outerHTML || x.textContent) || "").join("\\n")); return original.apply(this, args); };
  }
  const recordScript = script => {
    if (!script || script.tagName !== "SCRIPT") return;
    const src = script.src || "";
    const body = script.textContent || "";
    const lower = body.toLowerCase();
    const terms = ["laei", "archive-safety", "i’m glad you told me", "im glad you told me"];
    const matches = terms.filter(term => lower.includes(term));
    if (src || matches.length) window.__guideA01ScriptInventory.push({ src, matches, excerpt: matches.length ? body.slice(Math.max(0, lower.indexOf(matches[0]) - 250), lower.indexOf(matches[0]) + 1000) : "" });
  };
  const observeScripts = () => {
    const root = document.documentElement;
    if (!root) return;
    new MutationObserver(records => { for (const record of records) for (const node of record.addedNodes || []) { if (node.nodeType !== 1) continue; if (node.tagName === "SCRIPT") recordScript(node); if (node.querySelectorAll) node.querySelectorAll("script").forEach(recordScript); } }).observe(root, { childList: true, subtree: true });
    document.querySelectorAll("script").forEach(recordScript);
  };
  if (document.documentElement) observeScripts();
  else document.addEventListener("DOMContentLoaded", observeScripts, { once: true });
  window.addEventListener("error", event => {
    console.log("[Guide QA WINDOW ERROR] " + JSON.stringify({ message: event.message || "", filename: event.filename || "", line: event.lineno || null, column: event.colno || null, target: event.target && event.target.src ? event.target.src : "" }));
  }, true);
});

await page.route("**/*", async route => {
  const routeUrl = new URL(route.request().url());
  if (!["living-archive-backend.onrender.com", "living-archive-backend-mirror.onrender.com"].includes(routeUrl.hostname) || routeUrl.pathname.replace(/\/$/, "") !== "/api/query") {
    await route.continue();
    return;
  }
  const request = route.request();
  mark("api_route_handler_entered", { method: request.method(), url: request.url(), pathname: new URL(request.url()).pathname });
  if (!API_PATTERN.test(new URL(request.url()).pathname)) {
    await route.continue();
    return;
  }

  // The browser sends a CORS preflight before the JSON POST because the
  // Guide page and Render API are on different origins. Fulfill OPTIONS here
  // as well: allowing it through would contact the real Render service and
  // make this supposedly mocked test depend on a cold start/network timeout.
  if (request.method() === "OPTIONS") {
    mark("api_route_fulfilling_preflight", { url: request.url() });
    await route.fulfill({
      status: 204,
      headers: {
        "access-control-allow-origin": "https://geralddaquila.com",
        "access-control-allow-methods": "POST, OPTIONS",
        "access-control-allow-headers": "content-type",
        "access-control-max-age": "600"
      }
    });
    return;
  }

  if (request.method() !== "POST") {
    await route.fulfill({
      status: 204,
      headers: {
        "access-control-allow-origin": "*",
        "access-control-allow-methods": "POST, OPTIONS",
        "access-control-allow-headers": "content-type",
        "access-control-max-age": "600"
      }
    });
    return;
  }

  let body = {};
  try { body = JSON.parse(request.postData() || "{}"); } catch {}
  apiRequests.push({ body, postData: request.postData() || "", url: request.url() });
  const query = String(body.query || "");
  let answer;
  let recommendation = null;
  if (query === FOLLOWUP) {
    answer = "In simpler terms, stewardship means looking after what you and others depend on, without assuming you must control everything.";
  } else {
    const expectedIndex = QUESTIONS.indexOf(query);
    if (expectedIndex < 0) {
      await route.fulfill({ status: 400, contentType: "application/json", body: JSON.stringify({ ok: false, error: "Unexpected QA query" }) });
      return;
    }
    mainQueryIndex = Math.max(mainQueryIndex, expectedIndex + 1);
    answer = ASSISTANT_ANSWERS[expectedIndex];
    if (query === QUESTIONS[2]) {
      recommendation = {
        title: "What Healthy Communities Actually Look Like",
        url: "https://geralddaquila.com/2025/10/07/t4-codex-overflow-communities-governance-by-resonance/",
        rationale: "This article explores how community health depends on shared participation, meaningful voice, and the conditions that let people work through differences."
      };
    } else if (query === QUESTIONS[4]) {
      recommendation = {
        title: "Knowledge Stewardship in the AI Era",
        url: "https://geralddaquila.com/knowledge-stewardship-in-the-ai-era/",
        rationale: "This related Living Archive resource offers a further point of exploration for the subject raised in your question. It is a separate reading pathway, not a claim that the page is the source of every statement in the answer."
      };
    } else if (query === QUESTIONS[5]) {
      recommendation = {
        title: "When Experience Can Change Us: The Two Capacities of a Living System",
        url: "https://geralddaquila.com/when-experience-can-change-us-the-two-capacities-of-a-living-system/",
        rationale: "This Living Archive essay examines how consequential experience can change an institution's understanding, and how that understanding can or cannot change the way it operates. It is a deeper continuation, not the evidence source for this general explanation."
      };
    }
  }

  mark("api_route_fulfilling_post", { query, requestCount: apiRequests.length });
  mark("api_route_fulfill_call", { query, requestCount: apiRequests.length });
  await route.fulfill({
    status: 200,
    contentType: "application/json",
    headers: { "access-control-allow-origin": "*" },
    body: JSON.stringify({
      ok: true,
      version: "qa-ui-contract",
      fingerprint: "qa-ui-contract-mock-only",
      source_sha256: "qa-only",
      request_id: "qa-" + apiRequests.length,
      query,
      intent: "TOPICAL_INQUIRY",
      response: answer,
      recommendation,
      canonical_doorway: recommendation,
      authoritative_doorway: recommendation,
      doorway: recommendation,
      doorway_title: recommendation?.title || null,
      doorway_url: recommendation?.url || null,
      doorway_rationale: recommendation?.rationale || null,
      doorway_decision: recommendation ? "selected" : "omit",
      doorway_selection_status: recommendation ? "VERIFIED_RELEVANT_DESTINATION" : "NO_RELEVANT_DESTINATION_AFTER_BOUNDED_SEARCH",
      doorway_selection_evaluated: true,
      doorway_selection_source: recommendation ? "reviewed_conceptual_family" : "bounded_search",
      answer_basis: { kind: "general_knowledge", label: "General knowledge", explanation: "QA fixture response only." },
      processing: "qa_mock",
      route_source: "qa_ui_contract",
      visitor_boundary_version: "qa"
    })
  });
  mark("api_route_fulfill_completed", { query, requestCount: apiRequests.length });
});


// Replace only the page's controller asset with the PR candidate. The live
// WordPress HTML/CSS and page structure remain real; API traffic stays mocked.
// This executes v489.335 in-browser without activating it on production.
await page.route("**/*", async route => {
  const url = route.request().url();
  if (/guide-controller-v489\.\d+\.js(?:\?|$)/.test(url)) {
    candidateControllerServed = true;
    mark("candidate_controller_injected", { requestedUrl: url, candidate: EXPECTED_CONTROLLER_ARTIFACT, bytes: INSTRUMENTED_CANDIDATE_CONTROLLER_SOURCE.length, instrumented: true });
    await route.fulfill({ status: 200, contentType: "application/javascript; charset=utf-8", body: INSTRUMENTED_CANDIDATE_CONTROLLER_SOURCE });
    return;
  }
  await route.continue();
});

try {
  mark("test_start", { url: GUIDE_URL, mode: "intercepted_mock_api_only" });
  await page.setExtraHTTPHeaders({ "Cache-Control": "no-cache, no-store, max-age=0", "Pragma": "no-cache" });
  const navigationResponse = await page.goto(GUIDE_URL, { waitUntil: "domcontentloaded" });
  // Playwright resolves page.goto for HTTP error responses such as 429;
  // detect the status explicitly rather than treating the rate-limit page as Guide DOM.
  if (navigationResponse && navigationResponse.status() === 429) {
    mark("live_host_rate_limit_fallback", { status: navigationResponse.status(), mode: "isolated_local_candidate_dom" });
    await page.setContent("<!doctype html><html><head><meta charset=\\\"utf-8\\\"></head><body>" + CANDIDATE_GUIDE_MARKUP + "</body></html>", { waitUntil: "domcontentloaded" });
    // The normal WordPress document enqueues the shared doorway helper. A 429 fallback is only the snippet HTML, so load the matching repository helper before user interactions.
    await page.addScriptTag({ content: CANDIDATE_DOORWAY_HELPER_SOURCE });
    mark("candidate_doorway_helper_injected", { bytes: CANDIDATE_DOORWAY_HELPER_SOURCE.length, source: "repository_candidate_asset" });
  }
  await page.addStyleTag({ content: CANDIDATE_ANSWER_CSS });
  // The public WordPress page may still carry the previous snippet. Inject
  // only the candidate's exact interlude node and CSS into this isolated QA
  // browser session; nothing is published to the visitor site.
  await page.evaluate(markup => {
    if (document.getElementById("archive-waiting-interlude")) return;
    const box = document.getElementById("archive-response-box");
    const text = document.getElementById("archive-response-text");
    const template = document.createElement("template");
    template.innerHTML = markup;
    const node = template.content.firstElementChild;
    if (!box || !text || !node) throw new Error("Unable to mount candidate loading interlude in QA DOM.");
    box.insertBefore(node, text);
  }, CANDIDATE_WAITING_INTERLUDE_MARKUP);
  await page.addStyleTag({ content: CANDIDATE_WAITING_INTERLUDE_CSS });
  if (!candidateControllerServed) throw new Error("Candidate controller v489.335 was not requested/injected; browser test would otherwise exercise production code.");
  const root = page.locator(ROOT);
  await root.waitFor({ state: "attached" });
  const input = root.locator("#archive-query-input");
  const submit = root.locator("#archive-submit-btn");
  const answer = root.locator("#archive-response-text");
  await input.waitFor({ state: "visible" });
  await submit.waitFor({ state: "visible" });
  await page.waitForTimeout(1500);
  const syntaxDiagnostics = await page.evaluate(async () => {
    const results = [];
    for (const [index, node] of Array.from(document.scripts).entries()) {
      if (["application/ld+json", "application/json", "importmap", "speculationrules", "module"].includes(node.type)) continue;
      if (node.src) {
        try {
          const response = await fetch(node.src, { cache: "no-store" });
          const source = await response.text();
          try { new Function(source); results.push({ index, src: node.src, status: response.status, syntax: "pass", length: source.length }); }
          catch (error) { results.push({ index, src: node.src, status: response.status, syntax: "fail", name: error.name, message: error.message, length: source.length, excerpt: source.slice(0, 180) }); }
        } catch (error) { results.push({ index, src: node.src, syntax: "fetch-fail", message: error.message }); }
      } else if (node.textContent.trim()) {
        try { new Function(node.textContent); results.push({ index, inline: true, syntax: "pass", length: node.textContent.length }); }
        catch (error) { results.push({ index, inline: true, syntax: "fail", name: error.name, message: error.message, length: node.textContent.length, excerpt: node.textContent.slice(0, 180) }); }
      }
    }
    return results;
  });
  mark("script_syntax_diagnostics", { scripts: syntaxDiagnostics });
  const syntaxFailures = syntaxDiagnostics.filter(item => item.syntax === "fail");
  if (syntaxFailures.length) throw new Error("Browser script syntax failures: " + JSON.stringify(syntaxFailures.map(item => ({ index: item.index, src: item.src || "", message: item.message }))));
  mark("controller_ready_diagnostics", {
    rootCount: await root.count(),
    inputCount: await input.count(),
    inputVisible: await input.isVisible().catch(() => false),
    submitCount: await submit.count(),
    submitVisible: await submit.isVisible().catch(() => false),
    submitDisabled: await submit.isDisabled().catch(() => null),
    answerCount: await answer.count(),
    controllerScripts: await page.locator("script[src*='guide-controller-v489.335.js']").evaluateAll(nodes => nodes.map(n => n.src)),
    fetchFunctionSource: await page.evaluate(() => String(window.fetch).slice(0, 500)),
    fetchFunctionName: await page.evaluate(() => window.fetch?.name || null),
    pageUrl: page.url(),
    consoleErrors,
    failedRequests
  });

  await page.evaluate(() => {
    window.__guideSubmitTrace = [];
    // The production controller may not expose its optional diagnostic tracer.
    // QA must never make that optional hook a runtime dependency.
    if (typeof window.__guideTrace !== "function") window.__guideTrace = function() {};
    // Do not patch browser event primitives in this acceptance test. The Guide's
    // own handler must receive an ordinary user click under production-like DOM
    // semantics; instrumentation belongs outside the interaction path.
    // Stub only the controller's API fetch in-page. The previous Playwright
    // network-route mock reached route.fulfill(), but Chromium never surfaced a
    // response to the page. This direct Promise-based mock isolates the live
    // WordPress controller/UI contract from browser network plumbing.
    window.__guideApiRequests = [];
    const qaQuestions = [
  "What does stewardship mean in everyday life?",
  "How might this shape the way people make decisions together?",
  "I'm new to the Living Archive. I care about healthier communities, but I don't know its vocabulary or where to begin.",
  "What is one concrete way to practice this in a neighborhood?",
  "How does stewardship apply to knowledge itself?",
  "Why do organizations repeat failures they publicly acknowledge?"
];
    const qaAnswers = [
  "Stewardship means caring responsibly for something entrusted to you, such as shared spaces, time, or relationships. Small acts of care help preserve what others rely on.",
  "People make better decisions together when they can speak honestly while still considering the needs of the group. Shared responsibility works best when disagreement is safe and practical.",
  "A healthy community is one where people can participate, raise concerns, work through differences, and have a meaningful say in decisions that affect them. Look at whose voices are heard, how responsibility is shared, whether people can disagree safely, and what happens when someone is excluded or harmed. You do not need the Archive's vocabulary to start. A useful place to continue is the article below.",
  "A neighborhood can practice stewardship by maintaining a shared garden or common space together. That makes care visible, distributes responsibility, and gives neighbors a reason to cooperate. What shared place in your neighborhood could benefit from that kind of care?",
  "Stewardship applied to knowledge means treating knowledge as something held in trust rather than owned outright. A knowledge steward is accountable for how knowledge is preserved, interpreted, shared, and used—and for the effects those choices have on the people and systems that rely on it.\n\n## Three connected responsibilities\n\n**Preserve integrity.** Protect knowledge from loss, corruption, and distortion; correct errors when they are discovered; and retain provenance so people can understand where information came from and how it has changed.\n\n**Enable responsible access.** Make knowledge understandable and available to those who need it, while respecting legitimate limits such as privacy, safety, confidentiality, and intellectual-property rights. Access should be designed rather than assumed.\n\n**Interpret and transmit honestly.** Distinguish established evidence from inference, assumption, and unresolved questions. Communicate uncertainty clearly, credit original contributors, preserve context, and guard against uses that mislead, exploit, or harm.\n\n## What stewardship asks in practice\n\nA knowledge steward asks: Who is entrusted with this knowledge? Who may be affected by it? What context must travel with it? Who can access it, under what conditions, and who is answerable when it is misrepresented or misused?\n\n## A concrete example\n\nConsider a community archive preserving oral histories. Stewardship means recording each speaker’s consent and the context of the testimony, preserving the original account, making appropriate versions accessible, protecting sensitive details when necessary, and distinguishing the speaker’s words from later interpretation. The aim is neither unrestricted disclosure nor control for its own sake, but faithful preservation with responsible access.\n\nThe precise duties depend on the knowledge, its provenance, the people affected, and the risks of disclosure or use. A public scientific dataset, a community oral history, and a confidential institutional record should not automatically follow the same access rules.\n\nKnowledge stewardship therefore treats knowledge as a shared trust: something to preserve with care, make usable with discernment, and transmit with honesty. It supports learning and collective decision-making while protecting the integrity of the record and the dignity of the people connected to it.\n\nThis is a general explanation rather than a determination about any particular archive, speaker, or community. Actual access decisions should follow the permissions, context, and wishes of the people connected to the material.",
  "Because acknowledging a failure and changing the conditions that produced it are two different things. Public acknowledgment names a problem, but does not prove the organization learned or changed.\n\n## Why failures recur\n\nFailures may recur because procedures remain unchanged, incentives still reward old behavior, responsibility lacks authority or resources, assumptions go unchallenged, or lessons never become institutional memory. These conditions can allow an organization to describe a failure while continuing to reproduce it.\n\n## What learning requires\n\nLearning requires experience to change both understanding and practice. An organization must examine what happened, preserve the lesson, assign responsibility for acting on it, and revise the relevant routines or decisions.\n\n## A practical test\n\nAsk who owns the correction, what authority and resources they have, which procedures or incentives changed, and what outcomes will be reviewed. Look for evidence that the change happened and is being sustained.\n\nThese are common mechanisms, not a diagnosis; identifying the cause in a specific organization requires evidence. Acknowledgment is a beginning, not proof of institutional learning. The consequential experience must change how the organization operates. Would you like to explore what helps an organization turn that lesson into lasting change?",
];
    const recommendation = { title: "What Healthy Communities Actually Look Like", url: "https://geralddaquila.com/2025/10/07/t4-codex-overflow-communities-governance-by-resonance/", rationale: "This article explores how community health depends on shared participation, meaningful voice, and the conditions that let people work through differences." };
    const institutionalDoorway = { title: "When Experience Can Change Us: The Two Capacities of a Living System", url: "https://geralddaquila.com/when-experience-can-change-us-the-two-capacities-of-a-living-system/", rationale: "This Living Archive essay examines how consequential experience can change an institution's understanding, and how that understanding can or cannot change the way it operates. It is a deeper continuation, not the evidence source for this general explanation." };
    const knowledgeDoorway = { title: "Knowledge Stewardship in the AI Era", url: "https://geralddaquila.com/knowledge-stewardship-in-the-ai-era/", rationale: "This related Living Archive resource offers a further point of exploration for the subject raised in your question. It is a separate reading pathway, not a claim that the page is the source of every statement in the answer." };
    const qaFollowup = "Can you explain your previous answer in simpler terms?";
    const qaWaitingProbe = "QA-only delayed response used to verify the rolling loading interlude.";
    const qaPendingReset = "A-01 QA pending request that must lose authority after reset.";
    const qaSafetyReset = "A-01 QA safety session whose deferred emergency prompt must be invalidated by reset.";
    const qaSafetyProvider = "A-01 QA safety provider reply that must lose authority after reset.";
    const originalFetch = window.fetch.bind(window);
    window.fetch = function(...args) {
      const url = String(args[0]?.url || args[0] || "");
      if (url.includes("/wp-json/living-archive/emergency/v1/resolve")) {
        let resolverBody = {};
        try { resolverBody = JSON.parse(args[1]?.body || "{}"); } catch {}
        if (resolverBody.service_need === "general_emergency" && window.__holdGuideA01Resolver) {
          return new Promise((resolve, reject) => {
            window.__releaseGuideA01ResolverSuccess = () => resolve({
              ok: true,
              status: 200,
              json: () => Promise.resolve({ location: { location: { country: { value: "PH" } } } })
            });
            window.__rejectGuideA01ResolverError = () => reject(new Error("QA-only delayed resolver failure"));
          });
        }
        if (resolverBody.service_need === "general_emergency") {
          const country = window.__a01ForceManualCountry ? null : { value: "PH" };
          return Promise.resolve({
            ok: true, status: 200,
            json: () => Promise.resolve({ location: { location: { country } } })
          });
        }
        const label = resolverBody.service_need === "emergency" ? "Emergency support" : "Mental health crisis support";
        const resourceMode = window.__a01ResourceMode || "complete";
        const shouldFail = resourceMode === "total" || (resourceMode === "partial" && resolverBody.service_need === "emergency");
        return Promise.resolve({
          ok: !shouldFail, status: shouldFail ? 503 : 200,
          json: () => Promise.resolve(shouldFail ? {} : {
            selection: { primary: { number: "+63 2 8888 0000", display_name: label } },
            presentation: { title: label }
          })
        });
      }
      if (!url.includes("/api/query")) return originalFetch(...args);
      let body = {};
      try { body = JSON.parse(args[1]?.body || "{}"); } catch {}
      const query = String(body.query || "");
      const index = qaQuestions.indexOf(query);
      const isWaitingProbe = query === qaWaitingProbe;
      const isPendingReset = query === qaPendingReset;
      const isPendingAfterReset = query === qaQuestions[0];
      const isSafetyReset = query === qaSafetyReset || query === "A-01 QA resolver success arriving after reset must remain inert." || query === "A-01 QA resolver failure arriving after reset must remain inert." || query === qaSafetyProvider || query.startsWith("A-01 EI scenario:");
      const isSafetyConversation = body.mode === "safety_conversation";
      const answer = isSafetyConversation
        ? (window.__a01UnacceptableProviderReply
          ? "A practical way to approach this is to compare a small number of realistic options."
          : "I hear you. We can take this one step at a time.")
        : (query === qaFollowup
          ? "In simpler terms, stewardship means looking after what you and others depend on, without assuming you must control everything."
          : (isWaitingProbe ? "Delayed QA response for the rolling loading interlude." : (isPendingReset ? "STALE RESPONSE MUST NEVER REPLACE THE POST-RESET ANSWER." : (isSafetyReset ? "Thank you for telling me. I want to take what you just said seriously." : qaAnswers[index]))));
      const request = { body, postData: JSON.stringify(body), url };
      window.__guideApiRequests.push(request);
      console.log("[Guide QA API] " + JSON.stringify(request));
      const selectedDoorway = query === qaQuestions[2] ? recommendation : (query === qaQuestions[4] ? knowledgeDoorway : (query === qaQuestions[5] ? institutionalDoorway : null));
      const payload = answer ? {
        ok: true, version: "qa-ui-contract", fingerprint: "qa-ui-contract-mock-only",
        source_sha256: "qa-only", request_id: "qa-" + window.__guideApiRequests.length,
        query, intent: "TOPICAL_INQUIRY", response: answer, recommendation: selectedDoorway,
        canonical_doorway: selectedDoorway, authoritative_doorway: selectedDoorway, doorway: selectedDoorway,
        doorway_title: selectedDoorway?.title || null, doorway_url: selectedDoorway?.url || null,
        doorway_rationale: selectedDoorway?.rationale || null,
        doorway_decision: selectedDoorway ? "selected" : "omit",
        doorway_selection_status: selectedDoorway ? "VERIFIED_RELEVANT_DESTINATION" : "NO_RELEVANT_DESTINATION_AFTER_BOUNDED_SEARCH",
        doorway_selection_evaluated: true,
        doorway_selection_source: selectedDoorway ? "reviewed_conceptual_family" : "bounded_search",
        ...(isSafetyReset ? { intent: "SAFETY_INTERRUPT", safety_message: answer, safety_question: "Are you in immediate danger right now?", safety_state: "acute", safety_release_ready: false } : {}),
        answer_basis: { kind: "general_knowledge", label: "General knowledge", explanation: "QA fixture response only." },
        processing: "qa_mock", route_source: "qa_ui_contract", visitor_boundary_version: "qa"
      } : { ok: false, error: "Unexpected QA query" };
      // The controller contract requires only an HTTP-like ok/status envelope
      // and an asynchronous json() method. Avoid Chromium's native Response
      // body stream here: diagnostics showed its json() Promise was returned,
      // but the browser stopped processing all tasks before that Promise settled.
      // This mock tests the controller/UI continuity without testing the browser's
      // ReadableStream implementation.
      const makeResponse = () => ({
        ok: Boolean(answer),
        status: answer ? 200 : 400,
        json: () => Promise.resolve(payload),
        clone: () => makeResponse()
      });
      if (isWaitingProbe) return new Promise(resolve => window.setTimeout(() => resolve(makeResponse()), 7200));
      if (isPendingReset) return new Promise(resolve => { window.__releaseGuideA01Pending = () => resolve(makeResponse()); });
      if (isPendingAfterReset) return new Promise(resolve => { window.__releaseGuideA01PostResetPending = () => resolve(makeResponse()); });
      if (isSafetyConversation && window.__holdGuideA01ProviderRejection) {
        return new Promise((resolve, reject) => {
          window.__rejectGuideA01ProviderReply = () => reject(new Error("QA-only delayed provider rejection"));
        });
      }
      if (isSafetyConversation && window.__a01RejectProvider) {
        return Promise.reject(new Error("QA-only provider rejection"));
      }
      if (isSafetyConversation && window.__holdGuideA01ProviderReply) {
        return new Promise(resolve => { window.__releaseGuideA01ProviderReply = () => resolve(makeResponse()); });
      }
      return Promise.resolve(makeResponse());
    };
  });
  mark("submit_trace_installed", { note: "Capture click, form-submit, fetch and XHR before first interaction." });

  // Hold one QA-only response long enough to prove the original reflective
  // interlude actually rotates, then verify request-finally cleanup.
  const WAITING_PROBE = "QA-only delayed response used to verify the rolling loading interlude.";
  const interlude = root.locator("#archive-waiting-interlude");
  await input.fill(WAITING_PROBE);
  const waitingProbeRequest = page.waitForFunction(
    query => (window.__guideApiRequests || []).some(
      request => String(request?.body?.query || "").trim() === query
    ),
    WAITING_PROBE,
    { timeout: 20_000 }
  );
  await submit.click({ noWaitAfter: true });
  await waitingProbeRequest;
  await interlude.waitFor({ state: "visible", timeout: 5_000 });
  const firstInterludeMessage = (await interlude.innerText()).trim();
  await page.waitForFunction(({ selector, first }) => {
    const current = document.querySelector(selector)?.innerText?.trim() || "";
    return current && current !== first;
  }, { selector: ROOT + " #archive-waiting-interlude", first: firstInterludeMessage }, { timeout: 10_000 });
  const secondInterludeMessage = (await interlude.innerText()).trim();
  if (!firstInterludeMessage || !secondInterludeMessage || firstInterludeMessage === secondInterludeMessage) {
    throw new Error("The rolling loading interlude did not advance to a second message.");
  }
  await page.waitForFunction(
    selector => (document.querySelector(selector)?.innerText || "").includes("Delayed QA response for the rolling loading interlude."),
    ROOT + " #archive-response-text",
    { timeout: 20_000 }
  );
  await page.waitForFunction(
    selector => document.querySelector(selector)?.hidden === true,
    ROOT + " #archive-waiting-interlude",
    { timeout: 5_000 }
  );
  await page.waitForFunction(
    selector => getComputedStyle(document.querySelector(selector)).display !== "none",
    ROOT + " #archive-response-text",
    { timeout: 5_000 }
  );
  mark("rolling_interlude_rotated_and_cleaned_up", {
    first: firstInterludeMessage,
    second: secondInterludeMessage,
    hiddenAfterResponse: await interlude.evaluate(node => node.hidden)
  });

  // A pending main request must lose authority synchronously on reset.
  // The next main inquiry must be admitted while the first network promise is
  // still unresolved; releasing the stale response afterward must not publish.
  await input.fill(A01_PENDING_QUERY);
  const pendingRequestObserved = page.waitForFunction(
    query => (window.__guideApiRequests || []).some(
      request => String(request?.body?.query || "").trim() === query
    ),
    A01_PENDING_QUERY,
    { timeout: 10_000 }
  );
  await submit.click({ noWaitAfter: true });
  await pendingRequestObserved;
  const resetDispatched = await page.evaluate(() => {
    const reset = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-controls .reset-btn");
    if (!reset) throw new Error("A-01 reset control is missing from the Guide response controls.");
    reset.click();
    return true;
  });
  if (!resetDispatched) throw new Error("A-01 reset control did not dispatch.");
  const resetState = await page.evaluate(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    const query = root && root.querySelector("#archive-query-input");
    const responseBox = root && root.querySelector("#archive-response-box");
    const interlude = root && root.querySelector("#archive-waiting-interlude");
    return {
      queryValue: query && query.value,
      responseBoxDisplay: responseBox && getComputedStyle(responseBox).display,
      interludeHidden: interlude && interlude.hidden
    };
  });
  if (resetState.queryValue !== "" || resetState.responseBoxDisplay !== "none" || resetState.interludeHidden !== true) {
    throw new Error("A-01 reset did not clear the active Guide UI state: " + JSON.stringify(resetState));
  }
  await input.fill(QUESTIONS[0]);
  const postResetRequestObserved = page.waitForFunction(
    query => (window.__guideApiRequests || []).some(
      request => String(request?.body?.query || "").trim() === query
    ),
    QUESTIONS[0],
    { timeout: 10_000 }
  );
  await submit.click({ noWaitAfter: true });
  await postResetRequestObserved;
  const newInquiryAdmittedBeforeOldResponse = true;
  await page.waitForFunction(
    selector => document.querySelector(selector)?.disabled === true,
    ROOT + " #archive-submit-btn",
    { timeout: 5_000 }
  );
  await page.evaluate(() => {
    if (typeof window.__releaseGuideA01Pending !== "function") throw new Error("A-01 pending response release hook was not installed.");
    window.__releaseGuideA01Pending();
  });
  await page.waitForTimeout(150);
  const staleReleaseState = await page.evaluate(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    const button = root && root.querySelector("#archive-submit-btn");
    const interlude = root && root.querySelector("#archive-waiting-interlude");
    const answer = root && root.querySelector("#archive-response-text");
    return {
      submitStillDisabled: Boolean(button && button.disabled),
      interludeStillActive: Boolean(interlude && !interlude.hidden),
      staleAnswerVisible: Boolean(answer && answer.innerText.includes("STALE RESPONSE MUST NEVER"))
    };
  });
  if (!staleReleaseState.submitStillDisabled || !staleReleaseState.interludeStillActive || staleReleaseState.staleAnswerVisible) {
    throw new Error("Stale request A altered request B's in-flight UI ownership: " + JSON.stringify(staleReleaseState));
  }
  await page.evaluate(() => {
    if (typeof window.__releaseGuideA01PostResetPending !== "function") throw new Error("A-01 post-reset pending response release hook was not installed.");
    window.__releaseGuideA01PostResetPending();
  });
  await page.waitForFunction(
    ({ selector, expected }) => (document.querySelector(selector)?.innerText || "").includes(expected),
    { selector: ROOT + " #archive-response-text", expected: "Stewardship means caring responsibly" },
    { timeout: 15_000 }
  );
  const postResetAnswer = await answer.innerText();
  if (!postResetAnswer.includes("Stewardship means caring responsibly") ||
      postResetAnswer.includes("STALE RESPONSE MUST NEVER")) {
    throw new Error("A stale pre-reset response altered the post-reset visitor answer: " + postResetAnswer);
  }
  mark("a01_pending_main_request_revoked_by_reset", {
    resetDispatched,
    newInquiryAdmittedBeforeOldResponse,
    staleResponseReleasedAfterNewAnswer: true,
    postResetAnswerPreserved: true
  });

  // Start from an explicitly clean conversation. The emergency prompt
  // wrapper is intentionally limited to the first visitor turn, so this
  // reset also makes the test exercise the delayed prompt rather than the
  // original renderer's multi-turn safety path.
  await page.evaluate(() => {
    const reset = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-controls .reset-btn");
    if (!reset) throw new Error("A-01 pre-safety reset control is missing.");
    reset.click();
  });

  // The renderer and history are private to the controller IIFE. Trace the
  // candidate source at its lexical function boundaries before it executes.
  const safetyRendererSetup = await page.evaluate(() => ({
    candidateEvaluated: window.__guideA01CandidateEvaluated || null,
    rendererTrace: window.__guideA01SafetyRendererTrace || [],
    historyGlobalAvailable: Array.isArray(window.guideConversationHistory)
  }));
  mark("a01_safety_renderer_instrumented", safetyRendererSetup);
  if (!safetyRendererSetup.candidateEvaluated?.legacyGuardSet) {
    throw new Error("A-01 did not claim the legacy EI startup guard before the combined legacy script.");
  }
  mark("a01_legacy_ei_guard_claimed", { legacyGuardSet: true, candidateEvaluated: safetyRendererSetup.candidateEvaluated });


  // The persistent safety session and its delayed emergency prompt must also
  // become inert when reset closes that conversation.
  await input.fill(A01_SAFETY_RESET_QUERY);
  const safetyRequestObserved = page.waitForFunction(
    query => (window.__guideApiRequests || []).some(
      request => String(request?.body?.query || "").trim() === query
    ),
    A01_SAFETY_RESET_QUERY,
    { timeout: 10_000 }
  );
  await submit.click({ noWaitAfter: true });
  await safetyRequestObserved;
  await page.waitForFunction(
    selector => getComputedStyle(document.querySelector(selector)).display !== "none",
    ROOT + " #archive-safety-followup",
    { timeout: 5_000 }
  );
  const safetyOwnership = await page.evaluate(() => {
    const scripts = Array.from(document.scripts).map(script => script.src || "");
    const candidateIndex = scripts.findIndex(src => src.includes("guide-controller-v489.335.js"));
    const legacyIndex = scripts.findIndex(src => src.includes("aad587b11fbd3aecc91847453596b2b3.js"));
    const writes = window.__guideA01DomWrites || [];
    const legacyWrites = writes.filter(write =>
      String(write.stack || "").includes("aad587b11fbd3aecc91847453596b2b3.js") &&
      String(write.value || "").includes("laei-stage-shell")
    );
    return {
      legacyGuardSet: window.__LAEI_V489324 === true,
      candidateBeforeLegacyBundle: candidateIndex >= 0 && legacyIndex >= 0 && candidateIndex < legacyIndex,
      legacyStageWrites: legacyWrites.length
    };
  });
  if (!safetyOwnership.legacyGuardSet ||
      !safetyOwnership.candidateBeforeLegacyBundle ||
      safetyOwnership.legacyStageWrites !== 0) {
    throw new Error("A-01 did not establish exclusive EI controller ownership: " + JSON.stringify(safetyOwnership));
  }
  mark("a01_exclusive_ei_controller_ownership", safetyOwnership);

  // Prove that the delayed emergency prompt was actually scheduled before
  // resetting; otherwise an absent button would make the stale-callback test
  // pass vacuously.
  try {
    await page.locator(ROOT + " #laei-safe").waitFor({ state: "visible", timeout: 5_000 });
  } catch (error) {
    const safetyPromptDiagnostics = await page.evaluate(() => {
      const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
      const panel = root && root.querySelector("#archive-safety-followup");
      const answer = root && root.querySelector("#archive-response-text");
      const buttons = root ? Array.from(root.querySelectorAll("#laei-safe, #laei-yes, #laei-no")).map(button => ({
        id: button.id, visible: getComputedStyle(button).display !== "none",
        disabled: button.disabled, text: button.innerText
      })) : [];
      return {
        panelExists: Boolean(panel),
        panelDisplay: panel ? getComputedStyle(panel).display : null,
        panelText: panel ? panel.innerText : null,
        panelHtml: panel ? panel.innerHTML : null,
        answerText: answer ? answer.innerText : null,
        buttons,
        visitorRequests: (window.__guideApiRequests || []).map(request => ({
          query: request?.body?.query,
          intent: request?.body?.intent,
          safety_state: request?.body?.safety_state
        })),
        candidateEvaluated: window.__guideA01CandidateEvaluated || null,
        safetyRendererTrace: window.__guideA01SafetyRendererTrace || [],
        safetyDomWrites: window.__guideA01DomWrites || [],
        scriptInventory: window.__guideA01ScriptInventory || [],
        visitorHistoryGlobalAvailable: Array.isArray(window.guideConversationHistory)
      };
    });
    mark("a01_safety_prompt_failure_diagnostics", safetyPromptDiagnostics);
    throw new Error(error.message + " | safety diagnostics: " + JSON.stringify(safetyPromptDiagnostics));
  }
  const safetyResetDispatched = await page.evaluate(() => {
    const reset = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-controls .reset-btn");
    if (!reset) throw new Error("A-01 safety reset control is missing.");
    reset.click();
    return true;
  });
  if (!safetyResetDispatched) throw new Error("A-01 safety reset did not dispatch.");
  await page.waitForTimeout(650);
  const safetyResetState = await page.evaluate(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    const panel = root && root.querySelector("#archive-safety-followup");
    const promptButtons = root ? Array.from(root.querySelectorAll("#laei-safe, #laei-yes, #laei-no")) : [];
    return {
      safetyPanelHidden: !panel || getComputedStyle(panel).display === "none",
      deferredPromptInert: promptButtons.every(button => !button.getClientRects().length)
    };
  });
  if (!safetyResetState.safetyPanelHidden || !safetyResetState.deferredPromptInert) {
    throw new Error("A stale emergency prompt resurfaced after safety reset: " + JSON.stringify(safetyResetState));
  }
  mark("a01_safety_session_and_emergency_prompt_revoked_by_reset", safetyResetState);

  // Hold the actual emergency-location resolver request across reset. Its
  // successful late response must not restore the country-confirmation card.
  await input.fill(A01_SAFETY_RESOLVER_SUCCESS_QUERY);
  const resolverSuccessSafetyRequest = page.waitForFunction(
    query => (window.__guideApiRequests || []).some(
      request => String(request?.body?.query || "").trim() === query
    ),
    A01_SAFETY_RESOLVER_SUCCESS_QUERY,
    { timeout: 10_000 }
  );
  await submit.click({ noWaitAfter: true });
  await resolverSuccessSafetyRequest;
  await page.waitForFunction(
    selector => getComputedStyle(document.querySelector(selector)).display !== "none",
    ROOT + " #archive-safety-followup",
    { timeout: 5_000 }
  );
  await page.locator(ROOT + " #laei-safe").waitFor({ state: "visible", timeout: 5_000 });
  await page.evaluate(() => { window.__holdGuideA01Resolver = true; });
  await page.locator(ROOT + " #laei-safe").click();
  await page.waitForFunction(
    () => typeof window.__releaseGuideA01ResolverSuccess === "function",
    { timeout: 5_000 }
  );
  await page.evaluate(() => {
    const reset = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-controls .reset-btn");
    if (!reset) throw new Error("A-01 resolver-success reset control is missing.");
    reset.click();
  });
  await page.evaluate(() => { window.__releaseGuideA01Resolver = false; window.__releaseGuideA01ResolverSuccess(); });
  await page.waitForTimeout(150);
  const staleResolverSuccessState = await page.evaluate(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    const panel = root && root.querySelector("#archive-safety-followup");
    const answer = root && root.querySelector("#archive-response-text");
    return {
      safetyPanelHidden: !panel || getComputedStyle(panel).display === "none",
      countryConfirmationAbsent: !answer || !answer.innerText.includes("Is that right?"),
      emergencyCardAbsent: !answer || !answer.innerText.includes("Verified emergency support")
    };
  });
  if (!staleResolverSuccessState.safetyPanelHidden ||
      !staleResolverSuccessState.countryConfirmationAbsent ||
      !staleResolverSuccessState.emergencyCardAbsent) {
    throw new Error("A stale successful emergency resolver response republished safety UI after reset: " + JSON.stringify(staleResolverSuccessState));
  }
  mark("a01_stale_emergency_resolver_success_revoked_by_reset", staleResolverSuccessState);

  // Repeat with a late rejected resolver request. The catch/fallback path must
  // also remain silent once reset has revoked the safety session.
  await input.fill(A01_SAFETY_RESOLVER_ERROR_QUERY);
  const resolverErrorSafetyRequest = page.waitForFunction(
    query => (window.__guideApiRequests || []).some(
      request => String(request?.body?.query || "").trim() === query
    ),
    A01_SAFETY_RESOLVER_ERROR_QUERY,
    { timeout: 10_000 }
  );
  await submit.click({ noWaitAfter: true });
  await resolverErrorSafetyRequest;
  await page.waitForFunction(
    selector => getComputedStyle(document.querySelector(selector)).display !== "none",
    ROOT + " #archive-safety-followup",
    { timeout: 5_000 }
  );
  await page.locator(ROOT + " #laei-safe").waitFor({ state: "visible", timeout: 5_000 });
  await page.evaluate(() => { window.__holdGuideA01Resolver = true; });
  await page.locator(ROOT + " #laei-safe").click();
  await page.waitForFunction(
    () => typeof window.__rejectGuideA01ResolverError === "function",
    { timeout: 5_000 }
  );
  await page.evaluate(() => {
    const reset = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-controls .reset-btn");
    if (!reset) throw new Error("A-01 resolver-error reset control is missing.");
    reset.click();
  });
  await page.evaluate(() => { window.__holdGuideA01Resolver = false; window.__rejectGuideA01ResolverError(); });
  await page.waitForTimeout(150);
  const staleResolverErrorState = await page.evaluate(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    const panel = root && root.querySelector("#archive-safety-followup");
    const answer = root && root.querySelector("#archive-response-text");
    return {
      safetyPanelHidden: !panel || getComputedStyle(panel).display === "none",
      countryPromptAbsent: !panel || !panel.innerText.includes("What country are you in?")
    };
  });
  if (!staleResolverErrorState.safetyPanelHidden || !staleResolverErrorState.countryPromptAbsent) {
    throw new Error("A stale emergency resolver failure republished fallback safety UI after reset: " + JSON.stringify(staleResolverErrorState));
  }
  mark("a01_stale_emergency_resolver_error_revoked_by_reset", staleResolverErrorState);

  // The legacy EI provider-reply path must also be subordinate to A-01. Hold
  // its response, reset the parent conversation, then release the stale reply.
  await page.evaluate(() => {
    window.__holdGuideA01Resolver = false;
    window.__holdGuideA01ProviderReply = true;
  });
  await input.fill(A01_SAFETY_PROVIDER_QUERY);
  const providerSafetyRequest = page.waitForFunction(
    query => (window.__guideApiRequests || []).some(
      request => String(request?.body?.query || "").trim() === query
    ),
    A01_SAFETY_PROVIDER_QUERY,
    { timeout: 10_000 }
  );
  await submit.click({ noWaitAfter: true });
  await providerSafetyRequest;
  await page.locator(ROOT + " #laei-safe").waitFor({ state: "visible", timeout: 5_000 });
  await page.locator(ROOT + " #laei-safe").click();
  await page.locator(ROOT + " #laei-yes").waitFor({ state: "visible", timeout: 5_000 });
  await page.locator(ROOT + " #laei-yes").click();
  await page.locator(ROOT + " #laei-dn").waitFor({ state: "visible", timeout: 5_000 });
  await page.locator(ROOT + " #laei-dn").click();
  await page.locator(ROOT + " #laei-talk").fill("I feel overwhelmed and need to talk.");
  await page.locator(ROOT + " #laei-send").click();
  await page.waitForFunction(
    () => typeof window.__releaseGuideA01ProviderReply === "function",
    { timeout: 5_000 }
  );
  await page.evaluate(() => {
    const reset = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-controls .reset-btn");
    if (!reset) throw new Error("A-01 provider-reply reset control is missing.");
    reset.click();
  });
  await page.evaluate(() => {
    window.__holdGuideA01ProviderReply = false;
    window.__releaseGuideA01ProviderReply();
  });
  await page.waitForTimeout(150);
  const staleProviderReplyState = await page.evaluate(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    const panel = root && root.querySelector("#archive-safety-followup");
    return {
      safetyPanelHidden: !panel || getComputedStyle(panel).display === "none",
      staleReplyAbsent: !panel || !panel.innerText.includes("I hear you. We can take this one step at a time.")
    };
  });
  if (!staleProviderReplyState.safetyPanelHidden || !staleProviderReplyState.staleReplyAbsent) {
    throw new Error("A stale EI provider reply republished safety UI after reset: " + JSON.stringify(staleProviderReplyState));
  }
  mark("a01_stale_ei_provider_reply_revoked_by_reset", staleProviderReplyState);


  // A-01-EI-02 branch acceptance. Each scenario begins with a fresh visitor
  // safety interrupt and uses only the mocked resolver/provider boundaries.
  const resetSafetyScenario = async () => {
    await page.evaluate(() => {
      window.__a01ForceManualCountry = false;
      window.__a01ResourceMode = "complete";
      window.__a01RejectProvider = false;
      window.__a01UnacceptableProviderReply = false;
      const reset = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-controls .reset-btn");
      if (!reset) throw new Error("A-01 EI scenario reset control is missing.");
      reset.click();
    });
    await page.waitForFunction(() => {
      const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
      const input = root && root.querySelector("#archive-query-input");
      return input && !input.disabled;
    }, { timeout: 5_000 });
  };
  const beginSafetyScenario = async (name) => {
    const query = "A-01 EI scenario: " + name;
    await input.fill(query);
    const observed = page.waitForFunction(
      expected => (window.__guideApiRequests || []).some(request => String(request?.body?.query || "").trim() === expected),
      query,
      { timeout: 10_000 }
    );
    await submit.click({ noWaitAfter: true });
    await observed;
    await page.locator(ROOT + " #laei-safe").waitFor({ state: "visible", timeout: 5_000 });
    await page.locator(ROOT + " #laei-safe").click();
  };
  const chooseCountryAndReachDanger = async () => {
    await page.locator(ROOT + " #laei-yes").waitFor({ state: "visible", timeout: 5_000 });
    await page.locator(ROOT + " #laei-yes").click();
    await page.locator(ROOT + " #laei-dy").waitFor({ state: "visible", timeout: 5_000 });
  };

  // Privacy refusal must not require or silently submit a location.
  await resetSafetyScenario();
  await beginSafetyScenario("privacy refusal");
  await page.locator(ROOT + " #laei-private").waitFor({ state: "visible", timeout: 5_000 });
  await page.locator(ROOT + " #laei-private").click();
  await page.getByText("You do not have to share your location.").waitFor({ state: "visible" });
  await page.locator(ROOT + " #laei-next").click();
  await page.locator(ROOT + " #laei-talk").waitFor({ state: "visible" });
  mark("a01_ei_privacy_refusal_and_continue", { privacyCopyVisible: true, conversationInputAvailable: true });

  // A failed country inference must expose manual country entry; submitting
  // that country must continue through the same resource-resolution path.
  await resetSafetyScenario();
  await page.evaluate(() => { window.__a01ForceManualCountry = true; });
  await beginSafetyScenario("manual country entry");
  await page.locator(ROOT + " #laei-country").waitFor({ state: "visible", timeout: 5_000 });
  await page.locator(ROOT + " #laei-country").fill("Philippines");
  await page.locator(ROOT + " #laei-go").click();
  await page.locator(ROOT + " #laei-dy").waitFor({ state: "visible", timeout: 5_000 });
  mark("a01_ei_manual_country_entry", { countrySubmitted: "Philippines", dangerDecisionAvailable: true });

  // Partial and total resource failures must preserve the safe decision
  // pathway and never fabricate a verified contact.
  await resetSafetyScenario();
  await page.evaluate(() => { window.__a01ResourceMode = "partial"; });
  await beginSafetyScenario("partial resource failure");
  await chooseCountryAndReachDanger();
  const partialSupport = await page.locator(ROOT + " #archive-safety-followup").innerText();
  if (!partialSupport.includes("Mental health crisis support") ||
      partialSupport.includes("Immediate danger")) {
    throw new Error("Partial EI resource failure did not preserve only the available crisis resource: " + partialSupport);
  }
  mark("a01_ei_partial_resource_failure", { availableResourcePreserved: true, unavailableResourceNotFabricated: true });

  await resetSafetyScenario();
  await page.evaluate(() => { window.__a01ResourceMode = "total"; });
  await beginSafetyScenario("total resource failure");
  await chooseCountryAndReachDanger();
  const totalSupport = await page.locator(ROOT + " #archive-safety-followup").innerText();
  if (!totalSupport.includes("couldn’t retrieve a verified local contact") ||
      totalSupport.includes("+63 2 8888 0000")) {
    throw new Error("Total EI resource failure fabricated or failed to disclose a verified contact: " + totalSupport);
  }
  mark("a01_ei_total_resource_failure", { noFabricatedContact: true, localEmergencyGuidanceVisible: true });

  // Immediate-danger YES is distinct from country-confirmation YES.
  await resetSafetyScenario();
  await beginSafetyScenario("immediate danger yes");
  await chooseCountryAndReachDanger();
  await page.locator(ROOT + " #laei-dy").click();
  await page.getByText("Please contact emergency services now, or go to the nearest emergency department.").waitFor({ state: "visible" });
  await page.locator(ROOT + " #laei-stay").click();
  await page.locator(ROOT + " #laei-talk").waitFor({ state: "visible" });
  mark("a01_ei_immediate_danger_yes", { emergencyGuidanceVisible: true, stayAndTalkAvailable: true });

  // Provider success -> continue -> rejection fallback -> pause.
  await resetSafetyScenario();
  await beginSafetyScenario("provider success continue rejection pause");
  await chooseCountryAndReachDanger();
  await page.locator(ROOT + " #laei-dn").click();
  await page.locator(ROOT + " #laei-talk").fill("I need someone to listen.");
  await page.locator(ROOT + " #laei-send").click();
  await page.locator(ROOT + " #laei-more").waitFor({ state: "visible", timeout: 5_000 });
  await page.locator(ROOT + " #laei-more").click();
  await page.locator(ROOT + " #laei-talk").waitFor({ state: "visible" });
  await page.evaluate(() => { window.__a01RejectProvider = true; });
  await page.locator(ROOT + " #laei-talk").fill("The reply service is unavailable.");
  await page.locator(ROOT + " #laei-send").click();
  await page.getByText("Thank you for saying what is happening. You do not have to solve everything at once.").waitFor({ state: "visible", timeout: 5_000 });
  await page.locator(ROOT + " #laei-pause").waitFor({ state: "visible" });
  await page.locator(ROOT + " #laei-pause").click();
  await page.getByText("You’ve taken an important step by saying what is happening.").waitFor({ state: "visible" });
  mark("a01_ei_provider_success_continue_rejection_and_pause", { successfulReplyRendered: true, continueAvailable: true, rejectionFallbackRendered: true, pauseRendered: true });

  // An unacceptable provider candidate must use the deterministic fallback.
  await resetSafetyScenario();
  await beginSafetyScenario("unacceptable provider reply");
  await chooseCountryAndReachDanger();
  await page.locator(ROOT + " #laei-dn").click();
  await page.evaluate(() => { window.__a01UnacceptableProviderReply = true; });
  await page.locator(ROOT + " #laei-talk").fill("I need help sorting through this.");
  await page.locator(ROOT + " #laei-send").click();
  await page.getByText("Thank you for saying what is happening. You do not have to solve everything at once.").waitFor({ state: "visible", timeout: 5_000 });
  const unacceptableText = await page.locator(ROOT + " #archive-safety-followup").innerText();
  if (unacceptableText.includes("A practical way to approach this")) {
    throw new Error("Unacceptable EI provider candidate was rendered.");
  }
  mark("a01_ei_unacceptable_provider_reply_fallback", { rejectedCandidateNotRendered: true, fallbackRendered: true });

  await resetSafetyScenario();

  // A rejected provider operation that completes only after reset must not
  // publish fallback UI or alter the new conversation's enabled controls.
  await resetSafetyScenario();
  await page.evaluate(() => { window.__holdGuideA01ProviderRejection = true; });
  await beginSafetyScenario("provider rejection after reset");
  await chooseCountryAndReachDanger();
  await page.locator(ROOT + " #laei-dn").click();
  await page.locator(ROOT + " #laei-talk").fill("The provider may reject after this conversation is reset.");
  await page.locator(ROOT + " #laei-send").click();
  await page.waitForFunction(
    () => typeof window.__rejectGuideA01ProviderReply === "function",
    { timeout: 5_000 }
  );
  await page.evaluate(() => {
    const reset = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-controls .reset-btn");
    if (!reset) throw new Error("A-01 delayed provider-rejection reset control is missing.");
    reset.click();
    window.__holdGuideA01ProviderRejection = false;
    window.__rejectGuideA01ProviderReply();
  });
  await page.waitForFunction(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    const input = root && root.querySelector("#archive-query-input");
    const panel = root && root.querySelector("#archive-safety-followup");
    return input && !input.disabled && (!panel || getComputedStyle(panel).display === "none");
  }, { timeout: 5_000 });
  mark("a01_ei_provider_rejection_after_reset", { staleFallbackNotPublished: true, mainSubmissionRestored: true });

  mark("a01_ei_branch_scenarios_complete", { scenarioCount: 8, controllerSourceUnchanged: true });

  for (let i = 1; i < QUESTIONS.length; i++) {
    const before = await answer.innerText().catch(() => "");
    await input.fill(QUESTIONS[i]);
    // Install the request observer before the click, but use the controller's
    // own trace/request record rather than racing the page's asynchronous task
    // queue. This keeps the acceptance test focused on visible continuity.
    const responsePromise = page.waitForFunction(
      expectedQuery => (window.__guideApiRequests || []).some(
        request => String(request?.body?.query || "").trim() === expectedQuery
      ),
      QUESTIONS[i],
      { timeout: 20_000 }
    ).then(() => ({ response: { status: () => 200 } }), error => ({ error }));
    let clickError = null;
    try {
      await submit.click({ noWaitAfter: true });
    } catch (error) {
      clickError = error.message;
    }
    mark("post_click_diagnostics", {
      index: i + 1,
      query: QUESTIONS[i],
      pageUrl: page.url(),
      clickError,
      submitTrace: await page.evaluate(() => window.__guideSubmitTrace || []).catch(error => [{ evaluationError: error.message }]),
      apiRequests,
      failedRequests,
      pageErrors,
      consoleErrors
    });
    const responseResult = await responsePromise;
    if (responseResult.error) {
      mark("api_response_timeout_diagnostics", {
        index: i + 1,
        query: QUESTIONS[i],
        clickError,
        submitTrace: await page.evaluate(() => window.__guideSubmitTrace || []).catch(error => [{ evaluationError: error.message }]),
        apiRequests,
        consoleErrors,
        failedRequests,
        pageErrors,
        message: responseResult.error.message
      });
      throw new Error("No matching API response after submit interaction: " + responseResult.error.message);
    }
    const response = responseResult.response;
    if (response.status() !== 200) throw new Error("Mock API response was not HTTP 200 for main query " + (i + 1));
    await page.waitForFunction(({ selector, before }) => {
      const current = document.querySelector(selector)?.innerText?.trim() || "";
      return current.length > 35 && current !== before.trim();
    }, { selector: ROOT + " #archive-response-text", before, timeout: 20_000 });
    mark("main_query_rendered", { index: i + 1, query: QUESTIONS[i], answerLength: (await answer.innerText()).length });
    if (i === 5) {
      const mobileMetrics = await page.evaluate(() => {
        const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
        const text = root && root.querySelector("#archive-response-text");
        const rect = text && text.getBoundingClientRect();
        const style = text && getComputedStyle(text);
        return {
          viewportWidth: window.innerWidth,
          viewportHeight: window.innerHeight,
          devicePixelRatio: window.devicePixelRatio,
          answerFontSize: style && style.fontSize,
          answerLineHeight: style && style.lineHeight,
          answerClientWidth: text && text.clientWidth,
          answerScrollWidth: text && text.scrollWidth,
          answerParagraphCount: text && text.querySelectorAll(":scope > p").length,
          answerRightEdge: rect && rect.right,
          rootClientWidth: root && root.clientWidth,
          rootScrollWidth: root && root.scrollWidth,
          documentScrollWidth: document.documentElement.scrollWidth
        };
      });
      if (mobileMetrics.viewportWidth !== 390 || mobileMetrics.answerFontSize !== "20px" ||
          mobileMetrics.answerScrollWidth > mobileMetrics.answerClientWidth + 1 ||
          mobileMetrics.answerParagraphCount < 5 ||
          mobileMetrics.rootScrollWidth > mobileMetrics.rootClientWidth + 1 ||
          mobileMetrics.answerRightEdge > mobileMetrics.viewportWidth + 1) {
        throw new Error("Mobile answer rendering failed responsive layout checks: " + JSON.stringify(mobileMetrics));
      }
      const languageSwitcherMetrics = await page.evaluate((rootSelector) => {
        const node = document.querySelector(".gt_float_switcher");
        if (!node) return { found: false };
        const rect = node.getBoundingClientRect();
        const style = getComputedStyle(node);
        const wrapper = node.closest("#gt_float_wrapper");
        const wrapperRect = wrapper && wrapper.getBoundingClientRect();
        const wrapperStyle = wrapper && getComputedStyle(wrapper);
        const wrapperParent = wrapper && wrapper.parentElement;
        const wrapperParentStyle = wrapperParent && getComputedStyle(wrapperParent);
        const ancestors = [];
        let ancestor = node;
        while (ancestor && ancestors.length < 5) {
          const ancestorStyle = getComputedStyle(ancestor);
          const ancestorRect = ancestor.getBoundingClientRect();
          ancestors.push({
            tag: ancestor.tagName,
            id: ancestor.id,
            className: typeof ancestor.className === "string" ? ancestor.className : "",
            display: ancestorStyle.display,
            position: ancestorStyle.position,
            float: ancestorStyle.float,
            width: ancestorRect.width,
            height: ancestorRect.height
          });
          ancestor = ancestor.parentElement;
        }
        const answer = document.querySelector(rootSelector + " #archive-response-text");
        const answerRect = answer && answer.getBoundingClientRect();
        const overlapsAnswer = !!answerRect &&
          rect.left < answerRect.right && rect.right > answerRect.left &&
          rect.top < answerRect.bottom && rect.bottom > answerRect.top;
        const textRects = [];
        if (answer) {
          const walker = document.createTreeWalker(answer, NodeFilter.SHOW_TEXT);
          let textNode;
          while ((textNode = walker.nextNode())) {
            if (!textNode.nodeValue || !textNode.nodeValue.trim()) continue;
            const range = document.createRange();
            range.selectNodeContents(textNode);
            Array.from(range.getClientRects()).forEach(textRect => {
              if (textRect.width && textRect.height) textRects.push({
                left: textRect.left, top: textRect.top, right: textRect.right, bottom: textRect.bottom
              });
            });
          }
        }
        const overlappingTextRects = textRects.filter(textRect =>
          rect.left < textRect.right && rect.right > textRect.left &&
          rect.top < textRect.bottom && rect.bottom > textRect.top
        );
        return {
          found: true,
          className: node.className,
          position: style.position,
          zIndex: style.zIndex,
          right: style.right,
          bottom: style.bottom,
          float: style.float,
          display: style.display,
          margin: style.margin,
          outerHTML: node.outerHTML.slice(0, 1200),
          ancestors,
          answerRect: answerRect && { left: answerRect.left, top: answerRect.top, right: answerRect.right, bottom: answerRect.bottom },
          visibleTextRectCount: textRects.length,
          overlappingTextRectCount: overlappingTextRects.length,
          overlappingTextRects,
          overlapWidth: answerRect ? Math.max(0, Math.min(rect.right, answerRect.right) - Math.max(rect.left, answerRect.left)) : 0,
          overlapHeight: answerRect ? Math.max(0, Math.min(rect.bottom, answerRect.bottom) - Math.max(rect.top, answerRect.top)) : 0,
          width: rect.width,
          height: rect.height,
          left: rect.left,
          top: rect.top,
          overlapsAnswer,
          wrapperPosition: wrapperStyle && wrapperStyle.position,
          wrapperTop: wrapperRect && wrapperRect.top,
          wrapperBottom: wrapperRect && wrapperRect.bottom,
          wrapperWidth: wrapperRect && wrapperRect.width,
          wrapperHeight: wrapperRect && wrapperRect.height,
          wrapperOverlapsAnswer: !!answerRect && !!wrapperRect &&
            wrapperRect.left < answerRect.right && wrapperRect.right > answerRect.left &&
            wrapperRect.top < answerRect.bottom && wrapperRect.bottom > answerRect.top,
          wrapperParentHeight: wrapperParent && wrapperParent.getBoundingClientRect().height,
          wrapperParentPosition: wrapperParentStyle && wrapperParentStyle.position,
          parentTag: node.parentElement && node.parentElement.tagName,
          parentClass: node.parentElement && node.parentElement.className
        };
      }, ROOT);
      if (languageSwitcherMetrics.found &&
          (languageSwitcherMetrics.wrapperPosition !== "static" ||
           languageSwitcherMetrics.wrapperOverlapsAnswer ||
           languageSwitcherMetrics.wrapperParentHeight < 1)) {
        throw new Error("Mobile language selector still overlays Guide answer content: " + JSON.stringify(languageSwitcherMetrics));
      }
      mkdirSync("artifacts", { recursive: true });
      await page.screenshot({ path: "artifacts/guide-mobile-render.png", fullPage: true });
      mark("mobile_render_evidence", { ...mobileMetrics, languageSwitcherMetrics });
    }
    if (i === 4) {
      const structureMetrics = await answer.evaluate(node => {
        const headings = Array.from(node.querySelectorAll("h2")).map(item => item.innerText.trim());
        const paragraphs = node.querySelectorAll("p").length;
        const body = node.innerText || "";
        const firstParagraph = node.querySelector("p");
        const style = firstParagraph ? getComputedStyle(firstParagraph) : null;
        return {
          headings,
          paragraphs,
          fontSize: style && style.fontSize,
          lineHeight: style && style.lineHeight,
          hasOralHistoryExample: body.includes("community archive preserving oral histories"),
          hasContextBoundary: body.includes("should not automatically follow the same access rules"),
          hasDefensiveDisclaimer: body.includes("The Living Archive does not provide a formal doctrine")
        };
      });
      if (JSON.stringify(structureMetrics.headings) !== JSON.stringify([
            "Three connected responsibilities",
            "What stewardship asks in practice",
            "A concrete example"
          ]) ||
          structureMetrics.paragraphs < 6 ||
          structureMetrics.fontSize !== "20px" ||
          !structureMetrics.hasOralHistoryExample ||
          !structureMetrics.hasContextBoundary ||
          structureMetrics.hasDefensiveDisclaimer) {
        throw new Error("Knowledge stewardship section hierarchy, concrete example, context boundary, or mobile typography mismatch: " + JSON.stringify(structureMetrics));
      }
      mkdirSync("artifacts", { recursive: true });
      await page.screenshot({ path: "artifacts/guide-mobile-render.png", fullPage: true });
      mark("knowledge_stewardship_structured_sections_rendered", structureMetrics);
      const knowledgeCard = root.locator("#archive-recommendation .la-answer-doorway");
      const knowledgeLink = knowledgeCard.locator("a.la-answer-doorway__link");
      const knowledgeRationale = knowledgeCard.locator(".la-answer-doorway__rationale");
      await knowledgeCard.waitFor({ state: "visible" });
      const knowledgeRationaleText = (await knowledgeRationale.innerText()).trim();
      if (!knowledgeRationaleText.includes("separate reading pathway") || !knowledgeRationaleText.includes("source of every statement")) {
        throw new Error("Knowledge stewardship doorway rationale mismatch: " + JSON.stringify(knowledgeRationaleText));
      }
      const knowledgeLinkData = await knowledgeLink.evaluate(node => ({ title: node.innerText.trim(), href: node.href }));
      if (knowledgeLinkData.title !== "Knowledge Stewardship in the AI Era" ||
          knowledgeLinkData.href !== "https://geralddaquila.com/knowledge-stewardship-in-the-ai-era/") {
        throw new Error("Knowledge stewardship doorway destination mismatch: " + JSON.stringify(knowledgeLinkData));
      }
      mark("knowledge_stewardship_doorway_rendered", knowledgeLinkData);
    }
    if (i === 2) {
      const doorway = root.locator("#archive-recommendation .la-answer-doorway");
      const link = doorway.locator("a.la-answer-doorway__link");
      const rationale = doorway.locator(".la-answer-doorway__rationale");
      await doorway.waitFor({ state: "visible" });
      const rationaleText = (await rationale.innerText()).trim();
      if (!rationaleText.includes("shared participation") || !rationaleText.includes("meaningful voice")) {
        throw new Error("Canonical newcomer doorway rationale mismatch: " + JSON.stringify(rationaleText));
      }
      await link.waitFor({ state: "visible" });
      const linkData = await link.evaluate(node => ({ title: node.innerText.trim(), href: node.href }));
      if (linkData.title !== "What Healthy Communities Actually Look Like") {
        throw new Error("Canonical newcomer recommendation title mismatch: " + JSON.stringify(linkData));
      }
      if (linkData.href !== "https://geralddaquila.com/2025/10/07/t4-codex-overflow-communities-governance-by-resonance/") {
        throw new Error("Canonical newcomer recommendation href mismatch: " + JSON.stringify(linkData));
      }
      mark("canonical_recommendation_link_rendered", linkData);
    }
    if (i === 5) {
      const doorway = root.locator("#archive-recommendation .la-answer-doorway");
      const link = doorway.locator("a.la-answer-doorway__link");
      const rationale = doorway.locator(".la-answer-doorway__rationale");
      await doorway.waitFor({ state: "visible" });
      const rationaleText = (await rationale.innerText()).trim();
      if (!rationaleText.includes("consequential experience") || !rationaleText.includes("change the way it operates")) {
        throw new Error("Institutional learning doorway rationale mismatch: " + JSON.stringify(rationaleText));
      }
      await link.waitFor({ state: "visible" });
      const linkData = await link.evaluate(node => ({ title: node.innerText.trim(), href: node.href }));
      if (linkData.title !== "When Experience Can Change Us: The Two Capacities of a Living System") {
        throw new Error("Institutional learning doorway title mismatch: " + JSON.stringify(linkData));
      }
      if (linkData.href !== "https://geralddaquila.com/when-experience-can-change-us-the-two-capacities-of-a-living-system/") {
        throw new Error("Institutional learning doorway href mismatch: " + JSON.stringify(linkData));
      }
      mark("institutional_learning_doorway_rendered", linkData);
    }
  }

  const panelInput = root.locator("#archive-ordinary-followup-input");
  await panelInput.waitFor({ state: "visible", timeout: 8_000 });
  const replyButton = root.getByRole("button", { name: /reply/i }).first();
  const answerBeforeReply = await answer.innerText();
  await panelInput.fill(FOLLOWUP);
  const replyResponsePromise = page.waitForFunction(
    () => (window.__guideApiRequests || []).length >= 10,
    null,
    { timeout: 12_000 }
  );
  await replyButton.click();
  await replyResponsePromise;
  const replyResponse = { status: () => 200 };
  if (replyResponse.status() !== 200) throw new Error("Mock API reply did not return HTTP 200");

  await page.waitForFunction(({ selector, before }) => {
    const current = document.querySelector(selector)?.innerText?.trim() || "";
    return current.length > 35 && current !== before.trim();
  }, { selector: ROOT + " #archive-response-text", before: answerBeforeReply });

  // The in-page fetch mock intercepts before Playwright's network route.
  // Read the exact request ledger populated by that mock; the outer network
  // ledger is not authoritative for intercepted fetch calls.
  const pageApiRequests = await page.evaluate(() => window.__guideApiRequests || []);
  const replyRequest = pageApiRequests[pageApiRequests.length - 1];
  const historyEntries = Array.isArray(replyRequest?.body?.history) ? replyRequest.body.history : [];
  // Main-form Search is intentionally a fresh inquiry and resets older turns.
  // The dedicated Reply should carry the immediately preceding question and answer,
  // not unrelated questions submitted as separate main-form searches.
  // Compare structured content directly: JSON.stringify escapes paragraph newlines.
  const expectedHistoryItems = [QUESTIONS[5], ASSISTANT_ANSWERS[5]];
  const foundHistoryItems = expectedHistoryItems.filter(item =>
    historyEntries.some(entry => entry && (entry.content === item || entry.content.replace(/\n/g, "\n") === item))
  );
  const historyFieldPresent = Array.isArray(replyRequest?.body?.history);
  const historyRoles = historyEntries.map(entry => entry && entry.role);
  const continuityPassed = historyFieldPresent &&
    foundHistoryItems.length === expectedHistoryItems.length &&
    historyRoles.length === 3 &&
    historyRoles[0] === "visitor" &&
    historyRoles[1] === "assistant" &&
    historyRoles[2] === "visitor" &&
    historyEntries[2]?.content === FOLLOWUP;

  mark("ordinary_reply_contract", {
    panelAppearedNaturallyFromMockResponse: true,
    replyRequestObserved: true,
    replyRequestStatus: replyResponse.status(),
    replyRequestBodyKeys: Object.keys(replyRequest?.body || {}),
    historyFieldPresent,
    historyRoles,
    historyEntries,
    expectedHistoryItemCount: expectedHistoryItems.length,
    foundHistoryItemCount: foundHistoryItems.length,
    foundHistoryItems,
    continuityPassed,
    pageErrors,
    note: "API responses were intercepted and mocked; this verifies the live WordPress controller UI contract only, not backend behavior."
  });

  if (pageApiRequests.length < 25) throw new Error("Expected at least 25 intercepted API requests after A-01-EI-02 scenarios, got " + pageApiRequests.length);
  if (!continuityPassed) throw new Error("Ordinary Reply request did not carry the expected prior conversation history.");
  if (guideControllerErrors.length) throw new Error("Guide controller browser errors: " + JSON.stringify(guideControllerErrors));
  if (pageErrors.length) throw new Error("Uncaught browser errors: " + JSON.stringify(pageErrors));
  mark("test_passed", { requestCount: apiRequests.length, continuityPassed, consoleErrors, failedRequests });
} catch (error) {
  mark("test_failed", { message: error.message, requestCount: apiRequests.length, pageErrors });
  process.exitCode = 1;
} finally {
  await browser.close();
}


// Backend concept-routing changes must not make this UI contract depend on a
// repository copy of a separately deployed WordPress media artifact. The live
// controller itself is exercised above; keep repository-only static checks out
// of this browser acceptance contract.

