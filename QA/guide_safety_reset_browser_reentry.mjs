import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { chromium } from "playwright";

const markup = readFileSync("wordpress/guide/woody-snippet-76926-universal.html", "utf8");
const css = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.css", "utf8");
const helper = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.js", "utf8");
const controller = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8");
const rootSelector = ".archive-stage-wrapper[data-guide-instance='woody']";

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();
page.setDefaultTimeout(8000);
let resolveEmergency;
const pageErrors = [];
page.on("pageerror", error => pageErrors.push(error.message));

try {
  await page.setContent("<!doctype html><html><head><meta charset='utf-8'></head><body>" + markup + "</body></html>");
  await page.evaluate(() => {
  
      const nativeFetch = window.fetch.bind(window);
      window.__qaEmergencyPending = false;
      window.__qaQueryCalled = false;
      window.__qaErrors = [];
      window.fetch = function(input, init) {
        const url = String(input?.url || input || "");
        if (url.includes("/api/query")) {
          window.__qaQueryCalled = true;
          const body = JSON.parse(init?.body || "{}");
          return Promise.resolve({
            ok: true, status: 200,
            json: () => Promise.resolve({
              ok: true, query: body.query, intent: "SAFETY_INTERRUPT",
              safety_message: "I’m glad you reached out. Let’s focus on immediate safety.",
              safety_question: "Are you safe right now?",
              safety_state: "acute",
              response: "Safety support response"
            }),
            clone() { return this; }
          });
        }
        if (url.includes("/wp-json/living-archive/emergency/v1/resolve")) {
          window.__qaEmergencyPending = true;
          return new Promise(resolve => { window.__qaResolveEmergency = resolve; });
        }
        return nativeFetch(input, init);
      };
  
  });
  await page.addStyleTag({ content: css });
  await page.addScriptTag({ content: helper });
  await page.addScriptTag({ content: controller });
  const root = page.locator(rootSelector);
  await root.waitFor({ state: "attached" });
  // Wait for the production controller to bind its real submit listener before interaction.
  await page.waitForFunction(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    const form = root && root.querySelector("#archive-search-form");
    return form && form.dataset.useGuideControllerInstalled === "v489.335-inline-ordered-list-normalization" && root.__USE_GUIDE_FRONTEND_CONTROLLER__;
  });
  await root.locator("#archive-query-input").fill("I may hurt myself and need immediate help");
  await root.locator("#archive-submit-btn").click();
  // Safety Yes/No card is installed asynchronously by the production controller callback.
  await page.waitForTimeout(700);
  const debug = await page.evaluate(() => ({ queryCalled: window.__qaQueryCalled, response: document.querySelector("#archive-response-text")?.innerText, card: document.querySelector("#archive-safety-followup")?.innerHTML, errors: window.__qaErrors, controller: document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']")?.__USE_GUIDE_FRONTEND_CONTROLLER__, buttonDisabled: document.querySelector("#archive-submit-btn")?.disabled, input: document.querySelector("#archive-query-input")?.value }));
  console.log("DEBUG SAFETY SUBMISSION", JSON.stringify(debug));
  assert.equal(debug.queryCalled, true, "Guide submit should reach mocked USE fetch");
  await page.waitForFunction(() => document.querySelector("#archive-safety-yes") !== null, { timeout: 12000 });
  const yes = root.locator("#archive-safety-yes");
  await yes.waitFor({ state: "visible", timeout: 5000 });
  await yes.click();
  await page.waitForFunction(() => window.__qaEmergencyPending === true);

  // Exercise the actual Guide reset control, not a test-only generation bump.
  await root.locator(".reset-btn").first().evaluate(button => button.click());
  const safetyCard = root.locator("#archive-safety-followup");
  await page.waitForFunction(() => {
    const node = document.querySelector("#archive-safety-followup");
    return node && node.innerHTML === "" && node.style.display === "none";
  });
  const resolve = await page.evaluate(() => window.__qaResolveEmergency);
  assert.equal(typeof resolve, "function", "mock emergency response is still held pending");
  await page.evaluate(() => window.__qaResolveEmergency({
    ok: true, status: 200,
    json: () => Promise.resolve({
      location: { country: { value: "PH" } },
      selection: { primary: { number: "mock-number", display_name: "Mock support" } },
      presentation: { supporting_text: "Mock result only" }
    })
  }));
  await page.waitForTimeout(100);
  assert.equal(await safetyCard.evaluate(node => node.innerHTML), "", "late emergency result must not repopulate reset safety card");
  assert.equal(await safetyCard.evaluate(node => node.style.display), "none", "late emergency result must not reopen reset safety card");
  assert.equal(await root.locator("#archive-response-text").innerText(), "", "reset response area remains empty after stale lookup");
  assert.deepEqual(pageErrors, [], "browser page should remain free of uncaught errors");
  console.log("PASS: actual Guide safety Yes callback -> pending mocked emergency lookup -> actual reset control -> late lookup remains inert");
  console.log("LIMIT: local candidate DOM/controller; emergency and answer endpoints mocked; no live provider/backend or WordPress deployment tested.");
} finally {
  await browser.close();
}
