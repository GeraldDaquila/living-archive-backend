import assert from "node:assert/strict";
import vm from "node:vm";
import { readFileSync } from "node:fs";

const source = readFileSync("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js", "utf8");
const submitStart = source.indexOf("async function submitSafetyFollowup()");
const submitEnd = source.indexOf("\n/* ================================================================\n   SAFETY CONTROLLER", submitStart);
const resetStart = source.indexOf("function resetGuideConversationHistory()");
const resetEnd = source.indexOf("\nfunction handleResponseControl", resetStart);
assert.ok(submitStart >= 0 && submitEnd > submitStart && resetStart >= 0 && resetEnd > resetStart);

const pending = [];
const timers = [];
let focusCalls = 0;
const input = { value: "A", focus(){ focusCalls++; } };
const button = { disabled:false, classList:{add(){},remove(){}} };
const responseText = { innerHTML:"" };
const context = {
  guideSafetyGeneration:0,
  guideSafetySubmissionToken:0,
  guideSafetySubmissionInFlight:false,
  guideSafetyActive:true,
  guideSafetyQuestion:"safety prompt",
  guideSafetyState:"acute_followthrough",
  guideSafetyLocationRefused:false,
  guideSafetyCountry:"",
  guideConversationHistory:[],
  document:{getElementById(id){return id==="archive-safety-input"?input:id==="archive-safety-submit-btn"?button:id==="archive-response-text"?responseText:null;}},
  window:{setTimeout(fn,delay){timers.push({fn,delay});return timers.length;}},
  fetchUSE(){return new Promise(resolve=>pending.push(resolve));},
  hasAuthoritativeSafetyPayload(data){return !!data.safety_message;},
  renderSafetyResponse(data){context.rendered=data.safety_message;},
  setSafetyFollowupVisible(){},
  escapeHtml(x){return x;},
  rendered:"",
  console:{warn(){},info(){},error(){}},
};
vm.createContext(context);
vm.runInContext(source.slice(submitStart,submitEnd)+"\n"+source.slice(resetStart,resetEnd),context);

const first = context.submitSafetyFollowup();
assert.equal(pending.length,1,"A request starts");
vm.runInContext("resetGuideConversationHistory()",context);
// Reset closes the safety lane; model the next explicit safety activation before B starts.
context.guideSafetyActive = true;
context.guideSafetyQuestion = "new safety prompt";
context.guideSafetyState = "acute_followthrough";
input.value="B";
context.guideSafetyActive = true; // Simulate a new active safety lane after reset.
const second = context.submitSafetyFollowup();
assert.equal(pending.length,2,"B can start after reset");

pending[0]({ok:true,status:200,json:async()=>({safety_message:"late A",safety_question:"A"})});
await first;
assert.deepEqual(Array.from(context.guideConversationHistory, item=>item.content),["B"],"late A must not publish into reset/new history");
assert.equal(context.rendered,"","late A must not render");
assert.equal(context.guideSafetySubmissionInFlight,true,"late A must not unlock B");

pending[1]({ok:true,status:200,json:async()=>({safety_message:"current B",safety_question:"B"})});
await second;
assert.deepEqual(Array.from(context.guideConversationHistory, item=>item.content),["B","current B"]);
assert.equal(context.rendered,"current B");
assert.equal(context.guideSafetySubmissionInFlight,false);
assert.equal(timers.length,1,"current B schedules a delayed focus callback");
// Reset in the 50ms gap before the callback runs, then execute the queued callback.
vm.runInContext("resetGuideConversationHistory()",context);
timers.shift().fn();
assert.equal(focusCalls,0,"delayed focus from B must not refocus the safety input after reset");
console.log("PASS: stale A cannot overwrite B; delayed B focus remains inert after reset");
