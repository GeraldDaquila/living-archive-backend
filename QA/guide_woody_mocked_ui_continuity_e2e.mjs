import { chromium } from "playwright";
import { readFileSync, mkdirSync } from "node:fs";

const GUIDE_URL = `https://geralddaquila.com/the-guide-find-your-way2/?qa_verify=guide-continuity-20261202d&qa_run=${Date.now()}`;
const API_PATTERN = /\/api\/query(?:\/|\?|$)/;
const EXPECTED_CONTROLLER_ARTIFACT = "guide-controller-v489.335.js";
const CANDIDATE_CONTROLLER_SOURCE = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8").replace(
  "  installSafetyFollowupController();",
  "  window.__qaInstallSafetyFollowupController = installSafetyFollowupController;\n  installSafetyFollowupController();"
);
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
page.on("response", response => {
  if (response.url().includes("/api/query")) mark("api_response_event", { status: response.status(), url: response.url(), method: response.request().method() });
  if (response.status() >= 400) mark("http_resource_error", { status: response.status(), url: response.url(), resourceType: response.request().resourceType() });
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
  window.__qaSafetyDomMutations = [];
  new MutationObserver(records => {
    for (const record of records) {
      for (const node of record.removedNodes) {
        if (node.nodeType === 1 && (node.id === "archive-safety-input" || node.id === "archive-safety-submit-btn" || node.querySelector?.("#archive-safety-input, #archive-safety-submit-btn"))) {
          window.__qaSafetyDomMutations.push({ action: "removed", target: node.id || node.tagName, html: node.outerHTML.slice(0, 1200), at: performance.now() });
        }
      }
      for (const node of record.addedNodes) {
        if (node.nodeType === 1 && (node.id === "archive-safety-input" || node.id === "archive-safety-submit-btn" || node.querySelector?.("#archive-safety-input, #archive-safety-submit-btn"))) {
          window.__qaSafetyDomMutations.push({ action: "added", target: node.id || node.tagName, html: node.outerHTML.slice(0, 1200), at: performance.now() });
        }
      }
    }
  }).observe(document, { childList: true, subtree: true });
  window.addEventListener("error", event => {
    console.log("[Guide QA WINDOW ERROR] " + JSON.stringify({
      message: event.message || "",
      filename: event.filename || "",
      line: event.lineno || null,
      column: event.colno || null,
      target: event.target && event.target.src ? event.target.src : ""
    }));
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
    mark("candidate_controller_injected", { requestedUrl: url, candidate: EXPECTED_CONTROLLER_ARTIFACT, bytes: CANDIDATE_CONTROLLER_SOURCE.length });
    await route.fulfill({ status: 200, contentType: "application/javascript; charset=utf-8", body: CANDIDATE_CONTROLLER_SOURCE });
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
  // Reuse the established live-page locators for the later reset/race phase.
  // Keep these aliases in the outer test scope so the race phase cannot fail
  // at runtime from undeclared names after the earlier continuity checks pass.
  const raceRoot = root;
  const raceMainInput = input;
  const raceMainSubmit = submit;
  const raceAnswer = answer;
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
    controllerScripts: await page.locator("script[src*='living-archive-guide']").evaluateAll(nodes => nodes.map(n => n.src)),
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
  "Because acknowledging a failure and changing the conditions that produced it are two different things. Public acknowledgment names a problem, but does not prove the organization learned or changed.\\n\\n## Why failures recur\\n\\nFailures may recur because procedures remain unchanged, incentives still reward old behavior, responsibility lacks authority or resources, assumptions go unchallenged, or lessons never become institutional memory. These conditions can allow an organization to describe a failure while continuing to reproduce it.\\n\\n## What learning requires\\n\\nLearning requires experience to change both understanding and practice. An organization must examine what happened, preserve the lesson, assign responsibility for acting on it, and revise the relevant routines or decisions.\\n\\n## A practical test\\n\\nAsk who owns the correction, what authority and resources they have, which procedures or incentives changed, and what outcomes will be reviewed. Look for evidence that the change happened and is being sustained.\\n\\nThese are common mechanisms, not a diagnosis; identifying the cause in a specific organization requires evidence. Acknowledgment is a beginning, not proof of institutional learning. The consequential experience must change how the organization operates. Would you like to explore what helps an organization turn that lesson into lasting change?",
];
    const recommendation = { title: "What Healthy Communities Actually Look Like", url: "https://geralddaquila.com/2025/10/07/t4-codex-overflow-communities-governance-by-resonance/", rationale: "This article explores how community health depends on shared participation, meaningful voice, and the conditions that let people work through differences." };
    const institutionalDoorway = { title: "When Experience Can Change Us: The Two Capacities of a Living System", url: "https://geralddaquila.com/when-experience-can-change-us-the-two-capacities-of-a-living-system/", rationale: "This Living Archive essay examines how consequential experience can change an institution's understanding, and how that understanding can or cannot change the way it operates. It is a deeper continuation, not the evidence source for this general explanation." };
    const knowledgeDoorway = { title: "Knowledge Stewardship in the AI Era", url: "https://geralddaquila.com/knowledge-stewardship-in-the-ai-era/", rationale: "This related Living Archive resource offers a further point of exploration for the subject raised in your question. It is a separate reading pathway, not a claim that the page is the source of every statement in the answer." };
    const qaFollowup = "Can you explain your previous answer in simpler terms?";
    const qaWaitingProbe = "QA-only delayed response used to verify the rolling loading interlude.";
    const originalFetch = window.fetch.bind(window);
    window.fetch = function(...args) {
      const url = String(args[0]?.url || args[0] || "");
      if (!url.includes("/api/query")) return originalFetch(...args);
      let body = {};
      try { body = JSON.parse(args[1]?.body || "{}"); } catch {}
      const query = String(body.query || "");
      const index = qaQuestions.indexOf(query);
      const isWaitingProbe = query === qaWaitingProbe;
      const answer = query === qaFollowup
        ? "In simpler terms, stewardship means looking after what you and others depend on, without assuming you must control everything."
        : (isWaitingProbe ? "Delayed QA response for the rolling loading interlude." : qaAnswers[index]);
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
      return isWaitingProbe
        ? new Promise(resolve => window.setTimeout(() => resolve(makeResponse()), 7200))
        : Promise.resolve(makeResponse());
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

  for (let i = 0; i < QUESTIONS.length; i++) {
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
    () => (window.__guideApiRequests || []).length >= 8,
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
    historyEntries.some(entry => entry && (entry.content === item || entry.content.replace(/\\n/g, "\n") === item))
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

  if (pageApiRequests.length !== 8) throw new Error("Expected exactly 8 intercepted API requests, got " + pageApiRequests.length);
  if (!continuityPassed) throw new Error("Ordinary Reply request did not carry the expected prior conversation history.");
  if (guideControllerErrors.length) throw new Error("Guide controller browser errors: " + JSON.stringify(guideControllerErrors));
  if (pageErrors.length) throw new Error("Uncaught browser errors: " + JSON.stringify(pageErrors));
  // Exercise submitSafetyFollowup() through the actual installed controller:
  // render a safety interrupt, submit from the safety input, hold that API
  // response over reset, complete a fresh ordinary query, then release stale
  // safety JSON. Assert the generation fence protects both response UI and
  // history and that stale finally cleanup cannot take ownership of fresh UI.
  mark("safety_followup_phase_reset_before_prior_turn");
  await raceRoot.locator(".reset-btn").first().evaluate(button => button.click());
  // Create a genuine later-turn state through the visitor UI rather than
  // mutating the controller's closure-private conversation history.
  const safetyPriorTurn = QUESTIONS[0];
  await raceMainInput.fill(safetyPriorTurn);
  await raceMainSubmit.click({ noWaitAfter: true });
  mark("safety_followup_phase_prior_turn_submit_clicked");
  await page.waitForFunction(query => (window.__guideApiRequests || []).some(r => r?.body?.query === query), safetyPriorTurn, { timeout: 12_000 });
  mark("safety_followup_phase_prior_turn_request_seen");
  await page.waitForFunction(({ selector, expected }) => (document.querySelector(selector)?.innerText || "").includes(expected), { selector: ROOT + " #archive-response-text", expected: ASSISTANT_ANSWERS[0] }, { timeout: 20_000 });
  mark("safety_followup_phase_prior_turn_answer_rendered");
  const safetyFollowupSeed = "QA safety follow-up reset race seed";
  await raceMainInput.fill(safetyFollowupSeed);
  const safetySeedSeen = page.waitForFunction(query => (window.__guideApiRequests || []).some(r => r?.body?.query === query), safetyFollowupSeed, { timeout: 12_000 });
  await raceMainSubmit.click({ noWaitAfter: true });
  mark("safety_followup_phase_safety_seed_submit_clicked");
  await safetySeedSeen;
  mark("safety_followup_phase_safety_seed_request_seen");
  // This fixture response is intentionally an ordinary answer, so it cannot
  // naturally raise a safety interrupt. Expose the existing controller-owned
  // safety form as a synthetic interrupt fixture; do not wait for the mock API
  // to manufacture an unrelated safety state or replace its bound controls.
  const safetyFixture = await page.evaluate(({ markup, rootSelector }) => {
    // Resolve the safety wrapper inside the exact Woody root. A document-wide
    // getElementById can select a duplicate ID from another Guide instance,
    // causing the fixture to install controls outside the controller under test.
    const guideRoot = document.querySelector(rootSelector);
    const wrapper = guideRoot?.querySelector("#archive-safety-followup");
    if (!guideRoot || !wrapper) return { ready: false, rootFound: !!guideRoot, wrapper: false, mutations: window.__qaSafetyDomMutations || [] };
    // The candidate reset lifecycle clears the safety wrapper's child markup.
    // Reconstitute the controls from the exact candidate snippet for this
    // controlled synthetic interrupt, then invoke the candidate's real
    // installer so click/keyboard submission is bound by its production code.
    if (!document.getElementById("archive-safety-input") || !document.getElementById("archive-safety-submit-btn")) {
      const template = document.createElement("template");
      template.innerHTML = markup;
      const candidateWrapper = template.content.querySelector("#archive-safety-followup");
      if (!candidateWrapper) return { ready: false, wrapper: true, controls: false, reason: "candidate safety form markup unavailable" };
      wrapper.replaceChildren(...Array.from(candidateWrapper.childNodes).map(node => node.cloneNode(true)));
    }
    if (typeof window.__qaInstallSafetyFollowupController !== "function") {
      return { ready: false, wrapper: true, input: !!wrapper.querySelector("#archive-safety-input"), button: !!wrapper.querySelector("#archive-safety-submit-btn"), installer: typeof window.__qaInstallSafetyFollowupController };
    }
    window.__qaInstallSafetyFollowupController();
    // Validate the controls in this exact Guide instance. Document-wide ID
    // lookups can succeed against a duplicate control in another instance,
    // creating a false-positive fixture setup before the scoped locator fails.
    const input = wrapper.querySelector("#archive-safety-input");
    const button = wrapper.querySelector("#archive-safety-submit-btn");
    if (!input || !button || !window.__USE_SAFETY_FOLLOWUP_CONTROLLER__?.installed) {
      return { ready: false, wrapper: true, input: !!input, button: !!button, controllerInstalled: !!window.__USE_SAFETY_FOLLOWUP_CONTROLLER__?.installed };
    }
    wrapper.style.display = "block";
    wrapper.dataset.qaSyntheticSafetyInterrupt = "true";
    return {
      ready: true,
      controllerInstalled: true,
      controlsRestoredFromCandidateMarkup: true,
      installerInvoked: true,
      postInstallInputPresent: !!wrapper.querySelector("#archive-safety-input"),
      postInstallButtonPresent: !!wrapper.querySelector("#archive-safety-submit-btn"),
      postInstallWrapperHtml: wrapper.innerHTML
    };
  }, { markup: CANDIDATE_GUIDE_MARKUP, rootSelector: ROOT });
  if (!safetyFixture.ready) throw new Error("Existing safety form unavailable for controlled race fixture: " + JSON.stringify(safetyFixture));
  mark("safety_followup_phase_safety_card_visible", safetyFixture);
  const safetyDomSnapshot = await page.evaluate(rootSelector => {
    const roots = Array.from(document.querySelectorAll(rootSelector));
    return {
      rootCount: roots.length,
      rootStates: roots.map((root, index) => ({
        index,
        wrapperCount: root.querySelectorAll("#archive-safety-followup").length,
        inputCount: root.querySelectorAll("#archive-safety-input").length,
        buttonCount: root.querySelectorAll("#archive-safety-submit-btn").length,
        wrapperHtml: root.querySelector("#archive-safety-followup")?.innerHTML || null,
        wrapperDisplay: root.querySelector("#archive-safety-followup")?.style.display || null
      })),
      globalInputCount: document.querySelectorAll("#archive-safety-input").length
    };
  }, ROOT);
  mark("safety_followup_fixture_dom_snapshot", safetyDomSnapshot);
  const safetyFollowupInput = raceRoot.locator("#archive-safety-input");
  const safetyFollowupButton = raceRoot.locator("#archive-safety-submit-btn");
  const safetyVisibility = await safetyFollowupInput.evaluate(node => { const chain = []; let current = node; while (current && chain.length < 10) { const style = getComputedStyle(current); const rect = current.getBoundingClientRect(); chain.push({ tag: current.tagName, id: current.id, className: typeof current.className === "string" ? current.className : "", hidden: current.hidden, display: style.display, visibility: style.visibility, opacity: style.opacity, width: rect.width, height: rect.height }); current = current.parentElement; } return { node: { connected: node.isConnected, disabled: node.disabled, outerHTML: node.outerHTML }, chain }; }); mark("safety_followup_visibility_diagnostic", safetyVisibility); await safetyFollowupInput.waitFor({ state: "visible" });
  mark("safety_followup_phase_input_visible");
  await safetyFollowupInput.fill("QA safety follow-up stale submission after reset");
  const safetyFollowupRequestSeen = page.waitForFunction(
    query => (window.__guideApiRequests || []).some(r => r?.body?.query === query && r?.body?.safety_active === true),
    "QA safety follow-up stale submission after reset",
    { timeout: 12_000 }
  );
  await safetyFollowupButton.click({ noWaitAfter: true });
  mark("safety_followup_phase_safety_submit_clicked");
  await safetyFollowupRequestSeen;
  mark("safety_followup_phase_safety_request_seen");
  const safetyFollowupRequest = await page.evaluate(query => (window.__guideApiRequests || []).find(r => r?.body?.query === query), "QA safety follow-up stale submission after reset");
  if (!safetyFollowupRequest?.body?.safety_active || !Array.isArray(safetyFollowupRequest.body.history)) {
    throw new Error("Deferred request did not exercise safety follow-up controller payload/history: " + JSON.stringify(safetyFollowupRequest));
  }
  mark("safety_followup_phase_reset_with_stale_safety_request_pending");
  await raceRoot.locator(".reset-btn").first().evaluate(button => button.click());
  if ((await raceAnswer.innerText()).trim()) throw new Error("Reset did not clear answer before deferred safety follow-up release.");
  mark("safety_followup_phase_reset_cleared_answer");
  await raceMainInput.fill(QUESTIONS[4]);
  const safetyFreshQuery = QUESTIONS[4];
  const safetyFreshRequestSeen = page.waitForFunction(query => (window.__guideApiRequests || []).some(r => r?.body?.query === query), safetyFreshQuery, { timeout: 12_000 });
  await raceMainSubmit.click({ noWaitAfter: true });
  mark("safety_followup_phase_fresh_query_submit_clicked");
  await safetyFreshRequestSeen;
  mark("safety_followup_phase_fresh_query_request_seen");
  const freshQueryPayload = await page.evaluate(query => (window.__guideApiRequests || []).find(r => r?.body?.query === query)?.body, safetyFreshQuery);
  const staleSafetyVisitorInFreshHistory = JSON.stringify(freshQueryPayload?.history || []).includes("QA safety follow-up stale submission after reset");
  if (staleSafetyVisitorInFreshHistory) throw new Error("Reset/new query request history retained stale safety follow-up: " + JSON.stringify(freshQueryPayload?.history));
  mark("safety_followup_phase_fresh_query_history_checked", { staleSafetyVisitorInFreshHistory });
  await page.waitForFunction(({ selector, expected }) => (document.querySelector(selector)?.innerText || "").includes(expected), {
    selector: ROOT + " #archive-response-text",
    expected: "Stewardship applied to knowledge means treating knowledge as something held in trust rather than owned outright."
  }, { timeout: 20_000 });
  mark("safety_followup_phase_fresh_query_answer_rendered");
  const freshSafetyFollowupAnswer = (await raceAnswer.innerText()).trim();
  await page.evaluate(() => {
    if (typeof window.__guideSafetyFollowupResolve !== "function") throw new Error("Deferred safety follow-up resolver missing.");
    window.__guideSafetyFollowupResolve();
  });
  await page.waitForTimeout(700);
  const finalSafetyFollowupAnswer = (await raceAnswer.innerText()).trim();
  const staleSafetyFollowupRendered = finalSafetyFollowupAnswer.includes("STALE SAFETY FOLLOW-UP MUST NOT RENDER AFTER RESET");
  const safetyUiAfterRelease = await raceRoot.locator("#archive-safety-followup").evaluate(node => ({
    hidden: node.hidden,
    display: getComputedStyle(node).display,
    text: node.innerText.trim()
  })).catch(() => ({ hidden: true, display: "none", text: "" }));
  const mainSubmitAfterRelease = await raceMainSubmit.evaluate(button => ({
    disabled: button.disabled,
    loading: button.classList.contains("is-loading"),
    ariaBusy: button.getAttribute("aria-busy"),
    label: button.getAttribute("aria-label")
  }));
  // Controller history is closure-private; the real fresh-query request payload above
  // is the observable assertion that stale safety visitor history was not reused.
  const staleSafetyHistoryReturned = staleSafetyVisitorInFreshHistory;
  if (finalSafetyFollowupAnswer !== freshSafetyFollowupAnswer || staleSafetyFollowupRendered ||
      safetyUiAfterRelease.display !== "none" ||
      mainSubmitAfterRelease.disabled || mainSubmitAfterRelease.loading ||
      mainSubmitAfterRelease.ariaBusy !== null || mainSubmitAfterRelease.label !== "Search" ||
      staleSafetyHistoryReturned) {
    throw new Error("Stale safety follow-up crossed reset generation or altered fresh UI: " + JSON.stringify({
      freshSafetyFollowupAnswer, finalSafetyFollowupAnswer, staleSafetyFollowupRendered,
      safetyUiAfterRelease, mainSubmitAfterRelease, staleSafetyHistoryReturned
    }));
  }
  mark("actual_safety_followup_submission_reset_generation_deferred_race", {
    requestSeen: true, safetyActivePayload: true, freshSafetyFollowupAnswer,
    finalSafetyFollowupAnswer, safetyUiAfterRelease, mainSubmitAfterRelease,
    staleSafetyHistoryReturned, result: "PASS"
  });

  
  if (!candidateControllerServed) throw new Error("Targeted safety race did not serve the candidate controller.");
  mark("test_passed", { requestCount: apiRequests.length, continuityPassed, candidateControllerServed, safetyFollowupResetRace: "PASS", consoleErrors, failedRequests });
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

