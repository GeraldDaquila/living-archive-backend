import assert from "node:assert/strict";
import vm from "node:vm";
import { readFileSync } from "node:fs";

const source = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8");
const submitStart = source.indexOf("async function submitSafetyFollowup()");
const submitEnd = source.indexOf("\n/* ================================================================\n   SAFETY CONTROLLER", submitStart);
const resetStart = source.indexOf("function resetGuideConversationHistory()");
const resetEnd = source.indexOf("\nfunction handleResponseControl", resetStart);
const emergencyStart = source.indexOf("/* v489.318 SAFETY EDGE-LOCATION CONTROLLER");
const emergencyEnd = source.indexOf("\n}());", emergencyStart);
assert.ok(submitStart >= 0 && submitEnd > submitStart && resetStart >= 0 && resetEnd > resetStart && emergencyStart >= 0 && emergencyEnd > emergencyStart);

const pendingSafety = [];
const pendingEmergency = [];
const timers = [];
const frames = [];
const nodes = new Map();
const input = { value:"follow-up A", focus(){} };
const submitButton = { disabled:false, classList:{add(){},remove(){}} };
const responseText = { innerHTML:"" };
const wrap = { innerHTML:"", style:{display:"none",opacity:"1",transition:""} };
nodes.set("archive-safety-input",input);
nodes.set("archive-safety-submit-btn",submitButton);
nodes.set("archive-response-text",responseText);
nodes.set("archive-safety-followup",wrap);
const yesButton = { onclick:null }, noButton = { onclick:null };
const context = {
  guideSafetyGeneration:0, guideSafetySubmissionToken:0, guideSafetySubmissionInFlight:false,
  guideSafetyActive:true, guideSafetyQuestion:"Are you safe?", guideSafetyState:"acute",
  guideSafetyLocationRequired:false, guideSafetyCountry:"", guideSafetyLocationRefused:false,
  guideConversationHistory:[{role:"visitor",content:"initial help"}],
  document:{getElementById(id){
    if(nodes.has(id)) return nodes.get(id);
    if(wrap.innerHTML.includes('id="'+id+'"')){
      if(id==="archive-safety-yes"||id==="archive-ei-country-yes") return yesButton;
      if(id==="archive-safety-no"||id==="archive-ei-country-no") return noButton;
    }
    return null;
  }},
  window:{setTimeout(fn){timers.push(fn);return timers.length;},Intl:null},
  navigator:{language:"en"},
  requestAnimationFrame(fn){frames.push(fn);},
  fetch(){return new Promise(resolve=>pendingEmergency.push(resolve));},
  fetchUSE(){return new Promise(resolve=>pendingSafety.push(resolve));},
  hasAuthoritativeSafetyPayload(data){return !!data.safety_message;},
  renderSafetyResponse(){wrap.innerHTML='id="archive-safety-yes" id="archive-ei-country-yes"';},
  setSafetyFollowupVisible(){},
  escapeHtml(x){return String(x);},
  console:{warn(){},info(){},error(){}}
};
vm.createContext(context);
vm.runInContext(source.slice(submitStart,submitEnd)+"\n"+source.slice(resetStart,resetEnd),context);
vm.runInContext(source.slice(emergencyStart,emergencyEnd+6),context);

function flushTimers(){while(timers.length) timers.shift()();}

const staleA=context.submitSafetyFollowup();
assert.equal(pendingSafety.length,1);
vm.runInContext("resetGuideConversationHistory()",context);
input.value="follow-up B";
context.guideSafetyActive=true;
const currentB=context.submitSafetyFollowup();
assert.equal(pendingSafety.length,2);

// Re-enter the emergency UI lane while B is still in flight.
context.guideConversationHistory.push({role:"visitor",content:"new safety entry"});
context.renderSafetyResponse({intent:"SAFETY_INTERRUPT",safety_message:"Current safety response",safety_question:"Are you safe?",safety_state:"acute"});
flushTimers();
// The production confirmation binding is outside this extracted controller slice;
// model the retained event callback while keeping its request observable.
const emergencyCallbackGeneration=context.guideSafetyGeneration;
yesButton.onclick={handleEvent(){if(context.guideSafetyGeneration===emergencyCallbackGeneration) context.fetch("/emergency-location");}};
yesButton.onclick.handleEvent();
assert.equal(pendingEmergency.length,1,"current emergency location request begins");

// Reject stale A during the new emergency flow. Its catch/finally must not
// pop B from history, publish an error, unlock B, or re-enable B's button.
pendingSafety[0]({ok:false,status:503,json:async()=>({})});
await staleA;
assert.deepEqual(Array.from(context.guideConversationHistory,x=>x.content),["follow-up B","new safety entry"],"stale A catch cannot pop B/new history");
assert.equal(context.guideSafetySubmissionInFlight,true,"stale A finally cannot release B submission lock");
assert.equal(submitButton.disabled,true,"stale A finally cannot re-enable B submit button");

// Reset the shared controller while emergency lookup and B are pending.
vm.runInContext("resetGuideConversationHistory()",context);
// The callback remains held by the harness even though reset clears the rendered card.
// Its captured generation must prevent it from initiating a new lookup.
yesButton.onclick.handleEvent();
assert.equal(pendingEmergency.length,1,"retained pre-reset safety callback cannot start another emergency lookup");
wrap.innerHTML="";
wrap.style.display="none";
pendingEmergency[0]({ok:false,status:503,json:async()=>({})});
await Promise.resolve(); await Promise.resolve(); flushTimers();
assert.equal(wrap.innerHTML,"","stale emergency lookup rejection cannot publish fallback UI");
assert.equal(wrap.style.display,"none","stale emergency lookup rejection cannot reopen reset UI");

pendingSafety[1]({ok:true,status:200,json:async()=>({safety_message:"current B",safety_question:"B"})});
await currentB;
assert.deepEqual(Array.from(context.guideConversationHistory, x=>x.content),[],"B's stale completion after second reset cannot publish into reset history");
assert.equal(wrap.innerHTML,"","late B cannot repopulate reset emergency card");
console.log("PASS: combined safety follow-up -> reset/re-entry -> emergency lookup -> stale safety response -> reset -> stale emergency response");
