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
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(JSON.parse(body)),
    clone: () => ({json: () => Promise.resolve(JSON.parse(body))})
  };
}
const errors = [];
page.on("pageerror", e => errors.push(e.message));
page.on("console", m => { if (m.type() === "error") { errors.push(m.text()); } });
page.on("pageerror", e => { errors.push(e.message); });

try {
  await page.setContent("<!doctype html><html><head><meta charset='utf-8'></head><body>" + markup + "</body></html>");
  await page.addStyleTag({content:css});
  await page.addScriptTag({content:helper});
  await page.addScriptTag({content:controller});
  await page.evaluate(() => {
    function mockResponse(data) {
      const body = JSON.stringify(data);
      return { ok:true, status:200, json:()=>Promise.resolve(JSON.parse(body)), clone:()=>({json:()=>Promise.resolve(JSON.parse(body))}) };
    }
    window.__fetchTrace = [];
    const nativeFetch = window.fetch.bind(window);
    window.fetch = function(input, init) {
      const url = String(input?.url || input || "");\n      window.__fetchTrace.push({url,method:init?.method||input?.method||'GET',body:init?.body||null});
      if (url.includes("/wp-json/living-archive/emergency/v1/resolve")) {
        window.__resolverCalls = (window.__resolverCalls || 0) + 1;
        if (window.__resolverCalls === 1) return Promise.resolve(mockResponse({location:{country:{value:"PH"}}}));
        return new Promise(resolve => {
          window.__resolveSafety = () => resolve(mockResponse({
            selection_status:"SELECTED",
            selection:{selection_status:"SELECTED",primary:{display_name:"Stale verified support",number:"988",service_types:["crisis"],presentation_priority:1,_verification:{status:"verified",source:"registry"}}}
          }));
        });
      }
      if (!url.includes("/api/query")) return nativeFetch(input, init);
      window.__calls = (window.__calls || 0) + 1;
      const n = window.__calls;
      const data = n === 1 ? {
        ok:true, query:"I need urgent support",
        intent:"SAFETY_INTERRUPT", safety_message:"Let's focus on your immediate safety.",
        safety_question:"Are you in immediate danger right now?",
        safety_state:"acute_followthrough", safety_release_ready:false, safety_resources:[]
      } : {ok:true,query:"Fresh after reset",response:"Fresh ordinary response after reset."};
      return Promise.resolve(mockResponse(data));
    };
  });

  await page.locator(root+" #archive-query-input").fill("I need urgent support");
  await page.locator(root+" #archive-submit-btn").click();
  await page.locator(root+" #archive-safety-yes").waitFor({state:"visible"}).catch(async error => {
    const diagnostic = await page.evaluate(() => ({
      response: document.querySelector("#archive-response-text")?.innerText,
      box: document.querySelector("#archive-response-box")?.innerHTML,
      query: document.querySelector("#archive-query-input")?.value,
      submitDisabled: document.querySelector("#archive-submit-btn")?.disabled,
      historySymbols: Object.keys(window).filter(k => /history|safety|request/i.test(k)),
      fetchTrace: window.__fetchTrace || [],
      consoleErrors: window.__qaConsoleErrors || []
    }));
    console.error("SAFETY_CARD_DIAGNOSTIC", JSON.stringify(diagnostic));
    throw error;
  });
  await page.locator(root+" #archive-safety-yes").click();
  await page.locator(root+" #archive-ei-country-yes").waitFor({state:"visible"});
  await page.locator(root+" #archive-ei-country-yes").click();
  await page.waitForFunction(() => typeof window.__resolveSafety === "function");
  // Safety mode deliberately hides ordinary response controls. Invoke the
  // controller reset handler directly to exercise reset-generation invalidation.
  await page.evaluate(() => document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] .reset-btn").click());
  await page.locator(root+" #archive-query-input").waitFor({state:"visible"});
  await page.evaluate(() => window.__resolveSafety());
  await page.waitForTimeout(150);
  assert.equal(await page.locator(root+" #archive-response-text").innerText(),"",
    "stale safety follow-up must not republish response after reset");
  assert.equal(await page.locator(root+" #archive-safety-followup").evaluate(el=>el.style.display),"none",
    "stale safety follow-up must not recreate safety question");
  assert.equal(await page.locator(root+" #archive-safety-resources").evaluate(el=>el.style.display),"none",
    "stale safety follow-up must not republish resources");
  await page.locator(root+" #archive-query-input").fill("Fresh after reset");
  await page.locator(root+" #archive-submit-btn").click();
  await page.locator(root+" #archive-response-text").getByText("Fresh ordinary response after reset.").waitFor();
  assert.deepEqual(errors,[],"browser page should have no uncaught JS errors");
  console.log("PASS: delayed emergency-resource resolver discarded after reset; fresh ordinary query renders");
} finally { await browser.close(); }
