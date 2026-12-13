import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { chromium } from "playwright";

const markup = readFileSync("wordpress/guide/woody-snippet-76926-universal.html", "utf8")
  // Use the checked-out candidate controller below; prevent the fixture from
  // also loading the currently deployed WordPress controller over the test.
  .replace(/<script\b[^>]*src=["'][^"']*guide-controller-v489\.335\.js[^"']*["'][^>]*><\/script>/gi, "");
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
  await page.setContent("<!doctype html><html><head><meta charset='utf-8'></head><body>" + markup + "</body></html>", { waitUntil: "domcontentloaded" });
  console.log("PRE_CONTROLLER_DOM_DIAGNOSTIC", JSON.stringify(await page.evaluate(() => ({
    resetButtons: document.querySelectorAll(".reset-btn").length,
    responseControls: document.querySelectorAll("#archive-response-controls").length,
    woodyRoots: document.querySelectorAll(".archive-stage-wrapper[data-guide-instance='woody']").length,
    rootResetButtons: document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']")?.querySelectorAll(".reset-btn").length || 0,
    rootHasResetMarkup: document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']")?.innerHTML.includes("reset-btn") || false
  }))));
  await page.evaluate(() => {
    window.__qaSafetyCardMutations = [];
    const card = document.querySelector("#archive-safety-followup");
    if (card) new MutationObserver(records => records.forEach(record => window.__qaSafetyCardMutations.push({type:record.type,html:card.innerHTML.slice(0,100),display:card.style.display,stack:(new Error()).stack}))).observe(card,{childList:true,subtree:true,attributes:true,attributeFilter:["style"]});
  });
  await page.evaluate(() => {
  
      const nativeFetch = window.fetch.bind(window);
      window.__qaEmergencyPending = false;
      window.__qaEmergencyResolveCount = 0;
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
          window.__qaEmergencyResolveCount++;
          // Odd calls are country discovery; even calls are the held
          // confirmed-country lookup. This permits two complete test cycles.
          if (window.__qaEmergencyResolveCount % 2 === 1) {
            return Promise.resolve({
              ok: true, status: 200,
              json: () => Promise.resolve({ location: { country: { value: "PH" } } })
            });
          }
          window.__qaEmergencyPending = true;
          return new Promise(resolve => { window.__qaResolveEmergency = resolve; });
        }
        return nativeFetch(input, init);
      };
  
  });
  await page.addStyleTag({ content: css });
  await page.addScriptTag({ content: helper });
  // Record every assignment to the country confirmation onclick so the test
  // identifies which runtime source actually installs the retained handler.
  await page.evaluate(() => {
    const descriptor = Object.getOwnPropertyDescriptor(HTMLElement.prototype, "onclick");
    if (!descriptor || !descriptor.set || !descriptor.get) return;
    Object.defineProperty(HTMLElement.prototype, "onclick", {
      configurable: descriptor.configurable,
      enumerable: descriptor.enumerable,
      get: descriptor.get,
      set: function(handler) {
        if (this.id === "archive-ei-country-yes") {
          window.__qaCountryYesAssignments = window.__qaCountryYesAssignments || [];
          window.__qaCountryYesAssignments.push({source:String(handler), stack:(new Error()).stack});
        }
        return descriptor.set.call(this, handler);
      }
    });
  });
  // The markup/helper may set the scoped-loaded marker before the controller script executes.
  // Preserve the real boot path but clear this stale fixture marker before loading controller.
  await page.evaluate(() => {
    const root = document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']");
    if (root) delete root.dataset.useScopedControllerLoaded;
  });
  const instrumentedController = controller
    .replace("var ownerGeneration = generation == null ? guideSafetyFlowGeneration : generation;", "var ownerGeneration = generation == null ? guideSafetyFlowGeneration : generation; window.__qaShowCardTrace = window.__qaShowCardTrace || []; window.__qaShowCardTrace.push({phase:'owner-captured',owner:ownerGeneration,current:guideSafetyFlowGeneration,html:String(html).slice(0,90)});")
    .replace("function showCard(html, delay, generation) {", "function showCard(html, delay, generation) { window.__qaShowCardTrace = window.__qaShowCardTrace || []; window.__qaShowCardTrace.push({phase:'call',generation:generation,delay:delay,html:String(html).slice(0,90)});")
    .replace("if(ownerGeneration !== guideSafetyFlowGeneration) return;\n      wrap.innerHTML=html;", "if(ownerGeneration !== guideSafetyFlowGeneration) { window.__qaShowCardTrace.push({phase:'stale-drop',owner:ownerGeneration,current:guideSafetyFlowGeneration}); return; } window.__qaShowCardTrace.push({phase:'write',owner:ownerGeneration,current:guideSafetyFlowGeneration,html:String(html).slice(0,90)}); wrap.innerHTML=html;")
    .replace("function resetGuideConversationHistory() {", "function resetGuideConversationHistory() { window.__qaResetGenerationTrace = window.__qaResetGenerationTrace || []; window.__qaResetGenerationTrace.push({phase:'reset-start',generation:guideSafetyFlowGeneration});")
    .replace("function resetArchiveSearch() {", "function resetArchiveSearch() { window.__qaResetArchiveTrace = window.__qaResetArchiveTrace || []; window.__qaResetArchiveTrace.push({phase:'resetArchive-enter',generation:guideSafetyFlowGeneration});")
    .replace("function handleResponseControl() {", "function handleResponseControl() { window.__qaHandleResponseControlTrace = window.__qaHandleResponseControlTrace || []; window.__qaHandleResponseControlTrace.push({phase:'handler-enter',generation:guideSafetyFlowGeneration});")
    .replace("if (safetyFollowup) {\\n\\n    safetyFollowup.style.display =\\n      'none';\\n  }", "if (safetyFollowup) {\\n\\n    safetyFollowup.style.display =\\n      'none'; window.__qaResetArchiveTrace.push({phase:'card-hidden',generation:guideSafetyFlowGeneration,display:safetyFollowup.style.display});\\n  }")
    
    .replace("function bootGuideWoodyController() {", "function bootGuideWoodyController() { window.__qaBootEntered = (window.__qaBootEntered || 0) + 1;")
    .replace("if (guideRoot.dataset.useScopedControllerLoaded === '1') return true;", "window.__qaScopedControllerAlreadyLoaded = guideRoot.dataset.useScopedControllerLoaded === '1'; window.__qaRootLoadedDataset = guideRoot.dataset.useScopedControllerLoaded || null; if (guideRoot.dataset.useScopedControllerLoaded === '1') return true;")
    .replace(`var guideRoot = nativeDocument.querySelector('.archive-stage-wrapper[data-guide-instance="woody"]');`, `var guideRoot = nativeDocument.querySelector('.archive-stage-wrapper[data-guide-instance="woody"]'); window.__qaBootRootFound = !!guideRoot; window.__qaBootRootSelector = nativeDocument.querySelectorAll('.archive-stage-wrapper[data-guide-instance="woody"]').length;`)
    .replace("var resetButton = guideRoot.querySelector('.reset-btn');", "var resetButton = guideRoot.querySelector('.reset-btn'); window.__qaResetBindingReached = true; window.__qaResetButtonFoundAtBind = !!resetButton;")
    .replace("resetButton.addEventListener('click', function (event) {", "window.__qaResetListenerInstallReached = true; resetButton.addEventListener('click', function (event) { window.__qaResetListenerCallbackEntered = true;")
    .replace("resetButton.addEventListener('click', function (event) {", "window.__qaResetListenerInstallReached = true; resetButton.addEventListener('click', function (event) { window.__qaResetListenerCallbackEntered = true;")
    .replace("handleResponseControl();", "window.__qaResetHandlerEntered = true; handleResponseControl();")

  assert.ok(instrumentedController.includes("window.__qaBootRootFound"), "boot-root instrumentation matched controller source");
  assert.ok(instrumentedController.includes("window.__qaResetBindingReached"), "reset-binding instrumentation matched controller source");
  assert.ok(controller.includes("if(generation !== guideSafetyFlowGeneration) return;resolveEI(code);"), "original country callback generation guard remains present");
  assert.notEqual(instrumentedController, controller, "controller instrumentation changed candidate source");
  await page.addScriptTag({ content: instrumentedController });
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
  // The current production controller renders its safety Yes/No card after the initial safety response.
  await root.locator("#archive-safety-yes").waitFor({ state: "visible", timeout: 12000 });
  await root.locator("#archive-safety-yes").click();
  // The first mocked emergency lookup returns a country-confirmation card; confirm it to begin the held lookup.
  await root.locator("#archive-ei-country-yes").waitFor({ state: "visible", timeout: 12000 });
  // Capture the production closure callback immediately after its delayed binding.
  // Playwright can otherwise observe a replacement node during the safety-card transition.
  await page.waitForFunction(() => {
    const yes = document.querySelector("#archive-ei-country-yes");
    if (typeof yes?.onclick !== "function") return false;
    window.__qaRetainedCountryYes = yes.onclick;
    window.__qaRetainedCountryNode = yes;
    return true;
  });
  const retainedCountryYesType = await page.evaluate(() => typeof window.__qaRetainedCountryYes);
  console.log("RETAINED_CALLBACK_SOURCE", await page.evaluate(() => String(window.__qaRetainedCountryYes)));
  console.log("COUNTRY_CALLBACK_ASSIGNMENTS", JSON.stringify(await page.evaluate(() => window.__qaCountryYesAssignments || [])));
  assert.equal(retainedCountryYesType, "function", "real country confirmation callback is retained in browser context for stale-owner regression");
  // Invoke the actual attached handler directly; this still exercises its
  // production closure/generation check and resolveEI path, without click races.
  await page.evaluate(() => window.__qaRetainedCountryYes.call(window.__qaRetainedCountryNode));
  await page.waitForFunction(() => window.__qaEmergencyPending === true);

  // Exercise the actual Guide response reset control, not a test-only generation bump.
  const safetyCard = root.locator("#archive-safety-followup");
  const resetButton = root.locator(".reset-btn").first();
  assert.equal(await resetButton.count(), 1, "actual Guide reset control is present");
  // Controller generation is closure-local, not exposed on window. Validate the
  // real reset via its observable UI effects instead of a nonexistent global.
  await resetButton.evaluate(button => {
    window.__qaResetClickSeen = false;
    button.addEventListener("click", () => { window.__qaResetClickSeen = true; }, { once: true, capture: true });
    button.click();
  });
  assert.equal(await page.evaluate(() => window.__qaResetClickSeen), true, "actual reset control click event was dispatched");
  await page.waitForFunction(() => document.querySelector('#archive-safety-followup')?.style.display === 'none');
  assert.ok(await page.evaluate(() => (window.__qaHandleResponseControlTrace || []).some(entry => entry.phase === 'handler-enter')), "actual response-control handler ran");
  assert.ok(await page.evaluate(() => (window.__qaResetArchiveTrace || []).some(entry => entry.phase === 'resetArchive-enter')), "actual resetArchiveSearch handler ran");
  const emergencyCallsAtReset = await page.evaluate(() => window.__qaEmergencyResolveCount);
  await page.evaluate(() => window.__qaRetainedCountryYes());
  await page.waitForTimeout(50);
  const emergencyCallsAfterRetainedCallback = await page.evaluate(() => window.__qaEmergencyResolveCount);
  console.log("COUNTRY_YES_CALLBACK_TRACE", JSON.stringify(await page.evaluate(() => window.__qaCountryYesTrace || []))); 
  console.log("RETAINED_CALLBACK_DIAGNOSTIC", JSON.stringify(await page.evaluate(() => ({calls:window.__qaEmergencyResolveCount,resetGeneration:window.__qaResetGenerationTrace||[],resetHandler:window.__qaResetHandlerDiagnostic||null,handleResponseControlTrace:window.__qaHandleResponseControlTrace||[],resetArchiveTrace:window.__qaResetArchiveTrace||[],retainedNodeConnected:window.__qaRetainedCountryNode?.isConnected,retainedNodeId:window.__qaRetainedCountryNode?.id}))));
  assert.equal(emergencyCallsAfterRetainedCallback, emergencyCallsAtReset, "retained country-confirmation callback must not launch a new emergency lookup after reset");
  console.log("SHOW_CARD_TRACE", JSON.stringify(await page.evaluate(() => window.__qaShowCardTrace || [])));
  console.log("CARD_MUTATION_TRACE", JSON.stringify(await page.evaluate(() => window.__qaSafetyCardMutations || [])));
  console.log("RESET_ARCHIVE_TRACE", JSON.stringify(await page.evaluate(() => window.__qaResetArchiveTrace || [])));
  console.log("RESET_GENERATION_TRACE", JSON.stringify(await page.evaluate(() => window.__qaResetGenerationTrace || [])));
  console.log("RESET_HANDLER_DIAGNOSTIC", JSON.stringify(await page.evaluate(() => ({
    resetFunctionAvailable: window.__qaResetFunctionAvailable,
    responseControlInvoked: window.__qaResponseControlInvoked === true,
    resetFunctionInvoked: window.__qaResetFunctionInvoked === true,
    boundResetHandlerInvoked: window.__qaBoundResetHandlerInvoked === true,
    bootEntered: window.__qaBootEntered || 0,
    scopedControllerAlreadyLoaded: window.__qaScopedControllerAlreadyLoaded === true,
    rootLoadedDataset: window.__qaRootLoadedDataset || null,
    resetBindingReached: window.__qaResetBindingReached === true,
    resetButtonFoundAtBind: window.__qaResetButtonFoundAtBind === true,
    resetHandlerEntered: window.__qaResetHandlerEntered === true,
    resetListenerInstallReached: window.__qaResetListenerInstallReached === true,
    resetListenerCallbackEntered: window.__qaResetListenerCallbackEntered === true,
    bootRootFound: window.__qaBootRootFound === true,
    bootDOMSnapshot: window.__qaBootDOMSnapshot || null,
    resetBindFound: window.__qaResetBindFound === true,
    actualResetBindFound: window.__qaActualResetBindFound === true,
    actualResetBindCount: window.__qaActualResetBindCount || 0,
    actualResetBindButtonHTML: window.__qaActualResetBindButtonHTML || null,
    actualResetBindRootConnected: window.__qaActualResetBindRootConnected === true,
    actualResetBindRootMatches: window.__qaActualResetBindRootMatches === true,
    actualResetBindRootHTML: window.__qaActualResetBindRootHTML || null,
    resetBindCount: window.__qaResetBindCount || 0,
    resetDocumentCount: window.__qaResetDocumentCount || 0,
    resetControlsFound: window.__qaResetControlsFound === true,
    resetRootContainsControls: window.__qaResetRootContainsControls === true,
    resetRootHTMLHasButton: window.__qaResetRootHTMLHasButton === true,
    resetBindRootMatches: window.__qaResetBindRoot === document.querySelector(".archive-stage-wrapper[data-guide-instance='woody']"),
    domMutationTrace: window.__qaDOMMutationTrace || []
  }))));
  try {
    await page.waitForFunction(selector => {
      const root = document.querySelector(selector);
      const input = root?.querySelector("#archive-query-input");
      const card = root?.querySelector("#archive-safety-followup");
      const response = root?.querySelector("#archive-response-text");
      return input?.value === "" && card?.style.display === "none" && response?.innerHTML === "";
    }, rootSelector, { timeout: 1500 });
  } catch (error) {
    console.error("RESET_STATE_DIAGNOSTIC", JSON.stringify(await root.evaluate(node => {
      const input = node.querySelector("#archive-query-input");
      const card = node.querySelector("#archive-safety-followup");
      const response = node.querySelector("#archive-response-text");
      return { input: input?.value, cardHtml: card?.innerHTML, cardDisplay: card?.style.display,
        responseHtml: response?.innerHTML, responseBoxDisplay: node.querySelector("#archive-response-box")?.style.display,
        resourcesHtml: node.querySelector("#archive-safety-resources")?.innerHTML,
        requestToken: node.dataset.requestToken, safetyWrapperDisplay: node.querySelector("#archive-safety-followup")?.style.display,
        scopedCardCount: node.querySelectorAll("#archive-safety-followup").length,
        documentCardCount: document.querySelectorAll("#archive-safety-followup").length,
        globalCardHtml: document.getElementById("archive-safety-followup")?.innerHTML,
        globalCardIsScoped: document.getElementById("archive-safety-followup") === card,
        resetClickSeen: window.__qaResetClickSeen };
    })));
    throw error;
  }
  const resetUi = await root.evaluate(node => {
    const input = node.querySelector("#archive-query-input");
    const card = node.querySelector("#archive-safety-followup");
    const response = node.querySelector("#archive-response-text");
    return { input: input?.value, cardHtml: card?.innerHTML, cardDisplay: card?.style.display, responseHtml: response?.innerHTML,
      responseBoxDisplay: node.querySelector("#archive-response-box")?.style.display,
      safetyResourcesHtml: node.querySelector("#archive-safety-resources")?.innerHTML };
  });
  // Reset contract hides the safety card; it need not erase its retained markup.\n  assert.equal(resetUi.cardDisplay, "none", "actual reset hides safety card");
  assert.equal(resetUi.cardDisplay, "none", "actual reset hides safety card");
  assert.equal(resetUi.responseHtml, "", "actual reset clears response text");
  assert.equal(resetUi.responseBoxDisplay, "none", "actual reset hides response box");
  assert.equal(resetUi.safetyResourcesHtml, "", "actual reset clears safety resource content");
  const resetCardState = await safetyCard.evaluate(node => ({ html: node.innerHTML, display: node.style.display }));

  console.log("EMERGENCY_LOOKUP_TRACE", JSON.stringify(await page.evaluate(() => ({ pending: window.__qaEmergencyPending, calls: window.__qaEmergencyResolveCount, resolverType: typeof window.__qaResolveEmergency, countryYesOnclick: typeof document.querySelector("#archive-ei-country-yes")?.onclick, cardHtml: document.querySelector("#archive-safety-followup")?.innerHTML, queryCalled: window.__qaQueryCalled, pageErrors: window.__qaErrors }))));
  const resolverType = await page.evaluate(() => typeof window.__qaResolveEmergency);
  assert.equal(resolverType, "function", "mock emergency response is still held pending");
  await page.evaluate(() => window.__qaResolveEmergency({
    ok: true, status: 200,
    json: () => Promise.resolve({
      location: { country: { value: "PH" } },
      selection: { primary: { number: "mock-number", display_name: "Mock support" } },
      presentation: { supporting_text: "Mock result only" }
    })
  }));
  await page.waitForTimeout(100);
  assert.deepEqual(await safetyCard.evaluate(node => ({ html: node.innerHTML, display: node.style.display })), resetCardState, "late emergency result must not mutate or reopen reset safety card");
  assert.equal(await root.locator("#archive-response-text").innerText(), "", "reset response area remains empty after stale lookup");
  assert.deepEqual(pageErrors, [], "browser page should remain free of uncaught errors");
  // Clear the prior held resolver before beginning the second, independent flow.
  await page.evaluate(() => {
    window.__qaEmergencyPending = false;
    window.__qaResolveEmergency = null;
  });
  // Repeat the flow with a late HTTP failure. The catch/fallback branch must
  // be generation-fenced just like the successful JSON response above.
  await root.locator("#archive-query-input").fill("I need help staying safe right now");
  await root.locator("#archive-submit-btn").click();
  await root.locator("#archive-safety-yes").waitFor({ state: "visible", timeout: 12000 });
  await root.locator("#archive-safety-yes").click();
  await root.locator("#archive-ei-country-yes").waitFor({ state: "visible", timeout: 12000 });
  await page.waitForFunction(() => {
    const yes = document.querySelector("#archive-ei-country-yes");
    if (typeof yes?.onclick !== "function") return false;
    window.__qaRetainedCountryYesFailure = yes.onclick;
    window.__qaRetainedCountryNodeFailure = yes;
    return true;
  });
  await page.evaluate(() => window.__qaRetainedCountryYesFailure.call(window.__qaRetainedCountryNodeFailure));
  await page.waitForFunction(() => window.__qaEmergencyResolveCount >= 3 && window.__qaEmergencyPending === true);
  const failureCallsAtReset = await page.evaluate(() => window.__qaEmergencyResolveCount);
  const failureResetButton = root.locator(".reset-btn").first();
  await failureResetButton.evaluate(button => {
    window.__qaFailureResetClickSeen = false;
    button.addEventListener("click", () => { window.__qaFailureResetClickSeen = true; }, { once: true, capture: true });
    button.click();
  });
  assert.equal(await page.evaluate(() => window.__qaFailureResetClickSeen), true, "actual Guide reset control dispatched for late-failure cycle");
  await page.waitForFunction(() => document.querySelector("#archive-safety-followup")?.style.display === "none");
  const failureResetCardState = await safetyCard.evaluate(node => ({ html: node.innerHTML, display: node.style.display }));
  await page.evaluate(() => window.__qaResolveEmergency({ ok: false, status: 503 }));
  await page.waitForTimeout(100);
  assert.equal(await page.evaluate(() => window.__qaEmergencyResolveCount), failureCallsAtReset, "late failed lookup must not trigger another emergency request");
  assert.deepEqual(await safetyCard.evaluate(node => ({ html: node.innerHTML, display: node.style.display })), failureResetCardState, "late failed lookup fallback must not mutate or reopen reset safety card");
  assert.equal(await root.locator("#archive-response-text").innerText(), "", "reset response area remains empty after late failed lookup");
  assert.deepEqual(pageErrors, [], "browser page should remain free of uncaught errors after late failure");
  console.log("PASS: late successful and failed emergency lookup responses remain inert after actual Guide reset");
  console.log("PASS: actual Guide safety Yes callback -> country confirmation -> pending mocked emergency lookup -> actual reset control -> late lookup remains inert");
  console.log("LIMIT: local candidate DOM/controller; emergency and answer endpoints mocked; no live provider/backend or WordPress deployment tested.");
} finally {
  await browser.close();
}