import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { chromium } from "playwright";

const markup = readFileSync("wordpress/guide/woody-snippet-76926-universal.html", "utf8")
  .replace(/<script\s+defer\s+src="https:\/\/geralddaquila\.com\/wp-content\/plugins\/living-archive-answer-doorway-standard\/assets\/guide-controller-v489\.335\.js[^"]*"[^>]*><\/script>/i, "");
const css = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.css", "utf8");
const helper = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.js", "utf8");
const controller = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8");
const root = ".archive-stage-wrapper[data-guide-instance='woody']";
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();
page.setDefaultTimeout(10000);

function mockResponse(data) {
  const body = JSON.stringify(data);
  return { ok:true, status:200, json:()=>Promise.resolve(JSON.parse(body)), clone:()=>({json:()=>Promise.resolve(JSON.parse(body))}) };
}
const errors = [];
page.on("pageerror", e => errors.push(e.message));
page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });

try {
  await page.setContent("<!doctype html><html><head><meta charset='utf-8'></head><body>" + markup + "</body></html>");
  await page.addStyleTag({content:css});
  await page.addScriptTag({content:helper});
  await page.addScriptTag({content:controller});
  await page.evaluate(() => {
    window.__queryCalls = 0;
    window.__queryRequests = [];
    window.__mockResponse = function(data) {
      const body = JSON.stringify(data);
      return {
        ok: true,
        status: 200,
        json: () => Promise.resolve(JSON.parse(body)),
        clone: () => ({ json: () => Promise.resolve(JSON.parse(body)) })
      };
    };
    const nativeFetch = window.fetch.bind(window);
    window.fetch = function(input, init) {
      const url = String(input?.url || input || "");
      if (!url.includes("/api/query")) return nativeFetch(input, init);
      window.__queryCalls += 1;
      const n = window.__queryCalls;
      let parsedBody = null;
      try { parsedBody = JSON.parse(init?.body || "{}"); } catch (_) {}
      window.__queryRequests.push({n, body:parsedBody});
      const queryText = String(parsedBody?.query || "");
      const safety = {
        ok:true, query:queryText,
        intent:"SAFETY_INTERRUPT", safety_message:"Let's focus on your immediate safety.",
        safety_question:"Are you in immediate danger right now?",
        safety_state:"acute_followthrough", safety_release_ready:false, safety_resources:[]
      };
      if (queryText === "I need urgent support") return Promise.resolve(window.__mockResponse(safety));
      if (parsedBody?.safety_active === true) return new Promise(resolve => {
        window.__resolveSafetyFollowup = () => resolve({
          ok:true, status:200,
          json:()=>Promise.resolve({
            ok:true, intent:"SAFETY_INTERRUPT",
            safety_message:"Stale safety follow-up must not appear after reset.",
            safety_question:"Stale question must not appear after reset.",
            safety_state:"acute_followthrough", safety_release_ready:false, safety_resources:[]
          }),
          clone:()=>({json:()=>Promise.resolve({
            ok:true, intent:"SAFETY_INTERRUPT",
            safety_message:"Stale safety follow-up must not appear after reset.",
            safety_question:"Stale question must not appear after reset.",
            safety_state:"acute_followthrough", safety_release_ready:false, safety_resources:[]
          })})
        });
      });
      if (queryText === "Fresh after reset") return Promise.resolve(window.__mockResponse({ok:true,query:queryText,response:"Fresh ordinary response after reset."}));
      return Promise.resolve(window.__mockResponse({ok:true,response:"Unexpected extra request"}));
    };
  });

  // First safety request establishes the real visitor safety form.
  await page.locator(root+" #archive-query-input").fill("I need urgent support");
  await page.locator(root+" #archive-submit-btn").click();
  // The live safety overlay owns the visible first-turn presentation; expose
  // the underlying follow-up form in the fixture to exercise its real bound
  // submit handler without bypassing submitSafetyFollowup itself.
  await page.locator(root+" #archive-safety-followup").evaluate(el => { el.style.display = "block"; });
  await page.locator(root+" #archive-safety-input").evaluate(el => { el.style.display = "block"; el.disabled = false; });
  await page.locator(root+" #archive-safety-submit-btn").evaluate(el => { el.style.display = "inline-block"; el.disabled = false; });
  await page.locator(root+" #archive-safety-input").fill("I am still in danger and need help.");
  await page.locator(root+" #archive-safety-submit-btn").click();
  await page.waitForFunction(() => typeof window.__resolveSafetyFollowup === "function");

  // Reset while the actual safety-follow-up /api/query request is pending.
  await page.locator(root+" .reset-btn").evaluate(button => button.click());
  await page.waitForFunction(() => {
    const response = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-text");
    const safety = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-safety-followup");
    return response && response.innerHTML === "" && safety && safety.style.display === "none";
  });
  await page.evaluate(() => window.__resolveSafetyFollowup());
  await page.waitForTimeout(150);

  assert.equal(await page.locator(root+" #archive-response-text").innerText(), "",
    "stale safety follow-up must not republish response after reset");
  assert.equal(await page.locator(root+" #archive-safety-followup").evaluate(el=>el.style.display), "none",
    "stale safety follow-up must not recreate safety question");
  const requestTrace = await page.evaluate(() => window.__queryRequests);
  assert.ok(requestTrace.length >= 2,
    "initial safety request and one safety follow-up should have started before reset");
  assert.ok(requestTrace.some(entry => entry.body && entry.body.safety_active === true),
    "the delayed request must be an actual safety follow-up request");

  // A new ordinary query must still work after the stale safety completion.
  await page.locator(root+" #archive-query-input").fill("Fresh after reset");
  await page.locator(root+" #archive-submit-btn").click();
  await page.waitForTimeout(500);
  const freshDiagnostic = await page.evaluate(() => ({
    requests: window.__queryRequests,
    response: document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-text")?.innerText,
    submitDisabled: document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-submit-btn")?.disabled,
    safetyActive: window.guideSafetyActive
  }));
  freshDiagnostic.errors = errors.slice();
  assert.ok(String(freshDiagnostic.response || "").includes("Fresh ordinary response after reset."),
    "fresh ordinary query did not render after stale completion: " + JSON.stringify(freshDiagnostic));
  assert.deepEqual(errors, [], "browser page should have no uncaught JS errors");
  console.log("PASS: delayed safety follow-up response discarded after reset; fresh ordinary query renders", JSON.stringify(requestTrace));
} finally { await browser.close(); }
