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
let resolveFollowup;
let calls = 0;
const errors = [];
page.on("pageerror", error => errors.push(error.message));
page.on("console", message => { if (message.type() === "error") errors.push("console: " + message.text()); });

try {
  await page.setContent("<!doctype html><html><head><meta charset='utf-8'></head><body>" + markup + "</body></html>");
  await page.addStyleTag({ content: css });
  await page.addScriptTag({ content: helper });
  await page.addScriptTag({ content: controller });

  await page.evaluate(() => {
    const nativeFetch = window.fetch.bind(window);
    window.fetch = function(input, init) {
      if (!String(input?.url || input || "").includes("/api/query")) return nativeFetch(input, init);
      const payload = JSON.parse(init?.body || "{}");
      window.__qaCalls = (window.__qaCalls || 0) + 1;
      const ordinal = window.__qaCalls;
      if (ordinal === 2) {
        return new Promise(resolve => {
          window.__qaResolveFollowup = () => resolve({
            ok: true, status: 200,
            json: () => Promise.resolve({ok:true, response:"Stale follow-up answer should never be rendered."}), clone: () => ({json: () => Promise.resolve({ok:true, response:"Stale follow-up answer should never be rendered."})})
          });
        });
      }
      const answer = ordinal === 1
        ? "Here is an initial answer. What would you like to explore next?"
        : "Fresh request succeeded after reset.";
      return Promise.resolve({
        ok:true, status:200,
        json:() => Promise.resolve({ok:true, query:payload.query, response:answer}), clone:() => ({json:() => Promise.resolve({ok:true, query:payload.query, response:answer})})
      });
    };
  });

  const form = page.locator(root + " #archive-search-form");
  await form.locator("#archive-query-input").fill("Initial query");
  await form.locator("#archive-submit-btn").click();
  const initialResponse = page.locator(root + " #archive-response-text");
  await initialResponse.waitFor({state:"visible"});
  await page.waitForFunction(() => {
    const el = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-response-text");
    return el && el.innerText.includes("Here is an initial answer.");
  }).catch(async error => {
    throw new Error("Initial response did not render. responseText=" + await initialResponse.innerText() + "; browserErrors=" + errors.join(" | ") + "; " + error.message);
  });
  await page.locator(root + " #archive-ordinary-followup").waitFor({state:"visible"});
  const followup = page.locator(root + " #archive-ordinary-followup");
  await followup.locator("#archive-ordinary-followup-input").fill("Delayed follow-up");
  await followup.locator("#archive-ordinary-followup-submit").click();
  await page.waitForFunction(() => typeof window.__qaResolveFollowup === "function");

  const reset = page.locator(root + " .reset-btn");
  await reset.waitFor({state:"visible"});
  await reset.click();
  await page.locator(root + " #archive-query-input").waitFor({state:"visible"});
  await page.evaluate(() => window.__qaResolveFollowup());
  await page.waitForTimeout(150);

  assert.equal(await page.locator(root + " #archive-response-text").innerText(), "",
    "stale follow-up must not republish response after reset");
  assert.equal(await page.locator(root + " #archive-ordinary-followup").count(), 0,
    "stale follow-up must not recreate reply form");
  assert.equal(await page.locator(root + " #archive-response-controls").evaluate(el => el.style.display), "none",
    "reset controls should remain hidden");

  await page.locator(root + " #archive-query-input").fill("Fresh query after reset");
  await page.locator(root + " #archive-submit-btn").click();
  await page.locator(root + " #archive-response-text").getByText("Fresh request succeeded after reset.").waitFor();
  assert.deepEqual(errors, [], "browser page should have no uncaught JS errors");
  console.log("PASS: delayed ordinary follow-up discarded after real reset; fresh query renders");
} finally {
  await browser.close();
}
