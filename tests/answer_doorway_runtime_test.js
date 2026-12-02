'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const context = {
  window: { location: { origin: 'https://geralddaquila.com' } },
  document: {
    readyState: 'loading',
    addEventListener: function () {},
    createElement: function () {
      return {
        value: '',
        set innerHTML(value) { this.value = String(value).replace(/&amp;/gi, '&'); }
      };
    }
  },
  URL: URL
};
vm.runInNewContext(
  fs.readFileSync('wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.js', 'utf8'),
  context,
  { filename: 'answer-doorway.js' }
);
const doorway = context.window.LivingArchiveAnswerDoorway;

assert.equal(doorway.version, '1.1.1');
assert.equal(doorway.normalizeDisplayTitle('📋 Stewardship Readiness'), 'Stewardship Readiness');
assert.equal(doorway.normalizeDisplayTitle('A living 📋 Archive'), 'A living 📋 Archive');
assert.equal(doorway.normalizeDisplayTitle('Akashic Leadership &amp; Soul Governance'), 'Akashic Leadership & Soul Governance');
assert.equal(doorway.normalizeDisplayTitle('A & B'), 'A & B', 'literal ampersands must remain unchanged');
assert.equal(doorway.normalizeUrl('https://geralddaquila.com/systems-structure/'), 'https://geralddaquila.com/systems-structure/');
for (const url of [
  '/systems-structure/',
  'http://geralddaquila.com/systems-structure/',
  'https://geralddaquila.com.evil.example/systems-structure/',
  'https://user@geralddaquila.com/systems-structure/',
  'https://geralddaquila.com:8443/systems-structure/',
  'https://geralddaquila.com/systems-structure/?next=https://evil.example/',
  'https://geralddaquila.com/systems-structure/#fragment',
  'javascript:alert(1)',
  'ftp://geralddaquila.com/resource/',
  'https://geralddaquila.com:444/resource/'
]) {
  assert.equal(doorway.normalizeUrl(url), null, 'must reject ' + url);
}
const normalizedEmojiTitle = doorway.normalize({
  title: '📋 Systems, Governance, and Organizational Design',
  url: 'https://geralddaquila.com/systems-structure/',
  rationale: 'This hub examines how structures, incentives, governance arrangements, and complexity shape system behavior.'
});
assert.equal(normalizedEmojiTitle.title, 'Systems, Governance, and Organizational Design');
const normalizedEntityTitle = doorway.normalize({
  title: 'Akashic Leadership &amp; Soul Governance',
  url: 'https://geralddaquila.com/systems-structure/',
  rationale: 'A related resource for further exploration.'
});
assert.equal(normalizedEntityTitle.title, 'Akashic Leadership & Soul Governance');
assert.ok(doorway.normalize({
  title: 'Systems, Governance, and Organizational Design',
  url: 'https://geralddaquila.com/systems-structure/',
  rationale: 'This hub examines how structures, incentives, governance arrangements, and complexity shape system behavior.'
}));
assert.equal(doorway.normalize({
  title: 'Generic',
  url: 'https://geralddaquila.com/systems-structure/',
  rationale: 'There is something here worth staying with.'
}), null);
assert.equal(doorway.normalize({
  title: 'x'.repeat(181),
  url: 'https://geralddaquila.com/systems-structure/',
  rationale: 'A grounded rationale.'
}), null);
assert.equal(doorway.normalize({
  title: 'Valid',
  url: 'https://geralddaquila.com/systems-structure/',
  rationale: 'x'.repeat(601)
}), null);
const longVisitorAnswer = [
  'Before calling a source inconsistent, identify the exact claims and compare them in their original context.',
  'First, check whether the key terms have the same meaning and referent in both passages.',
  'Second, verify that the time, scope, population, and conditions are the same.',
  'Third, determine whether one statement qualifies or limits the other rather than denying it.',
  'Fourth, distinguish a conflict within the source from disagreement with an outside expectation.',
  'Fifth, consider whether a fair reading of the surrounding context can reconcile the passages.',
  'If both claims still cannot be true under the same conditions, a contradiction is established.',
  'If the evidence does not settle the issue, leave the conclusion unresolved rather than overstating certainty.'
].join(' ');
const paragraphRanges = doorway.visitorParagraphRanges(longVisitorAnswer);
assert.ok(paragraphRanges.length >= 2, 'long multi-idea prose must be reflowed into multiple visitor blocks');
assert.equal(
  paragraphRanges.map(function (range) { return longVisitorAnswer.slice(range.start, range.end); }).join(' '),
  longVisitorAnswer,
  'paragraph reflow must preserve every word and punctuation mark'
);
assert.equal(doorway.visitorParagraphRanges('A short answer needs no reflow.').length, 0);

process.stdout.write('ANSWER DOORWAY RUNTIME SECURITY AND READABILITY TEST: PASS\n');
