import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { chromium } from "playwright";

const markup = readFileSync("wordpress/guide/woody-snippet-76926-universal.html", "utf8")
  .replace(/<script\s+defer\s+src="https:\/\/geralddaquila\.com\/wp-content\/plugins\/living-archive-answer-doorway-standard\/assets\/guide-controller-v489\.335\.js[^"]*"[^>]*><\/script>/i, "");
const css = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.css", "utf8");
const helper = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.js", "utf8");
const controller = readFileSync("wordpress/living-archive-guide-v489.247-response-integrity.js", "utf8");
const root = ".archive-stage-wrapper[data-guide-instance='woody']";
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ locale: "en-PH" });
const page = await context.newPage();
page.setDefaultTimeout(10000);
const errors = [];
page.on("pageerror", e => errors.push(e.message));
page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });

try {
  await page.setContent("<!doctype html><html><head><meta charset='utf-8'></head><body>" + markup + "</body></html>");
  await page.addStyleTag({content:css});
  await page.addScriptTag({content:helper});
  await page.addScriptTag({content:controller});
  await page.evaluate(() => {
    const nativeFetch = window.fetch.bind(window);
    window.fetch = function(input, init) {
      const url = String(input?.url || input || "");
      if (url.includes("/api/query")) {
        const data = {
          intent:"SAFETY_INTERRUPT", safety_message:"Let's focus on immediate safety.",
          safety_question:"Are you in immediate danger?", safety_state:"acute",
          safety_release_ready:false, safety_location_required:true, safety_resources:[]
        };
        return Promise.resolve({ok:true,status:200,json:()=>Promise.resolve(data),clone:()=>({json:()=>Promise.resolve(data)})});
      }
      if (url.includes("/wp-json/living-archive/emergency/v1/resolve")) {
        window.__resolverCalls = (window.__resolverCalls || 0) + 1;
        window.__resolverBody = JSON.parse(init.body);
        window.__resolverPending = window.__resolverPending || [];
        return new Promise(resolve => {
          window.__resolverPending.push((payload) => resolve({ok:true,status:200,json:()=>Promise.resolve(payload || {
            selection_status:"SELECTED",
            selection:{selection_status:"SELECTED",primary:{display_name:"Verified crisis support",number:"988",service_types:["crisis"],presentation_priority:1,_verification:{status:"verified",source:"registry"}}}
          })}));
        });
      }
      return nativeFetch(input,init);
    };
  });
  await page.locator(root+" #archive-query-input").fill("Urgent safety support");
  await page.locator(root+" #archive-submit-btn").click();
  await page.locator(root + " #archive-safety-followup").waitFor({state:"visible"});
  const countryConfirm = page.locator(root + " #archive-safety-location-fields button").first();
  await countryConfirm.waitFor({state:"visible"});
  assert.match(await page.locator(root + " #archive-safety-location-fields").innerText(), /Philippines/);
  await countryConfirm.click();
  // A repeated click on the same control must not create a second resolver request.
  await countryConfirm.evaluate(button => button.click());
  await page.waitForFunction(()=>Array.isArray(window.__resolverPending) && window.__resolverPending.length === 1);
  assert.equal(await page.evaluate(()=>window.__resolverCalls),1,"country confirmation must start only one resource resolver request");
  const sent = await page.evaluate(()=>window.__resolverBody);
  assert.equal(sent.location.user_confirmation,true,"resolver request must carry visitor confirmation");
  assert.equal(sent.location.explicit_country,"Philippines","visitor-confirmed locale suggestion must be sent as explicit country");
  await page.evaluate(()=>window.__resolverPending[0]());
  await page.locator(root + " #archive-safety-resources").getByText("Verified crisis support").waitFor();
  await page.locator(root + " #archive-safety-resources").getByText("988").waitFor();
  // Start a second country lookup, reset the actual Guide, then release the
  // delayed result. The stale result must not repopulate the reset interface.
  const resetControl = page.locator(root + " #archive-response-controls .reset-btn").first();
  await resetControl.evaluate(button => button.click());
  await page.waitForFunction(() => document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-safety-followup")?.style.display === "none");
  await page.locator(root + " #archive-query-input").fill("Urgent safety support again");
  await page.locator(root + " #archive-submit-btn").click();
  await page.locator(root + " #archive-safety-followup").waitFor({state:"visible"});
  const secondConfirm = page.locator(root + " #archive-safety-location-fields button").first();
  await secondConfirm.waitFor({state:"visible"});
  await secondConfirm.click();
  await page.waitForFunction(() => Array.isArray(window.__resolverPending) && window.__resolverPending.length === 2);
  assert.equal(await page.evaluate(() => window.__resolverCalls), 2, "second confirmed country starts exactly one lookup");
  await resetControl.evaluate(button => button.click());
  await page.waitForFunction(() => document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-safety-resources")?.innerHTML === "");
  await page.evaluate(() => window.__resolverPending[1]());
  await page.waitForTimeout(150);
  assert.equal(await page.locator(root + " #archive-safety-resources").innerHTML(), "", "late country result cannot repopulate resources after reset");
  assert.equal(await page.locator(root + " #archive-safety-followup").evaluate(el => el.style.display), "none", "late country result cannot reopen safety follow-up after reset");
  // A resolver response without an authoritative SELECTED resource must fail
  // closed: no number/title is rendered and the visitor can retry.
  await page.locator(root + " #archive-query-input").fill("Urgent safety support third attempt");
  await page.locator(root + " #archive-submit-btn").click();
  await page.locator(root + " #archive-safety-followup").waitFor({state:"visible"});
  const thirdConfirm = page.locator(root + " #archive-safety-location-fields button").first();
  await thirdConfirm.waitFor({state:"visible"});
  await thirdConfirm.click();
  await page.waitForFunction(() => Array.isArray(window.__resolverPending) && window.__resolverPending.length === 3);
  await page.evaluate(() => window.__resolverPending[2]({
    selection_status:"NO_MATCH",
    selection:{selection_status:"NO_MATCH",primary:null}
  }));
  await page.waitForFunction(() => {
    const button = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody'] #archive-safety-location-fields button");
    return button && !button.disabled && button.textContent === "Find verified emergency contact";
  });
  assert.equal(await page.locator(root + " #archive-safety-resources").innerHTML(), "", "non-selected response must not render an emergency resource");
  assert.deepEqual(errors,[],"no uncaught browser errors");
  console.log("PASS: exact v489.247 explicit country confirmation, selected-only rendering, duplicate-submit guard, reset-race fencing, and non-selected fail-closed behavior");
} finally { await browser.close(); }
