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
      if (url.includes("/wp-json/living-archive/emergency/v1/resolve")) {
        window.__emergencyRequests = (window.__emergencyRequests || 0) + 1;
        return new Promise(resolve => {
          window.__resolveEmergency = () => resolve(window.__mockResponse({
            ok:true,
            location:{country:{value:"PH"}},
            selection:{selection_status:"SELECTED",primary:{number:"911",display_name:"Emergency support"}},
            presentation:{supporting_text:"Verified support."}
          }));
        });
      }
      if (!url.includes("/api/query")) return nativeFetch(input, init);
      window.__queryCalls += 1;
      const n = window.__queryCalls;
      let parsedBody = null;
      try { parsedBody = JSON.parse(init?.body || "{}"); } catch (_) {}
      window.__queryRequests.push({n, body:parsedBody});
      const queryText = String(parsedBody?.query || "");
      if (queryText === "I need urgent support") return Promise.resolve(window.__mockResponse({
        ok:true, query:queryText, intent:"SAFETY_INTERRUPT",
        safety_message:"Let's focus on your immediate safety.",
        safety_question:"Have you moved away from anything you could use to hurt yourself?",
        safety_state:"acute", safety_resources:[]
      }));
      if (queryText === "Fresh after reset") return Promise.resolve(window.__mockResponse({
        ok:true,query:queryText,response:"Fresh ordinary response after reset."
      }));
      return Promise.resolve(window.__mockResponse({ok:true,response:"Unexpected extra request"}));
    };
  });

  // Exercise the actual staged safety UI and its pending emergency lookup.
  await page.locator(root+" #archive-query-input").fill("I need urgent support");
  await page.locator(root+" #archive-submit-btn").click();
  await page.locator(root+" #archive-safety-yes").waitFor({state:"visible"});
  await page.locator(root+" #archive-safety-yes").click();
  await page.waitForFunction(() => typeof window.__resolveEmergency === "function");

  // Reset while the actual visitor-facing emergency-location lookup is pending.
  await page.locator(root+" .reset-btn").evaluate(button => button.click());
  await page.waitForFunction(() => {
    const response = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-text");
    const safety = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-safety-followup");
    return response && response.innerHTML === "" && safety && safety.style.display === "none";
  });
  await page.evaluate(() => window.__resolveEmergency());
  await page.waitForTimeout(700);

  assert.equal(await page.locator(root+" #archive-response-text").innerText(), "",
    "late emergency lookup must not republish response after reset");
  assert.equal(await page.locator(root+" #archive-safety-followup").evaluate(el=>el.innerText.includes("Emergency support")), false,
    "late emergency lookup must not recreate safety resources after reset");
  const requestTrace = await page.evaluate(() => ({
    queries: window.__queryRequests,
    emergencyRequests: window.__emergencyRequests || 0
  }));
  assert.ok(requestTrace.queries.length >= 1, "initial safety query should have started");
  assert.ok(requestTrace.emergencyRequests >= 1, "actual staged safety UI should start emergency lookup");

  // A new ordinary query must still work after the stale emergency lookup.
  await page.locator(root+" #archive-query-input").fill("Fresh after reset");
  await page.locator(root+" #archive-submit-btn").click();
  await page.locator(root+" #archive-response-text").getByText("Fresh ordinary response after reset.").waitFor();
  assert.deepEqual(errors, [], "browser page should have no uncaught JS errors");
  console.log("PASS: delayed visitor-facing emergency lookup discarded after reset; fresh ordinary query renders", JSON.stringify(requestTrace));
} finally { await browser.close(); }
