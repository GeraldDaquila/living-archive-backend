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
let focusCalls=0;
let renderCalls=0;
const input = { value:"follow-up A", focus(){focusCalls++;} };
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
  renderSafetyResponse(data){renderCalls++;wrap.innerHTML='id="archive-safety-yes" id="archive-ei-country-yes"';responseText.innerHTML=data.safety_message||data.response||"";},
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

// Re-enter the emergency UI lane using the production IIFE's actual
// one-visitor activation condition. The renderer stub represents the
// surrounding app renderer; the IIFE installs the real safety button handler.
context.guideConversationHistory=[{role:"visitor",content:"new safety entry"}];
context.renderSafetyResponse({intent:"SAFETY_INTERRUPT",safety_message:"Current safety response",safety_question:"Are you safe?",safety_state:"acute"});
flushTimers();
assert.equal(typeof yesButton.onclick,"function","production IIFE binds the safety Yes callback");
const retainedEmergencyClick=yesButton.onclick;
retainedEmergencyClick();
assert.equal(pendingEmergency.length,1,"actual safety Yes callback starts emergency location lookup");

// Reject stale A during the new emergency flow. Its catch/finally must not
// pop B from history, publish an error, unlock B, or re-enable B's button.
pendingSafety[0]({ok:false,status:503,json:async()=>({})});
await staleA;
assert.deepEqual(Array.from(context.guideConversationHistory,x=>x.content),["new safety entry"],"stale A catch cannot mutate the emergency activation history fixture");
assert.equal(context.guideSafetySubmissionInFlight,true,"stale A finally cannot release B submission lock");
assert.equal(submitButton.disabled,true,"stale A finally cannot re-enable B submit button");

// Reset the shared controller while emergency lookup and B are pending.
vm.runInContext("resetGuideConversationHistory()",context);
// The callback remains held by the harness even though reset clears the rendered card.
// Its captured generation must prevent it from initiating a new lookup.
retainedEmergencyClick();
assert.equal(pendingEmergency.length,1,"retained production callback cannot start another emergency lookup after reset");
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

// Fresh current-owner success control: a valid B response must render and
// release the submission lock/button normally. Then reset before its queued
// 50ms focus callback and prove that stale delayed focus is inert.
vm.runInContext("resetGuideConversationHistory()",context);
input.value="valid current-owner follow-up";
context.guideSafetyActive=true;
const validB=context.submitSafetyFollowup();
assert.equal(pendingSafety.length,3);
pendingSafety[2]({ok:true,status:200,json:async()=>({safety_message:"Current B success",safety_question:"What next?"})});
await validB;
assert.deepEqual(Array.from(context.guideConversationHistory,x=>x.content),["valid current-owner follow-up","Current B success"],"valid current-owner response remains in history");
assert.equal(responseText.innerHTML,"<p>Current B success</p>","valid current-owner response renders");
assert.equal(renderCalls,0,"safety follow-up submission renders its response through the direct response boundary, not the initial safety-card renderer");
assert.equal(context.guideSafetySubmissionInFlight,false,"current-owner success releases lock");
assert.equal(submitButton.disabled,false,"current-owner success re-enables submit");
assert.equal(timers.length,3,"active safety responses queue focus callbacks; reset invalidates older ones");
vm.runInContext("resetGuideConversationHistory()",context);
flushTimers();
assert.equal(focusCalls,0,"delayed focus callback queued before reset must not focus after reset");
console.log("PASS: current-owner B success renders; reset fences delayed focus");
