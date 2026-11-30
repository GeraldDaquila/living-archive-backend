import { chromium } from "playwright";

const url = "https://geralddaquila.com/the-guide-find-your-way2/?qa_live=healthy-community-20261022";
const api = "https://living-archive-backend.onrender.com";
const query = "A person's contemplative practice brings relief but is being used to avoid an urgent conversation about harm. How can the Guide respect the practice while restoring ethical and relational responsibility?";
const expectedTitle = "Spirituality Without Escapism: Staying Human During Awakening Narratives";
const expectedUrl = "https://geralddaquila.com/2026/11/10/spirituality-without-escapism-staying-human-during-awakening-narratives/";
const browser = await chromium.launch({headless:true});
try {
  const page = await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true,serviceWorkers:"block"});
  const requests = [];
  const responses = [];
  const failures = [];
  page.on("request", req => {
    if (req.method()==="POST" && req.url().includes("/api/query")) {
      let body={}; try { body=JSON.parse(req.postData()||"{}"); } catch {}
      requests.push({url:req.url(),body});
    }
  });
  page.on("requestfailed", req => { if(req.url().includes("/api/query")) failures.push(req.failure()?.errorText||"unknown"); });
  page.on("response", async res => {
    if(!res.url().includes("/api/query")) return;
    const item={url:res.url(),status:res.status(),payload:null};
    responses.push(item);
    try { item.payload=await res.json(); } catch(e) { item.error=String(e); }
  });
  await page.goto(url,{waitUntil:"domcontentloaded"});
  const root=page.locator(".archive-stage-wrapper[data-guide-instance='woody']");
  const input=root.locator("#archive-query-input");
  const submit=root.locator("#archive-submit-btn");
  const answer=root.locator("#archive-response-text");
  await input.waitFor({state:"visible"});
  await input.fill(query);
  await submit.evaluate(el=>setTimeout(()=>el.click(),0));
  await page.waitForFunction(q => {
    const r=document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    return (r?.querySelector("#archive-response-text")?.innerText||"").trim().length>100;
  },query,{timeout:90000});
  const deadline=Date.now()+90000;
  while(!responses.some(x=>x.payload?.query===query) && Date.now()<deadline) await page.waitForTimeout(250);
  const match=responses.find(x=>x.payload?.query===query && x.status===200);
  if(!requests.some(x=>x.body.query===query)) throw new Error("Real WordPress visitor did not send exact question to /api/query");
  if(!match) throw new Error("No successful exact-question API response: "+JSON.stringify({responses,failures}));
  const payload=match.payload;
  const doorway=payload.recommendation||{};
  if(doorway.title!==expectedTitle || doorway.url!==expectedUrl) throw new Error("API doorway mismatch: "+JSON.stringify(doorway));
  const visibleLink=root.locator("a.la-answer-doorway__link");
  await visibleLink.waitFor({state:"visible",timeout:30000});
  const visible=await visibleLink.evaluate(el=>({title:(el.innerText||el.textContent||"").trim(),href:el.href,visible:!!el.getClientRects().length}));
  if(visible.title!==expectedTitle || visible.href!==expectedUrl || !visible.visible) throw new Error("Visitor UI doorway mismatch: "+JSON.stringify(visible));
  if(await root.locator("a.la-answer-doorway__link").count()!==1) throw new Error("Expected exactly one visitor doorway");
  if(visible.title==="Responsibility Without Authority" || visible.href.includes("responsibility-without-authority")) throw new Error("Old generic doorway remains visible");
  const visibleAnswer=(await answer.innerText()).replace(/\s+/g," ").trim();
  if(visibleAnswer.length<150) throw new Error("Visitor answer is too short to establish a substantive response");
  if(!/contemplative|meditation|practice/i.test(visibleAnswer) || !/harm|responsib|conversation|accountab/i.test(visibleAnswer)) throw new Error("Visitor answer does not address the exact question");
  await page.screenshot({path:"/tmp/contemplative-accountability-live.png",fullPage:true});
  console.log(JSON.stringify({stage:"contemplative_accountability_live_acceptance_passed",query,version:payload.version,commit:payload.deployment_commit_sha||null,answer:visibleAnswer,apiDoorway:doorway,visitorDoorway:visible,viewport:{width:390,height:844,deviceScaleFactor:2},requestCount:requests.length}));
} catch(e) {
  console.error(JSON.stringify({stage:"contemplative_accountability_live_acceptance_failed",message:e.message}));
  process.exitCode=1;
} finally { await browser.close(); }
