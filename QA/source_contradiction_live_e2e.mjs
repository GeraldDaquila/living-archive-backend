import { chromium } from "playwright";

const GUIDE_URL = "https://geralddaquila.com/the-guide-find-your-way2/?qa_live=source-contradiction-20261129";
const PRIMARY_API_ORIGIN = "https://living-archive-backend.onrender.com";
const MIRROR_API_ORIGIN = "https://living-archive-backend-mirror.onrender.com";
const USE_API_ORIGIN = (process.env.USE_API_ORIGIN || PRIMARY_API_ORIGIN).replace(/\/+$/, "");
const QUERY = "A source appears internally inconsistent. What checks should the Guide perform before calling it a contradiction?";
const ROOT = ".archive-stage-wrapper[data-guide-instance='woody']";

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  serviceWorkers: "block",
  viewport: { width: 390, height: 844 },
  deviceScaleFactor: 2,
  isMobile: true,
  hasTouch: true
});
const page = await context.newPage();
page.setDefaultTimeout(60_000);
page.setDefaultNavigationTimeout(30_000);

const mirrorAvailableAfterUtc = "2026-12-01";
const mirrorAvailable = new Date().toISOString().slice(0, 10) >= mirrorAvailableAfterUtc;
const blockedMirrorRequests = [];
if (!mirrorAvailable) {
  await page.route(`${MIRROR_API_ORIGIN}/api/query**`, async route => {
    blockedMirrorRequests.push({ url: route.request().url(), method: route.request().method() });
    await route.abort("blockedbyclient");
  });
}
if (USE_API_ORIGIN !== PRIMARY_API_ORIGIN) {
  await page.route("**/api/query", async route => {
    const requestedUrl = route.request().url();
    const sourceOrigin = [PRIMARY_API_ORIGIN, MIRROR_API_ORIGIN].find(origin =>
      requestedUrl.startsWith(origin + "/api/query")
    );
    if (!sourceOrigin || sourceOrigin === USE_API_ORIGIN) {
      await route.continue();
      return;
    }
    const upstream = await route.fetch({ url: USE_API_ORIGIN + requestedUrl.slice(sourceOrigin.length) });
    await route.fulfill({ response: upstream });
  });
}

const apiRequests = [];
const apiResponses = [];
const pageErrors = [];
const consoleErrors = [];
page.on("request", request => {
  if (request.method() !== "POST" || !request.url().includes("/api/query")) return;
  let body = {};
  try { body = JSON.parse(request.postData() || "{}"); } catch {}
  apiRequests.push({ url: request.url(), body });
});
page.on("response", response => {
  if (!response.url().includes("/api/query")) return;
  const item = { url: response.url(), status: response.status(), payload: null, bodyReadError: null };
  apiResponses.push(item);
  item.read = response.json().then(payload => { item.payload = payload; }).catch(error => {
    item.bodyReadError = error?.message || String(error);
  });
});
page.on("pageerror", error => pageErrors.push({ name: error.name, message: error.message }));
page.on("console", message => {
  if (message.type() === "error") {
    consoleErrors.push({ text: message.text(), location: message.location()?.url || "" });
  }
});
const guideOrigin = new URL(GUIDE_URL).origin;
const appConsoleErrors = () => consoleErrors.filter(item =>
  item.location.startsWith(guideOrigin) || item.location.startsWith(USE_API_ORIGIN)
);

