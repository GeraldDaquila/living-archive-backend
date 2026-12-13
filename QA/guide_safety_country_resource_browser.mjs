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
        if (window.__resolverCalls === 1) { const data={location:{country:{value:"PH"}}}; return Promise.resolve({ok:true,status:200,json:()=>Promise.resolve(data),clone:()=>({json:()=>Promise.resolve(data)})}); }
        window.__resolverBody = JSON.parse(init.body);
        return new Promise(resolve => {
          window.__resolveResource = () => resolve({ok:true,status:200,json:()=>Promise.resolve({
            selection_status:"SELECTED",
            selection:{selection_status:"SELECTED",primary:{display_name:"Verified crisis support",number:"988",service_types:["crisis"],presentation_priority:1,_verification:{status:"verified",source:"registry"}}}
          })});
        });
      }
      return nativeFetch(input,init);
    };
  });
  await page.locator(root+" #archive-query-input").fill("Urgent safety support");
  await page.locator(root+" #archive-submit-btn").click();
  await page.locator(root+" #archive-safety-yes").waitFor({state:"visible"});
  await page.locator(root+" #archive-safety-yes").click();
  await page.locator(root+" #archive-ei-country-yes").waitFor({state:"visible"});
  await page.locator(root+" #archive-ei-country-yes").click();
  // Re-fire the stale country-confirmation element programmatically to model a rapid double click.
  await page.evaluate(()=>document.querySelector("#archive-ei-country-yes")?.click());
  await page.waitForFunction(()=>typeof window.__resolveResource==="function");
  assert.equal(await page.evaluate(()=>window.__resolverCalls),2,"country confirmation must start only one resource resolver request");
  const sent = await page.evaluate(()=>window.__resolverBody);
  assert.equal(sent.location.user_confirmation,true,"resolver request must carry visitor confirmation");
  assert.equal(sent.location.explicit_country,"Philippines","visitor-confirmed locale suggestion must be sent as explicit country");
  await page.evaluate(()=>window.__resolveResource());
  await page.locator(root+" #archive-safety-followup").getByText("Verified crisis support").waitFor();
  await page.locator(root+" #archive-safety-followup").getByText("988").waitFor();
  assert.deepEqual(errors,[],"no uncaught browser errors");
  console.log("PASS: exact v489.247 controller requires explicit country confirmation and renders only selected verified resource");
} finally { await browser.close(); }
