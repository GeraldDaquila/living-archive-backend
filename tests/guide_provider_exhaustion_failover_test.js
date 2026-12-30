'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const source = fs.readFileSync(
  'wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.336.js',
  'utf8'
);
const match = source.match(/function isRetryableGuideProviderFailure\\(payload\\) \\{[\\s\\S]*?\\n\\}/);
assert.ok(match, 'retryable provider failure classifier must exist');
const context = {};
vm.runInNewContext(match[0] + '\\nthis.classify = isRetryableGuideProviderFailure;', context);

assert.equal(context.classify({
  ok: false, retryable: true, error_type: 'provider_exhausted'
}), true, 'provider exhaustion must permit secondary failover');
assert.equal(context.classify({
  ok: false, retryable: true, error_type: 'provider_unavailable'
}), true, 'provider unavailability must permit secondary failover');
assert.equal(context.classify({
  ok: false, retryable: true, error_type: 'provider_timeout'
}), true, 'provider timeout must permit secondary failover');

assert.equal(context.classify({
  ok: false, retryable: false, error_type: 'provider_exhausted'
}), false, 'non-retryable provider failure must not fail over');
assert.equal(context.classify({
  ok: false, retryable: true, error_type: 'invalid_response'
}), false, 'unknown application failures must not fail over');
assert.equal(context.classify({
  ok: false, retryable: true, error_type: 'provider_exhausted',
  failure_kind: 'application_contract'
}), false, 'explicit contract rejection must remain non-retryable');
assert.equal(context.classify({
  ok: true, retryable: true, error_type: 'provider_exhausted'
}), false, 'successful responses must not be reclassified');

assert.match(source, /retryable provider exhaustion; trying next endpoint/);
assert.match(source, /failure_kind: 'retryable_provider_failure'/);
process.stdout.write('GUIDE RETRYABLE PROVIDER EXHAUSTION FAILOVER CONTRACT: PASS\\n');