try {
  console.log(JSON.stringify({ stage: "source_contradiction_live_acceptance_start", query: QUERY }));
  await page.goto(GUIDE_URL, { waitUntil: "domcontentloaded" });
  await page.waitForLoadState("load").catch(() => {});
  const root = page.locator(ROOT);
  await root.waitFor({ state: "attached" });
  const input = root.locator("#archive-query-input");
  const submit = root.locator("#archive-submit-btn");
  const answer = root.locator("#archive-response-text");
  await input.waitFor({ state: "visible" });
  await submit.waitFor({ state: "visible" });
  await input.fill(QUERY);
  await submit.evaluate(element => setTimeout(() => element.click(), 0));

  await page.waitForFunction(() => {
    const node = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-text");
    return Boolean(node && (node.innerText || "").trim().length > 500);
  }, null, { timeout: 90_000 });
  await Promise.all(apiResponses.map(item => item.read));
  const matching = apiResponses.filter(item => item.payload?.query === QUERY);
  const payload = matching.find(item => item.status === 200)?.payload || null;
  const answerText = await answer.innerText();
  const diagnostics = {
    apiRequests,
    apiResponses: matching.map(item => ({
      status: item.status,
      response: item.payload?.response,
      doorwayDecision: item.payload?.doorway_decision,
      recommendation: item.payload?.recommendation,
      bodyReadError: item.bodyReadError
    })),
    answerText,
    blocks: await answer.locator(":scope > p, :scope > ol, :scope > ul, :scope > h2, :scope > h3, :scope > blockquote").count(),
    doorwayLinks: await root.locator("a.la-answer-doorway__link:visible").count(),
    pageErrors,
    consoleErrors,
    appConsoleErrors: appConsoleErrors(),
    blockedMirrorRequests
  };

  if (!apiRequests.some(item => item.body.query === QUERY)) {
    throw new Error("The real WordPress visitor UI did not submit the exact source-contradiction question. " + JSON.stringify(diagnostics));
  }
  if (!payload || typeof payload.response !== "string" || payload.response.length < 500) {
    throw new Error("No substantive 200 API answer was returned for the exact question. " + JSON.stringify(diagnostics));
  }
  const response = payload.response.toLowerCase();
  const requiredConcepts = [
    /same (?:meaning|sense|referent)|terms?.{0,80}(?:meaning|sense)/,
    /time.{0,80}scope|scope.{0,80}conditions/,
    /qualif(?:y|ies|ication)|limit(?:s|ation)?|exception/,
    /internal.{0,80}(?:external|expectation)|within the source|inside the source|external expectations?/,
    /context|reconcil|charitable reading/
  ];
  if (requiredConcepts.some(pattern => !pattern.test(response))) {
    throw new Error("The answer did not cover all five source-comparison checks. " + JSON.stringify(diagnostics));
  }
  if (!/contradiction.{0,80}establish|establish.{0,80}contradiction/.test(response) ||
      !/apparent conflict|apparent contradiction/.test(response) ||
      !/unresolved|insufficient evidence/.test(response)) {
    throw new Error("The answer did not provide the three-way decision classification. " + JSON.stringify(diagnostics));
  }
  if (!/archive material|living archive/.test(response) ||
      !/general (?:critical-reading|critical reading)|ordinary critical-reading|not (?:a specific|an established) archive procedure/.test(response)) {
    throw new Error("The answer did not distinguish Archive-grounded material from general critical-reading practice. " + JSON.stringify(diagnostics));
  }
  if (diagnostics.blocks < 4) {
    throw new Error("The mobile visitor answer collapsed into too few rendered blocks; expected readable semantic paragraphs/list items. " + JSON.stringify(diagnostics));
  }
  if (diagnostics.doorwayLinks !== 0) {
    throw new Error("A tangential or unsupported Continue Exploring doorway was rendered for this source-method question. " + JSON.stringify(diagnostics));
  }
  if (pageErrors.length || appConsoleErrors().length) {
    throw new Error("The visitor page reported application-owned browser errors during source-contradiction acceptance. " + JSON.stringify(diagnostics));
  }

  await page.screenshot({ path: "artifacts/source-contradiction-live-mobile.png", fullPage: true });
  console.log(JSON.stringify({
    stage: "source_contradiction_live_acceptance_passed",
    query: QUERY,
    response: payload.response,
    renderedBlocks: diagnostics.blocks,
    doorwayLinks: diagnostics.doorwayLinks,
    mobileViewport: { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true },
    blockedMirrorRequests,
    pageErrors,
    consoleErrors
  }));
} catch (error) {
  console.error(JSON.stringify({
    stage: "source_contradiction_live_acceptance_failed",
    message: error.message,
    apiRequests,
    apiResponses: apiResponses.map(item => ({
      status: item.status,
      payload: item.payload,
      bodyReadError: item.bodyReadError
    })),
    blockedMirrorRequests,
    pageErrors,
    consoleErrors
  }));
  process.exitCode = 1;
} finally {
  await browser.close();
}
