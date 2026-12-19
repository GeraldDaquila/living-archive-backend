(function (window, nativeDocument) {
  'use strict';
  // Prevent the older autonomous EI state machine from starting; its full visitor flow is owned below.
  window.__LAEI_V489324 = true;

  function bootGuideWoodyController() {
    var guideRoot = nativeDocument.querySelector('.archive-stage-wrapper[data-guide-instance="woody"]');
    if (!guideRoot) return false;
    if (guideRoot.dataset.useScopedControllerLoaded === '1') return true;
    guideRoot.dataset.useScopedControllerLoaded = '1';
  var document = new Proxy(nativeDocument, {
    get: function (target, property) {
      if (property === 'getElementById') {
        return function (id) {
          var local = guideRoot.querySelector('#' + String(id));
          return local || target.getElementById(id);
        };
      }
      if (property === 'querySelector') {
        return function (selector) {
          return guideRoot.querySelector(selector) || target.querySelector(selector);
        };
      }
      if (property === 'querySelectorAll') {
        return function (selector) {
          var local = guideRoot.querySelectorAll(selector);
          return local.length ? local : target.querySelectorAll(selector);
        };
      }
      var value = Reflect.get(target, property, target);
      return typeof value === 'function' ? value.bind(target) : value;
    }
  });
/* ================================================================
   USE FRONTEND v489.245
   SINGLE CONTROLLER + SAFETY BOUNDARY
   ================================================================ */

var USE_PRIMARY_ENDPOINT =
  'https://living-archive-backend.onrender.com/api/query';

var USE_SECONDARY_ENDPOINT =
  'https://living-archive-backend-mirror.onrender.com/api/query';

/* Backward-compatible alias: primary remains the authoritative endpoint. */
var USE_API_ENDPOINT = USE_PRIMARY_ENDPOINT;

var USE_TRANSPORT_TIMEOUT_MS = 30000;

var HRN_PAGE_URL =
  'https://geralddaquila.com/understanding-human-systems-behavior-pressure-and-decision-making/';

var USE_FRONTEND_BUILD = 'v489.335-inline-ordered-list-normalization';
var USE_FRONTEND_AUTHORITY = 'guide-woody-scoped-controller';
var USE_HRN_HANDOFF_CONTRACT = 'relationship-v2-browser-entrance';

var GUIDE_HINT_EXAMPLES = [
  "Where should I begin with the Living Archive?",
  "What does stewardship mean here?",
  "I keep seeing the same pattern in my organization.",
  "Where can I explore Philippine systems?",
  "What is this symbol?",
  "I want to understand what is happening between us."
];

var guideHintIndex = 0;
var guideHintTimer = null;
var guideConversationHistory = [];
var guideLastRecommendation = null;
var guideSafetyActive = false;
var guideSafetySessionOperation = null;
var guideSafetyQuestion = '';
var guideSafetyState = '';
var guideSafetyLocationRequired = false;
var guideSafetyCountry = '';
var guideSafetyLocationRefused = false;


/* ================================================================
   CONVERSATION / OPERATION OWNERSHIP
   One parent generation governs every conversation-bound child operation.
   A reset or new main inquiry revokes the parent synchronously. Completion
   releases only the exact operation instance that acquired a slot.
   ================================================================ */

var guideConversationGeneration = 0;
var guideOperationSequence = 0;
var guideOperations = Object.create(null);
var guideOperationSlots = Object.create(null);

function invalidateGuideConversation() {
  guideConversationGeneration += 1;
  Object.keys(guideOperations).forEach(function (id) {
    guideOperations[id].active = false;
    delete guideOperations[id];
  });
  Object.keys(guideOperationSlots).forEach(function (slot) {
    delete guideOperationSlots[slot];
  });
  guideSafetySessionOperation = null;
  return guideConversationGeneration;
}

function beginGuideConversation() {
  return invalidateGuideConversation();
}

function beginGuideOperation(kind, slot) {
  var slotName = slot ? String(slot) : '';
  if (slotName && guideOperationSlots[slotName]) {
    var previous = guideOperationSlots[slotName];
    previous.active = false;
    delete guideOperations[String(previous.id)];
    delete guideOperationSlots[slotName];
  }

  var operation = {
    id: ++guideOperationSequence,
    generation: guideConversationGeneration,
    kind: String(kind || 'operation'),
    slot: slotName,
    active: true
  };
  guideOperations[String(operation.id)] = operation;
  if (slotName) guideOperationSlots[slotName] = operation;
  return operation;
}

function ownsGuideOperation(operation) {
  if (!operation || operation.active !== true) return false;
  if (operation.generation !== guideConversationGeneration) return false;
  if (guideOperations[String(operation.id)] !== operation) return false;
  if (operation.slot && guideOperationSlots[operation.slot] !== operation) return false;
  return true;
}

function releaseGuideOperation(operation) {
  if (!operation || guideOperations[String(operation.id)] !== operation) return false;
  operation.active = false;
  delete guideOperations[String(operation.id)];
  if (operation.slot && guideOperationSlots[operation.slot] === operation) {
    delete guideOperationSlots[operation.slot];
  }
  return true;
}

function ensureGuideSafetySession() {
  if (ownsGuideOperation(guideSafetySessionOperation)) return guideSafetySessionOperation;
  guideSafetySessionOperation = beginGuideOperation('safety-session', 'safety-session');
  return guideSafetySessionOperation;
}

/* ================================================================
   QUERY FIELD PRESENTATION + AUTO-GROW
   ================================================================
   This controller owns only the main Guide query field. It reinforces the
   18px presentation at runtime and grows the field with wrapped content.
   The field remains bounded so a long question does not consume the page.
*/

function applyGuideQueryFieldPresentation() {

  var input = document.getElementById('archive-query-input');

  if (!input) return;

  input.style.setProperty('font-size', '19px', 'important');
  input.style.setProperty('line-height', '1.55', 'important');
  input.style.setProperty('font-weight', '400', 'important');
  input.style.setProperty('max-height', '300px', 'important');
  input.style.setProperty('box-sizing', 'border-box', 'important');
}

function resizeGuideQueryInput() {

  var input = document.getElementById('archive-query-input');

  if (!input) return;

  var maxHeight = 300;

  input.style.setProperty('height', 'auto', 'important');

  var targetHeight = Math.max(
    120,
    Math.min(input.scrollHeight, maxHeight)
  );

  input.style.setProperty(
    'height',
    targetHeight + 'px',
    'important'
  );

  input.style.setProperty(
    'overflow-y',
    input.scrollHeight > maxHeight ? 'auto' : 'hidden',
    'important'
  );
}

function initializeGuideQueryField() {

  var input = document.getElementById('archive-query-input');

  if (!input || input.dataset.useQueryFieldInitialized === '1') return;

  input.dataset.useQueryFieldInitialized = '1';

  applyGuideQueryFieldPresentation();
  resizeGuideQueryInput();

  input.addEventListener('input', resizeGuideQueryInput);
  input.addEventListener('change', resizeGuideQueryInput);

  window.addEventListener('resize', resizeGuideQueryInput);
}

/* ================================================================
   HINT ROTATION
   ================================================================ */

function setGuideHint(index, animate) {

  var input = document.getElementById('archive-query-input');

  if (!input) return;
  if (input.value.trim()) return;

  guideHintIndex =
    ((index % GUIDE_HINT_EXAMPLES.length) +
      GUIDE_HINT_EXAMPLES.length) %
    GUIDE_HINT_EXAMPLES.length;

  var nextHint = GUIDE_HINT_EXAMPLES[guideHintIndex];

  var reduceMotion =
    window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (!animate || reduceMotion) {

    input.classList.remove('guide-hint-fading');
    input.classList.add('guide-hint-ready');
    input.placeholder = nextHint;

    return;
  }

  input.classList.remove('guide-hint-ready');
  input.classList.add('guide-hint-fading');

  window.setTimeout(function () {

    var currentInput =
      document.getElementById('archive-query-input');

    if (!currentInput || currentInput.value.trim()) return;

    currentInput.placeholder = nextHint;

    window.requestAnimationFrame(function () {

      currentInput.classList.remove('guide-hint-fading');
      currentInput.classList.add('guide-hint-ready');

    });

  }, 320);
}

function startGuideHintRotation() {

  if (guideHintTimer) {
    clearInterval(guideHintTimer);
  }

  setGuideHint(guideHintIndex);

  guideHintTimer = setInterval(function () {

    var input =
      document.getElementById('archive-query-input');

    if (
      !input ||
      input.value.trim() ||
      document.activeElement === input
    ) {
      return;
    }

    setGuideHint(guideHintIndex + 1, true);

  }, 4500);
}

function stopGuideHintRotation() {

  if (guideHintTimer) {
    clearInterval(guideHintTimer);
    guideHintTimer = null;
  }
}

function initializeGuideHints() {

  initializeGuideQueryField();

  var input =
    document.getElementById('archive-query-input');

  if (!input) return;

  input.placeholder =
    GUIDE_HINT_EXAMPLES[guideHintIndex];

  input.addEventListener('focus', function () {
    stopGuideHintRotation();
  });

  input.addEventListener('blur', function () {

    if (!input.value.trim()) {
      startGuideHintRotation();
    }

  });

  startGuideHintRotation();
}

/* ================================================================
   ESCAPING
   ================================================================ */

function normalizeGuideInlineOrderedListItems(value) {
  var text = String(value == null ? '' : value);
  var start = text.search(/:\s+1\.\s+/);
  if (start < 0 || !/\s+2\.\s+/.test(text.slice(start))) return text;
  var prefix = text.slice(0, start).replace(/\s+$/, '') + ':\n\n';
  var list = text.slice(start).replace(/^:\s+1\.\s+/, '1. ');
  for (var number = 2; number <= 9; number += 1) {
    var marker = new RegExp('\\s+' + number + '\\.\\s+', 'g');
    list = list.replace(marker, '\n' + number + '. ');
  }
  return prefix + list;
}

function renderGuideAnswerContent(target, rawValue) {
  if (!target) return false;
  var text = String(rawValue == null ? '' : rawValue).trim();
  var slash = String.fromCharCode(92);
  text = text.split(slash + 'r' + slash + 'n').join('\n')
    .split(slash + 'r').join('\n')
    .split(slash + 'n').join('\n');
  text = text.replace(/\r\n?/g, '\n').replace(/\n{3,}/g, '\n\n');
  text = normalizeGuideInlineOrderedListItems(text);
  var html = '';
  try {
    if (typeof marked !== 'undefined' && marked && typeof marked.parse === 'function') {
      html = marked.parse(text);
    } else {
      html = text.split(/\n{2,}/).map(function (paragraph) {
        return '<p>' + escapeHtml(paragraph).replace(/\n/g, '<br>') + '</p>';
      }).join('');
    }
  } catch (markdownError) {
    console.error('The Guide Markdown renderer failed; using structural paragraph fallback.', markdownError);
    html = text.split(/\n{2,}/).map(function (paragraph) {
      return '<p>' + escapeHtml(paragraph).replace(/\n/g, '<br>') + '</p>';
    }).join('');
  }
  if (window.LivingArchiveAnswerDoorway && typeof window.LivingArchiveAnswerDoorway.sanitizeMarkdown === 'function') {
    target.replaceChildren(window.LivingArchiveAnswerDoorway.sanitizeMarkdown(html));
  } else {
    var fragment = document.createDocumentFragment();
    text.split(/\n{2,}/).forEach(function (paragraph) {
      if (!paragraph.trim()) return;
      var node = document.createElement('p');
      node.textContent = paragraph.trim();
      fragment.appendChild(node);
    });
    target.replaceChildren(fragment);
  }
  target.classList.add('guide-answer-content');
  target.setAttribute('aria-label', 'Guide answer');
  return true;
}

function escapeHtml(value) {

  return String(value == null ? '' : value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');

}

/* ================================================================
   VISITOR-LANGUAGE RESPONSE BOUNDARY
   ================================================================
   The backend is authoritative for visitor-language composition.
   The browser adds defense in depth: known implementation metadata must
   never be rendered even if a stale/malformed backend response escapes.
   This is a rejection boundary, not a rewriting layer.
*/

function hasInternalGuideLanguage(value) {

  var text = String(value || '');

  return /(?:\[\s*(?:evidence excerpt|canonical evidence|supplied evidence|internal interpretation|retrieval|synthesis|processing layer|provider|model|route|handoff)\s*\]|evidence excerpt bounded by USE|canonical evidence|supplied evidence|internal interpretation|bounded by USE|processing layer|retrieval layer|synthesis layer|machine-facing|implementation metadata)/i.test(text);

}

function assertVisitorLanguageBoundary(data) {

  if (!data || typeof data !== 'object') {
    throw new Error('Invalid Guide response envelope');
  }

  var response = String(data.response || '').trim();

  if (response && hasInternalGuideLanguage(response)) {
    console.error(
      'The Guide visitor-language boundary rejected internal response metadata.'
    );

    throw new Error(
      'Guide response failed visitor-language boundary'
    );
  }

  return data;

}

function createGuideApplicationContractError(reason, data, response, requestLabel) {
  var error = new Error('Guide application contract rejected: ' + reason);
  error.name = 'GuideApplicationContractError';
  error.failureKind = 'application_contract';
  error.retryable = false;
  error.contractVersion = String(data && data.visitor_acceptance_contract || 'legacy');
  error.requestId = String(
    data && (data.request_id || data.correlation_id) ||
    (response && response.headers && (response.headers.get('x-request-id') || response.headers.get('x-correlation-id'))) ||
    ''
  );
  error.httpStatus = response ? response.status : 0;
  error.reason = reason;
  error.requestLabel = requestLabel || 'query';
  return error;
}

/* The backend owns substantive answer acceptance. The browser checks only
   envelope shape, supported handoff/safety forms, and visitor-language leakage. */
function validateGuideApplicationPayload(data, response, requestLabel) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    throw createGuideApplicationContractError('invalid_json_envelope', null, response, requestLabel);
  }
  if (hasAuthoritativeSafetyPayload(data)) return data;
  if (data.intent === 'RELATIONAL_HANDOFF' && data.relational_delegation && typeof data.relational_delegation === 'object') return data;
  var handoffFields = {
    GLOSSARY_HANDOFF: 'glossary_url',
    CATALOGUE_HANDOFF: 'catalogue_url',
    ATLAS_HANDOFF: 'atlas_url',
    GUIDE_NODE_HANDOFF: 'guide_node_url',
    NAVIGATOR_HANDOFF: 'navigator_url',
    GLYPH_HANDOFF: 'glyph_url',
    SYSTEMS_PH_HANDOFF: 'philippine_systems_url',
    FSD_HANDOFF: 'fsd_url',
    CASE_HANDOFF: 'case_url'
  };
  var handoffField = handoffFields[data.intent];
  if (handoffField && typeof data[handoffField] === 'string' && data[handoffField].trim()) return data;
  if (data.ok === false || data.failure_kind === 'application_contract') {
    throw createGuideApplicationContractError(
      String(data.rejection_reason || data.error_type || 'backend_application_rejection'),
      data, response, requestLabel
    );
  }
  if (typeof data.response !== 'string' || !data.response.trim()) {
    throw createGuideApplicationContractError('missing_visitor_response', data, response, requestLabel);
  }
  try {
    assertVisitorLanguageBoundary(data);
  } catch (boundaryError) {
    throw createGuideApplicationContractError('visitor_language_boundary_rejected', data, response, requestLabel);
  }
  return data;
}
/* ================================================================
   USE TRANSPORT / FAILOVER
   Primary remains authoritative. Secondary is used only for transport
   failures or explicitly retryable infrastructure HTTP responses. Application
   contract rejections and malformed successful responses are never retried.
   ================================================================ */

function useTransportRetryableStatus(status) {

  return (
    status === 500 ||
    status === 502 ||
    status === 503 ||
    status === 504 ||
    status === 522 ||
    status === 524
  );
}

async function fetchUSEEndpoint(endpoint, payload) {

  var controller =
    typeof AbortController !== 'undefined'
      ? new AbortController()
      : null;

  var timeoutId =
    controller
      ? setTimeout(function () {
          controller.abort();
        }, USE_TRANSPORT_TIMEOUT_MS)
      : null;

  try {

    return await fetch(
      endpoint,
      {
        method: 'POST',
        headers: {
          'Content-Type':
            'application/json'
        },
        body: JSON.stringify(payload),
        signal: controller
          ? controller.signal
          : undefined
      }
    );

  } finally {

    if (timeoutId) {
      clearTimeout(timeoutId);
    }

  }
}

async function fetchUSE(payload, requestLabel) {
  var attempts = [
    { name: 'primary', endpoint: USE_PRIMARY_ENDPOINT },
    { name: 'secondary', endpoint: USE_SECONDARY_ENDPOINT }
  ];
  var failures = [];

  for (var i = 0; i < attempts.length; i++) {
    var attempt = attempts[i];
    var response;
    try {
      response = await fetchUSEEndpoint(attempt.endpoint, payload);
    } catch (transportError) {
      failures.push({
        endpoint: attempt.name,
        failure_kind: 'transport',
        error: transportError && transportError.name ? transportError.name : 'network_error'
      });
      console.warn('The Guide USE transport: transport failure; trying next endpoint', {
        request: requestLabel || 'query',
        endpoint: attempt.name,
        error: transportError && transportError.name ? transportError.name : 'network_error'
      });
      continue;
    }

    var applicationPayload = null;
    try {
      applicationPayload = await response.clone().json();
    } catch (parseError) {
      if (response.ok) {
        throw createGuideApplicationContractError('invalid_json_response', null, response, requestLabel);
      }
    }

    if (applicationPayload &&
        (applicationPayload.ok === false ||
         applicationPayload.failure_kind === 'application_contract')) {
      throw createGuideApplicationContractError(
        String(applicationPayload.rejection_reason || applicationPayload.error_type || 'backend_application_rejection'),
        applicationPayload, response, requestLabel
      );
    }

    if (response.ok) {
      validateGuideApplicationPayload(applicationPayload, response, requestLabel);
      if (attempt.name === 'secondary') {
        console.info('The Guide USE transport: secondary served request', {
          request: requestLabel || 'query',
          primary_failures: failures
        });
      }
      return response;
    }

    if (!useTransportRetryableStatus(response.status)) return response;

    failures.push({
      endpoint: attempt.name,
      failure_kind: 'http_transport',
      status: response.status
    });
    console.warn('The Guide USE transport: retryable HTTP failure; trying next endpoint', {
      request: requestLabel || 'query',
      endpoint: attempt.name,
      status: response.status
    });
  }

  var failure = new Error('Both Guide endpoints failed at the transport layer.');
  failure.name = 'GuideTransportError';
  failure.failureKind = 'transport';
  failure.retryable = true;
  failure.useTransportFailures = failures;
  failure.requestLabel = requestLabel || 'query';
  throw failure;
}

/* ================================================================
   SAFETY BOUNDARY
   ================================================================ */

/*
 * Safety is authoritative if the backend explicitly declares
 * SAFETY_INTERRUPT OR supplies an authoritative safety payload.
 *
 * This is deliberately fail-closed.
 *
 * A malformed response containing safety material must never fall
 * through into ordinary USE rendering.
 */

function hasAuthoritativeSafetyPayload(data) {

  if (!data || typeof data !== 'object') {
    return false;
  }

  if (data.intent === 'SAFETY_INTERRUPT') {
    return true;
  }

  if (
    typeof data.safety_message === 'string' &&
    data.safety_message.trim()
  ) {
    return true;
  }

  if (
    typeof data.safety_question === 'string' &&
    data.safety_question.trim()
  ) {
    return true;
  }

  if (
    Array.isArray(data.safety_resources) &&
    data.safety_resources.length
  ) {
    return true;
  }

  return false;
}

function naturalizeSafetyMessage(message, isInitialTurn) {

  var text =
    String(message || '').trim();

  if (
    isInitialTurn &&
    /taking your [“"]yes[”"] seriously/i.test(text)
  ) {

    return 'Thank you for telling me. I want to take what you just said seriously.';

  }

  return text;
}

/* ================================================================
   SAFETY RESOURCES
   ================================================================ */

function renderSafetyResources(resources) {

  if (
    !Array.isArray(resources) ||
    !resources.length
  ) {
    return '';
  }

  var cards = resources.map(function (resource) {

    if (
      !resource ||
      typeof resource !== 'object'
    ) {
      return '';
    }

    var title =
      String(
        resource.title ||
        resource.display_name ||
        'Emergency or crisis support'
      ).trim();

    var phone =
      String(
        resource.phone ||
        resource.number ||
        ''
      ).trim();

    var url =
      String(
        resource.url ||
        resource.website ||
        ''
      ).trim();

    var contact = '';

    if (phone) {

      contact =
        '<a class="safety-resource-phone" href="tel:' +
        encodeURIComponent(phone) +
        '">' +
        '<span class="safety-call-label">CALL:</span>' +
        escapeHtml(phone) +
        '</a>';

    } else if (
      url &&
      /^https?:\/\//i.test(url)
    ) {

      contact =
        '<a class="safety-resource-phone" href="' +
        escapeHtml(url) +
        '" target="_blank" rel="noopener noreferrer">' +
        'Open support' +
        '</a>';

    }

    return (
      '<div class="safety-resource-card">' +
        '<div class="safety-resource-title">' +
          escapeHtml(title) +
        '</div>' +
        contact +
      '</div>'
    );

  }).join('');

  return cards
    ? '<div class="safety-resources">' +
        '<div class="safety-resources-title">Immediate help</div>' +
        cards +
      '</div>'
    : '';
}

/* ================================================================
   SAFETY FOLLOW-UP
   ================================================================ */

function setSafetyFollowupVisible(
  question,
  enabled
) {

  var wrapper =
    document.getElementById(
      'archive-safety-followup'
    );

  var questionEl =
    document.getElementById(
      'archive-safety-question'
    );

  var input =
    document.getElementById(
      'archive-safety-input'
    );

  var controls =
    document.getElementById(
      'archive-response-controls'
    );

  var container =
    document.getElementById(
      'archive-container-top'
    );

  if (
    !wrapper ||
    !questionEl ||
    !input
  ) {
    return;
  }

  if (guideOperationSlots['safety-input-focus']) {
    releaseGuideOperation(guideOperationSlots['safety-input-focus']);
  }

  if (
    !enabled ||
    !String(question || '').trim()
  ) {

    wrapper.style.display = 'none';

    if (container) {
      container.classList.remove(
        'archive-safety-active'
      );
    }

    if (controls) {
      controls.style.display = 'none';
    }

    guideSafetyQuestion = '';
    guideSafetyState = '';

    return;
  }

  questionEl.textContent =
    String(question).trim();

  input.value = '';
  input.disabled = false;

  wrapper.style.display = 'block';

  if (container) {
    container.classList.add(
      'archive-safety-active'
    );
  }

  if (controls) {
    controls.style.display = 'none';
  }

  var focusSession = guideSafetySessionOperation;
  var focusOperation = beginGuideOperation('safety-input-focus', 'safety-input-focus');
  window.setTimeout(function () {
    if (!ownsGuideOperation(focusSession) || !ownsGuideOperation(focusOperation)) return;
    if (input && input.isConnected) input.focus();
    releaseGuideOperation(focusOperation);
  }, 100);
}

function syncSafetyLocationFields() {

  var wrapper = document.getElementById('archive-safety-followup');
  var input = document.getElementById('archive-safety-input');
  if (!wrapper || !input) return;

  var existing = document.getElementById('archive-safety-location-fields');

  if (!guideSafetyLocationRequired) {
    if (existing) existing.remove();
    guideSafetyCountry = '';
    guideSafetyLocationRefused = false;
    return;
  }

  if (!existing) {
    existing = document.createElement('div');
    existing.id = 'archive-safety-location-fields';
    existing.style.margin = '0 0 12px';
    existing.style.padding = '12px 14px';
    existing.style.border = '1px solid #cfcfcf';
    existing.style.borderRadius = '12px';
    existing.style.background = '#fff';

    var label = document.createElement('label');
    label.htmlFor = 'archive-safety-country';
    label.textContent = 'To find a verified local emergency contact, what country are you in?';
    label.style.display = 'block';
    label.style.marginBottom = '8px';
    label.style.fontSize = '15px';
    label.style.lineHeight = '1.45';
    label.style.fontWeight = '600';
    label.style.color = '#222';

    var countryInput = document.createElement('input');
    countryInput.type = 'text';
    countryInput.id = 'archive-safety-country';
    countryInput.autocomplete = 'country-name';
    countryInput.placeholder = 'Country (optional)';
    countryInput.value = guideSafetyCountry;
    countryInput.style.display = 'block';
    countryInput.style.width = '100%';
    countryInput.style.boxSizing = 'border-box';
    countryInput.style.minHeight = '44px';
    countryInput.style.padding = '10px 12px';
    countryInput.style.border = '1px solid #cfcfcf';
    countryInput.style.borderRadius = '10px';
    countryInput.style.background = '#fff';
    countryInput.style.color = '#222';
    countryInput.style.font = 'inherit';
    countryInput.addEventListener('input', function() {
      guideSafetyCountry = countryInput.value.trim();
      if (guideSafetyCountry) {
        guideSafetyLocationRefused = false;
        var refusal = document.getElementById('archive-safety-location-refused');
        if (refusal) refusal.checked = false;
      }
    });

    var refusalLabel = document.createElement('label');
    refusalLabel.style.display = 'flex';
    refusalLabel.style.alignItems = 'flex-start';
    refusalLabel.style.gap = '8px';
    refusalLabel.style.marginTop = '10px';
    refusalLabel.style.fontSize = '14px';
    refusalLabel.style.lineHeight = '1.4';
    refusalLabel.style.color = '#444';

    var refusal = document.createElement('input');
    refusal.type = 'checkbox';
    refusal.id = 'archive-safety-location-refused';
    refusal.checked = guideSafetyLocationRefused;
    refusal.style.marginTop = '3px';
    refusal.addEventListener('change', function() {
      guideSafetyLocationRefused = refusal.checked;
      countryInput.disabled = refusal.checked;
      if (refusal.checked) {
        countryInput.value = '';
        guideSafetyCountry = '';
      }
    });

    var refusalText = document.createElement('span');
    refusalText.textContent = 'I’d rather not share my country.';
    refusalLabel.appendChild(refusal);
    refusalLabel.appendChild(refusalText);

    existing.appendChild(label);
    existing.appendChild(countryInput);
    existing.appendChild(refusalLabel);
    wrapper.insertBefore(existing, input);
  } else {
    var existingCountry = document.getElementById('archive-safety-country');
    var existingRefusal = document.getElementById('archive-safety-location-refused');
    if (existingCountry) existingCountry.value = guideSafetyCountry;
    if (existingRefusal) existingRefusal.checked = guideSafetyLocationRefused;
    if (existingCountry) existingCountry.disabled = guideSafetyLocationRefused;
  }
}

/* ================================================================
   SAFETY RESPONSE
   ================================================================ */

function renderSafetyResponse(data) {

  var responseText =
    document.getElementById(
      'archive-response-text'
    );

  var responseBox =
    document.getElementById(
      'archive-response-box'
    );

  var submitBtn =
    document.getElementById(
      'archive-submit-btn'
    );

  var responseControls =
    document.getElementById(
      'archive-response-controls'
    );

  if (!responseText) return;

  var visitorTurnCount =
    guideConversationHistory.filter(
      function (item) {

        return (
          item &&
          item.role === 'visitor'
        );

      }
    ).length;

  var isInitialTurn =
    visitorTurnCount === 1;

  var message =
    naturalizeSafetyMessage(
      data && data.safety_message
        ? data.safety_message
        : (
            data
              ? data.response
              : ''
          ),
      isInitialTurn
    );

  var question =
    String(
      data &&
      data.safety_question
        ? data.safety_question
        : ''
    ).trim();

  /*
   * Fail-closed continuity: an active SAFETY_INTERRUPT is never released
   * merely because a specialist response omitted its next question. The
   * backend owns the primary repair, but the browser boundary must provide
   * the same defense in depth so a transient/malformed specialist response
   * cannot strand the visitor inside a dead safety card.
   */
  var safetyReleaseReady = Boolean(
    data &&
    data.safety_release_ready
  );

  if (hasAuthoritativeSafetyPayload(data) && !safetyReleaseReady) {
    ensureGuideSafetySession();
  } else if (safetyReleaseReady && guideSafetySessionOperation) {
    releaseGuideOperation(guideSafetySessionOperation);
    guideSafetySessionOperation = null;
  }

  if (
    hasAuthoritativeSafetyPayload(data) &&
    !safetyReleaseReady &&
    !question
  ) {
    /*
     * The backend Safety Intelligence layer is the owner of the next
     * movement. The browser must never restart the safety sequence with a
     * generic opening question merely because a malformed envelope omitted
     * the explicit question. Prefer the server's structured next movement,
     * then the continuity contract, then the still-active prior question as
     * the last safe browser-level hold. This keeps the UI from inventing a
     * second safety state machine.
     */
    question = String(
      data && data.safety && data.safety.next_movement
        ? data.safety.next_movement
        : (data && data.next_movement ? data.next_movement : '')
    ).trim();

    if (!question && guideSafetyQuestion) {
      question = guideSafetyQuestion;
    }
  }

  guideSafetyQuestion = question;
  guideSafetyLocationRequired = Boolean(data && data.safety_location_required);
  guideSafetyState = String(
    data && data.safety && data.safety.state
      ? data.safety.state
      : (data && data.safety_state ? data.safety_state : '')
  ).trim();

  var note =
    String(
      data &&
      data.safety_note
        ? data.safety_note
        : ''
    ).trim();

  var resources =
    data &&
    Array.isArray(data.safety_resources)
      ? data.safety_resources
      : [];

  responseText.innerHTML =
    '<p>' +
      escapeHtml(message)
        .replace(/\n/g, '<br>') +
    '</p>' +
    (
      note
        ? '<div class="safety-note">' +
            escapeHtml(note) +
          '</div>'
        : ''
    );

  if (responseBox) {
    responseBox.style.display = 'block';
  }

  guideSafetyActive =
    Boolean(
      hasAuthoritativeSafetyPayload(data) &&
      !safetyReleaseReady
    );

  setSafetyFollowupVisible(
    question,
    guideSafetyActive
  );
  syncSafetyLocationFields();

  var resourceBox =
    document.getElementById(
      'archive-safety-resources'
    );

  if (resourceBox) {

    resourceBox.innerHTML =
      resources.length
        ? renderSafetyResources(resources)
        : '';

    resourceBox.style.display =
      resources.length
        ? 'block'
        : 'none';
  }

  var mainInput =
    document.getElementById(
      'archive-query-input'
    );

  if (submitBtn) {

    submitBtn.disabled =
      guideSafetyActive;

    submitBtn.classList.remove(
      'is-loading'
    );
    submitBtn.removeAttribute('aria-busy');
    submitBtn.setAttribute('aria-label', 'Search');
    var resetLabel = submitBtn.querySelector('.archive-button-label');
    if (resetLabel) resetLabel.textContent = 'Search';
  }

  if (mainInput) {

    mainInput.disabled =
      guideSafetyActive;

    mainInput.setAttribute(
      'aria-readonly',
      guideSafetyActive
        ? 'true'
        : 'false'
    );
  }

  if (responseControls) {
    responseControls.style.display = 'none';
  }
}

/* ================================================================
   SAFETY FOLLOW-UP SUBMISSION
   ================================================================ */

async function submitSafetyFollowup() {

  var input =
    document.getElementById(
      'archive-safety-input'
    );

  var button =
    document.getElementById(
      'archive-safety-submit-btn'
    );

  var buttonLabel = button
    ? button.querySelector('.safety-submit-label')
    : null;

  var responseText =
    document.getElementById(
      'archive-response-text'
    );

  if (!input || !button) return;
  if (ownsGuideOperation(guideOperationSlots['safety-followup'])) return;
  var safetySession = guideSafetySessionOperation;
  if (!ownsGuideOperation(safetySession)) return;

  var answer =
    input.value.trim();

  if (!answer) {
    input.focus();
    return;
  }

  if (guideOperationSlots['safety-input-focus']) releaseGuideOperation(guideOperationSlots['safety-input-focus']);
  var safetyOperation = beginGuideOperation('safety-followup', 'safety-followup');
  button.disabled = true;

  button.classList.add(
    'is-loading'
  );

  if (buttonLabel) buttonLabel.textContent = 'Sending…';

  guideConversationHistory.push({
    role: 'visitor',
    content: answer
  });

  var countryValue = guideSafetyLocationRefused ? '' : String(guideSafetyCountry || '').trim();
  var safetyLocation = guideSafetyLocationRefused
    ? { refused: true }
    : (countryValue ? { explicit_country: countryValue } : {});

  try {

    var res =
      await fetchUSE(
        {
          query: answer,
          history:
            guideConversationHistory,
          safety_active: true,
          safety_question: guideSafetyQuestion,
          safety_state: guideSafetyState,
          country: countryValue,
          explicit_country: countryValue,
          refused: guideSafetyLocationRefused,
          location: safetyLocation
        },
        'safety-followup'
      );

    if (!ownsGuideOperation(safetySession) || !ownsGuideOperation(safetyOperation)) return;

    if (!res.ok) {
      throw new Error(
        'HTTP status ' +
        res.status
      );
    }

    var data =
      await res.json();

    if (!ownsGuideOperation(safetySession) || !ownsGuideOperation(safetyOperation)) return;

    /*
     * Safety follow-ups have their own serialized in-flight guard.
     * Do not reference the main-query request token or query here: those
     * variables belong only to useGuideSubmit and are not in this scope.
     */

    /*
     * Safety remains authoritative on
     * every follow-up turn.
     */

    if (
      hasAuthoritativeSafetyPayload(data)
    ) {

      guideConversationHistory.push({
        role: 'assistant',
        content:
          data.safety_message ||
          data.response ||
          '',
        question:
          data.safety_question ||
          ''
      });

      renderSafetyResponse(data);

      return;
    }

    /*
     * A follow-up submitted from an active safety lane must never fall into
     * ordinary Guide processing merely because the response envelope is
     * malformed. The safety boundary is already active in this browser
     * session; preserve that state and ask the deterministic opening safety
     * question again rather than manufacturing an ordinary acknowledgement.
     */
    if (guideSafetyActive) {
      var continuityData = {
        intent: 'SAFETY_INTERRUPT',
        safety_message: 'I want to stay with what you just told me.',
        safety_question: guideSafetyQuestion || '',
        safety_state: guideSafetyState || 'acute_followthrough',
        safety_release_ready: false,
        safety_resources: []
      };
      guideConversationHistory.push({
        role: 'assistant',
        content: continuityData.safety_message,
        question: continuityData.safety_question
      });
      renderSafetyResponse(continuityData);
      return;
    }

    guideSafetyActive = false;
    if (guideSafetySessionOperation) {
      releaseGuideOperation(guideSafetySessionOperation);
      guideSafetySessionOperation = null;
    }

    setSafetyFollowupVisible(
      '',
      false
    );

    if (responseText) {

      responseText.innerHTML =
        '<p>' +
        escapeHtml(
          data && data.response
            ? data.response
            : 'Thank you. You can take the next step in your own time.'
        ) +
        '</p>';
    }

  } catch (error) {

    if (ownsGuideOperation(safetySession) && ownsGuideOperation(safetyOperation)) {
      guideConversationHistory.pop();
    }

    if (ownsGuideOperation(safetySession) && ownsGuideOperation(safetyOperation) && responseText) {

      responseText.innerHTML =
        "<p style='color: #b91c1c;'>" +
        "I couldn't get your response through just now. Please try again." +
        "</p>";
    }

  } finally {

    // The authoritative safety response may deliberately release its session
    // before this request's finally runs. The child submission still owns its
    // own button cleanup; reset, by contrast, invalidates both identities.
    if (ownsGuideOperation(safetyOperation)) {
      button.disabled = false;
      button.classList.remove('is-loading');
      if (buttonLabel) buttonLabel.textContent = 'Send';
      if (ownsGuideOperation(safetySession) && guideSafetyActive) {
        var focusOperation = beginGuideOperation('safety-followup-focus', 'safety-input-focus');
        window.setTimeout(function () {
          if (!ownsGuideOperation(safetySession) || !ownsGuideOperation(focusOperation)) return;
          var currentInput = document.getElementById('archive-safety-input');
          if (currentInput && currentInput.isConnected) currentInput.focus();
          releaseGuideOperation(focusOperation);
        }, 50);
      }
    }
    releaseGuideOperation(safetyOperation);
  }
}

/* ================================================================
   SAFETY CONTROLLER
   ================================================================ */

function installSafetyFollowupController() {

  if (
    guideRoot.__USE_SAFETY_FOLLOWUP_CONTROLLER__ &&
    window.__USE_SAFETY_FOLLOWUP_CONTROLLER__.build ===
      USE_FRONTEND_BUILD
  ) {
    return;
  }

  var button =
    document.getElementById(
      'archive-safety-submit-btn'
    );

  var input =
    document.getElementById(
      'archive-safety-input'
    );

  if (!button || !input) return;

  /*
   * Purge listeners left by an older Woody copy. Cloning the two interactive
   * nodes preserves their IDs/attributes while removing stale handlers that
   * cannot otherwise be cancelled from a later script instance.
   */
  var cleanButton = button.cloneNode(true);
  var cleanInput = input.cloneNode(true);

  button.parentNode.replaceChild(
    cleanButton,
    button
  );

  input.parentNode.replaceChild(
    cleanInput,
    input
  );

  button = cleanButton;
  input = cleanInput;

  button.addEventListener(
    'click',
    function (event) {
      event.preventDefault();
      event.stopImmediatePropagation();
      submitSafetyFollowup();
    },
    true
  );

  input.addEventListener(
    'keydown',
    function (event) {

      if (
        event.key === 'Enter' &&
        (
          event.ctrlKey ||
          event.metaKey
        )
      ) {

        event.preventDefault();
        event.stopImmediatePropagation();

        submitSafetyFollowup();
      }

    },
    true
  );

  window.__USE_SAFETY_FOLLOWUP_CONTROLLER__ = {
    build: USE_FRONTEND_BUILD,
    installed: true
  };
}

/* ================================================================
   RESPONSE CONTROL
   ================================================================ */

function guideHasTerminalDoorwayOmission(data) {
  // The backend's shared final boundary owns this decision for every question.
  return !!(data && data.doorway_decision === 'omit');
}

function renderAuthoritativeRecommendation(data) {
  var responseText = document.getElementById('archive-response-text');
  var container = document.getElementById('archive-recommendation');
  if (guideHasTerminalDoorwayOmission(data)) {
    if (container) {
      container.replaceChildren();
      container.style.display = 'none';
    }
    if (responseText) {
      var staleDoorway = responseText.querySelector('.archive-inline-recommendation');
      if (staleDoorway) staleDoorway.remove();
    }
    guideLastRecommendation = null;
    console.info('The Guide respected the terminal no-doorway decision.', { build: USE_FRONTEND_BUILD });
    return;
  }
  var recommendation =
    data && typeof data === 'object'
      ? (
          (data.recommendation && typeof data.recommendation === 'object' && data.recommendation) ||
          (data.authoritative_doorway && typeof data.authoritative_doorway === 'object' && data.authoritative_doorway) ||
          (data.canonical_doorway && typeof data.canonical_doorway === 'object' && data.canonical_doorway) ||
          null
        )
      : null;

  // The Guide API's canonical pathway contract uses selected[] + why_each[id].
  // Adapt that authoritative shape here instead of silently dropping a doorway
  // merely because it is not wrapped in recommendation{}.
  if (!recommendation && data && typeof data === 'object' &&
      Array.isArray(data.selected) && data.why_each && typeof data.why_each === 'object') {
    for (var selectedIndex = 0; selectedIndex < data.selected.length; selectedIndex++) {
      var selectedItem = data.selected[selectedIndex];
      if (!selectedItem || typeof selectedItem !== 'object') continue;
      var selectedId = typeof selectedItem.id === 'string' ? selectedItem.id : String(selectedItem.id || '');
      var selectedRationale = selectedId && typeof data.why_each[selectedId] === 'string'
        ? data.why_each[selectedId].trim()
        : '';
      if (selectedItem.title && selectedItem.url && selectedRationale) {
        recommendation = {
          title: selectedItem.title,
          url: selectedItem.url,
          rationale: selectedRationale,
          kind: 'related'
        };
        break;
      }
    }
  }

  // Compatibility recovery: response adapters may preserve the flat canonical
  // doorway tuple while translating or omitting the nested recommendation.
  // Reconstruct only from explicit backend fields; never infer a destination.
  if (!recommendation && data && typeof data === 'object') {
    var flatTitle = typeof data.doorway_title === 'string' ? data.doorway_title.trim() : '';
    var flatUrl = typeof data.doorway_url === 'string' ? data.doorway_url.trim() : '';
    var flatRationale = typeof data.doorway_rationale === 'string' ? data.doorway_rationale.trim() : '';
    if (flatTitle && flatUrl && flatRationale) {
      recommendation = {
        title: flatTitle,
        url: flatUrl,
        rationale: flatRationale,
        kind: 'related'
      };
    }
  }

  if (container) {
    container.replaceChildren();
    container.style.display = 'none';
  }
  if (responseText) {
    var prior = responseText.querySelector('.archive-inline-recommendation');
    if (prior) prior.remove();
  }

  var helper = window.LivingArchiveAnswerDoorway;
  var normalized = helper && typeof helper.normalize === 'function'
    ? helper.normalize(recommendation)
    : null;

  if (!normalized) {
    guideLastRecommendation = null;
    console.warn('The Guide doorway was omitted because its canonical destination or rationale did not pass the shared boundary.', {
      hasRecommendation: !!recommendation,
      build: USE_FRONTEND_BUILD
    });
    return;
  }

  guideLastRecommendation = {
    title: normalized.title,
    url: normalized.url,
    rationale: normalized.rationale
  };

  var staging = document.createElement('div');
  if (!helper.render(staging, normalized) || !staging.firstElementChild) return;
  var block = staging.firstElementChild;
  block.classList.add('archive-inline-recommendation');

  // Keep the canonical continuation in its dedicated sibling region.
  // The answer node is only a compatibility fallback for older embeds.
  if (container) {
    container.replaceChildren(block);
    container.style.display = 'block';
  } else if (responseText) {
    responseText.appendChild(block);
  }
}

function configureResponseControl(
  responseTextValue
) {

  var controls =
    document.getElementById(
      'archive-response-controls'
    );

  var button =
    controls
      ? controls.querySelector(
          '.reset-btn'
        )
      : null;

  var icon =
    document.getElementById(
      'archive-response-control-icon'
    );

  var label =
    document.getElementById(
      'archive-response-control-label'
    );

  if (
    !button ||
    !icon ||
    !label
  ) {
    return;
  }

  button.classList.remove(
    'continue-inquiry'
  );

  button.setAttribute(
    'data-response-mode',
    'reset'
  );

  icon.textContent = '↺';

  label.textContent =
    'Start another question';
}

function resetGuideConversationHistory() {

  guideConversationHistory = [];

  guideSafetyActive = false;
  guideSafetyQuestion = '';
  guideSafetyState = '';
  guideSafetyLocationRequired = false;
  guideSafetyCountry = '';
  guideSafetyLocationRefused = false;
}

function handleResponseControl() {

  resetArchiveSearch();
}

/* ================================================================
   ORDINARY CONVERSATION CONTINUITY
   A visible reply surface accompanies ordinary Guide invitations.
   Safety remains authoritative and is delegated to the existing
   safety renderer whenever the backend returns a safety payload.
   ================================================================ */

function installOrdinaryFollowupStyles() {
  if (document.getElementById('archive-ordinary-followup-styles')) return;
  var style = document.createElement('style');
  style.id = 'archive-ordinary-followup-styles';
  style.textContent = [
    '.archive-ordinary-followup{margin-top:18px;padding-top:16px;border-top:1px solid #d6d6d6;}',
    '.archive-ordinary-followup-label{display:block;margin:0 0 8px;color:#444;font-size:15px;font-weight:600;line-height:1.4;}',
    '.archive-ordinary-followup textarea,.archive-ordinary-followup textarea:hover,.archive-ordinary-followup textarea:active{display:block!important;width:100%!important;max-width:100%!important;min-height:88px!important;box-sizing:border-box!important;padding:12px 14px!important;border:1px solid #cfcfcf!important;border-radius:12px!important;background:#fff!important;color:#222!important;font:inherit!important;font-size:17px!important;line-height:1.5!important;resize:vertical!important;outline:none!important;box-shadow:none!important;-webkit-appearance:none!important;appearance:none!important;}',
    '.archive-ordinary-followup textarea:focus,.archive-ordinary-followup textarea:focus-visible{border:1px solid #bdbdbd!important;outline:0!important;outline-offset:0!important;box-shadow:none!important;}',
    '.archive-ordinary-followup-actions{display:flex;justify-content:flex-end;margin-top:10px;}',
    '.archive-ordinary-followup button{min-width:100px;min-height:44px;border:0;border-radius:12px;padding:10px 18px;background:#000;color:#fff;font:inherit;font-size:16px;cursor:pointer;}',
    '.archive-ordinary-followup button:disabled{opacity:.7;cursor:wait;}',
    '.archive-ordinary-followup-status{margin-top:8px;color:#555;font-size:14px;line-height:1.4;}'
  ].join('');
  document.head.appendChild(style);
}

function renderOrdinaryFollowupPanel(response) {
  var responseText = document.getElementById('archive-response-text');
  if (!responseText || guideSafetyActive) return;
  var existing = document.getElementById('archive-ordinary-followup');
  if (existing) existing.remove();

  /*
   * A reply field belongs to an actual conversational invitation.
   * Do not add a permanent second search box beneath every answer.
   */
  var finalText = String(response || '').trim();
  var invitesReply = /\?\s*[”’"'\])}]*$/.test(finalText);
  if (!invitesReply) return;

  installOrdinaryFollowupStyles();

  var panel = document.createElement('form');
  panel.id = 'archive-ordinary-followup';
  panel.className = 'archive-ordinary-followup';
  panel.setAttribute('aria-label', 'Continue this conversation');

  var label = document.createElement('label');
  label.className = 'archive-ordinary-followup-label';
  label.setAttribute('for', 'archive-ordinary-followup-input');
  label.textContent = 'If you’d like to say more, you can reply here.';

  var input = document.createElement('textarea');
  input.id = 'archive-ordinary-followup-input';
  input.rows = 3;
  input.placeholder = 'Write your reply or ask a follow-up question…';
  input.setAttribute('aria-label', 'Your reply to The Guide');
  input.setAttribute('autocomplete', 'off');

  var actions = document.createElement('div');
  actions.className = 'archive-ordinary-followup-actions';
  var button = document.createElement('button');
  button.type = 'submit';
  button.id = 'archive-ordinary-followup-submit';
  button.textContent = 'Reply';
  actions.appendChild(button);

  var status = document.createElement('div');
  status.className = 'archive-ordinary-followup-status';
  status.id = 'archive-ordinary-followup-status';
  status.setAttribute('aria-live', 'polite');

  panel.appendChild(label);
  panel.appendChild(input);
  panel.appendChild(actions);
  panel.appendChild(status);
  responseText.appendChild(panel);

  panel.addEventListener('submit', function(event) {
    event.preventDefault();
    submitOrdinaryFollowup(panel, input, button, status);
  });
}

async function submitOrdinaryFollowup(panel, input, button, status) {
  if (ownsGuideOperation(guideOperationSlots['ordinary-followup'])) return;
  var answer = String(input.value || '').trim();
  if (!answer) { input.focus(); return; }

  var ordinaryOperation = beginGuideOperation('ordinary-followup', 'ordinary-followup');
  button.disabled = true;
  button.textContent = 'Sending…';
  status.textContent = 'The Guide is considering your reply…';
  guideConversationHistory.push({ role: 'visitor', content: answer });

  try {
    var res = await fetchUSE({
      query: answer,
      history: guideConversationHistory,
      conversation_continuation: true
    }, 'guide-followup');

    if (!ownsGuideOperation(ordinaryOperation)) return;
    if (!res.ok) throw new Error('HTTP status ' + res.status);
    var data = await res.json();
    if (!ownsGuideOperation(ordinaryOperation)) return;

    if (hasAuthoritativeSafetyPayload(data)) {
      guideConversationHistory.push({
        role: 'assistant',
        content: data.safety_message || data.response || '',
        question: data.safety_question || ''
      });
      renderSafetyResponse(data);
      return;
    }

    if (data && data.intent === 'RELATIONAL_HANDOFF' && data.relational_delegation) {
      var delegation = data.relational_delegation;
      window.location.assign(HRN_PAGE_URL + '?hrn_seed=' +
        encodeURIComponent(delegation.seed_message || answer) +
        '&hrn_session=' + encodeURIComponent(delegation.session_id || ''));
      return;
    }

    var handoffs = [
      ['GLOSSARY_HANDOFF','glossary_url'],
      ['CATALOGUE_HANDOFF','catalogue_url'],
      ['ATLAS_HANDOFF','atlas_url'],
      ['GUIDE_NODE_HANDOFF','guide_node_url'],
      ['NAVIGATOR_HANDOFF','navigator_url'],
      ['GLYPH_HANDOFF','glyph_url'],
      ['SYSTEMS_PH_HANDOFF','philippine_systems_url'],
      ['FSD_HANDOFF','fsd_url']
    ];
    for (var i = 0; i < handoffs.length; i++) {
      if (data && data.intent === handoffs[i][0] && data[handoffs[i][1]]) {
        window.location.assign(data[handoffs[i][1]]);
        return;
      }
    }

    if (!data || !data.response) throw new Error('The Guide returned no response.');
    assertVisitorLanguageBoundary(data);

    var responseText = document.getElementById('archive-response-text');
    if (!responseText) throw new Error('The response surface is unavailable.');
    renderGuideAnswerContent(responseText, data.response);

    guideConversationHistory.push({ role: 'assistant', content: data.response });
    renderAuthoritativeRecommendation(data);
    renderOrdinaryFollowupPanel(data.response);

    var responseBox = document.getElementById('archive-response-box');
    if (responseBox) responseBox.style.display = 'block';
    input.value = '';
    var nextInput = document.getElementById('archive-ordinary-followup-input');
    if (nextInput) nextInput.focus();
    console.info('The Guide ordinary conversation continued.', {
      build: USE_FRONTEND_BUILD,
      turns: guideConversationHistory.length
    });
  } catch (error) {
    if (ownsGuideOperation(ordinaryOperation)) {
      guideConversationHistory.pop();
      status.textContent = 'Your reply could not be sent just now. Please try again.';
      console.error('The Guide ordinary follow-up failed.', error);
    }
  } finally {
    if (ownsGuideOperation(ordinaryOperation) && button.isConnected) {
      button.disabled = false;
      button.textContent = 'Reply';
    }
    releaseGuideOperation(ordinaryOperation);
  }
}

/* ================================================================
   REQUEST-OWNED LOADING INTERLUDE
   The request controller owns this state directly. A document-level
   submit/click observer is intentionally not used because this controller
   stops propagation to enforce a single submission owner.
   ================================================================ */

var guideLoadingInterludeTimer = null;
var guideLoadingInterludeTransitionTimer = null;
var guideLoadingInterludeActive = false;
var guideLoadingInterludeOperation = null;
var GUIDE_LOADING_INTERLUDE_MESSAGES = [
  'Giving this question a little more room…',
  'Some questions are clearer when they are not hurried.',
  'Looking for the relationships beneath the obvious answer…',
  'A useful answer sometimes begins by resisting the first conclusion.',
  'Making room for context before drawing the lines together.',
  'Some things become clearer when the surrounding conditions are allowed to matter.',
  'Taking the time the question needs.'
];

function guidePrefersReducedMotion() {
  return !!(
    window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );
}

function showGuideLoadingInterludeMessage(index, operation) {
  var interlude = document.getElementById('archive-waiting-interlude');
  if (!guideLoadingInterludeActive || !ownsGuideOperation(operation) || guideLoadingInterludeOperation !== operation || !interlude) return;

  if (guideLoadingInterludeTransitionTimer) {
    window.clearTimeout(guideLoadingInterludeTransitionTimer);
    guideLoadingInterludeTransitionTimer = null;
  }

  if (!guidePrefersReducedMotion() && interlude.textContent) {
    // Complete the fade-out before swapping the copy, then fade the new line
    // back in. The interlude never translates or scrolls vertically.
    interlude.classList.add('is-fading');
    guideLoadingInterludeTransitionTimer = window.setTimeout(function () {
      if (!guideLoadingInterludeActive || !ownsGuideOperation(operation) || guideLoadingInterludeOperation !== operation) return;
      interlude.textContent = GUIDE_LOADING_INTERLUDE_MESSAGES[index];
      window.requestAnimationFrame(function () {
        if (!guideLoadingInterludeActive || !ownsGuideOperation(operation) || guideLoadingInterludeOperation !== operation) return;
        interlude.classList.remove('is-fading');
        guideLoadingInterludeTransitionTimer = null;
      });
    }, 540);
  } else {
    interlude.textContent = GUIDE_LOADING_INTERLUDE_MESSAGES[index];
    interlude.classList.remove('is-fading');
  }
}

function startGuideLoadingInterlude(responseText, operation) {
  if (!responseText || !ownsGuideOperation(operation)) return;

  // The loading region is a required part of the in-flight state. Recover it
  // structurally if a stale/partial WordPress fragment omitted the markup;
  // never degrade silently to a static one-line fallback.
  var interlude = document.getElementById('archive-waiting-interlude');
  if (!interlude) {
    interlude = document.createElement('div');
    interlude.id = 'archive-waiting-interlude';
    interlude.className = 'archive-waiting-interlude';
    interlude.setAttribute('role', 'status');
    interlude.setAttribute('aria-live', 'polite');
    interlude.setAttribute('aria-atomic', 'true');
    responseText.parentNode.insertBefore(interlude, responseText.nextSibling);
  }

  if (guideLoadingInterludeTimer) {
    window.clearInterval(guideLoadingInterludeTimer);
    guideLoadingInterludeTimer = null;
  }
  if (guideLoadingInterludeTransitionTimer) {
    window.clearTimeout(guideLoadingInterludeTransitionTimer);
    guideLoadingInterludeTransitionTimer = null;
  }

  guideLoadingInterludeActive = true;
  guideLoadingInterludeOperation = operation;
  var index = 0;
  responseText.style.display = 'none';
  interlude.textContent = '';
  interlude.hidden = false;
  interlude.setAttribute('role', 'status');
  interlude.setAttribute('aria-live', 'polite');
  interlude.setAttribute('aria-atomic', 'true');
  interlude.setAttribute('aria-hidden', 'false');
  showGuideLoadingInterludeMessage(index, operation);

  // Preserve the original reflective sequence and cadence. These are
  // contemplative prompts, not claims about retrieval or backend progress.
  guideLoadingInterludeTimer = window.setInterval(function () {
    if (!guideLoadingInterludeActive || !ownsGuideOperation(operation) || guideLoadingInterludeOperation !== operation) return;
    index = (index + 1) % GUIDE_LOADING_INTERLUDE_MESSAGES.length;
    showGuideLoadingInterludeMessage(index, operation);
  }, 2800);
}

function stopGuideLoadingInterlude(responseText, operation) {
  if (operation && guideLoadingInterludeOperation !== operation) return;
  guideLoadingInterludeActive = false;
  guideLoadingInterludeOperation = null;
  if (guideLoadingInterludeTimer) {
    window.clearInterval(guideLoadingInterludeTimer);
    guideLoadingInterludeTimer = null;
  }
  if (guideLoadingInterludeTransitionTimer) {
    window.clearTimeout(guideLoadingInterludeTransitionTimer);
    guideLoadingInterludeTransitionTimer = null;
  }

  var interlude = document.getElementById('archive-waiting-interlude');
  if (interlude) {
    interlude.textContent = '';
    interlude.hidden = true;
    interlude.setAttribute('aria-hidden', 'true');
    interlude.classList.remove('is-fading');
  }
  if (responseText) responseText.style.display = '';
}

/* ================================================================
   MAIN GUIDE SUBMISSION
   ================================================================ */

async function useGuideSubmit(event) {

  event.preventDefault();

  var inputEl =
    document.getElementById(
      'archive-query-input'
    );

  var responseBox =
    document.getElementById(
      'archive-response-box'
    );

  var responseText =
    document.getElementById(
      'archive-response-text'
    );

  var responseControls =
    document.getElementById(
      'archive-response-controls'
    );

  var submitBtn =
    document.getElementById(
      'archive-submit-btn'
    );

  var submitLabel =
    submitBtn
      ? submitBtn.querySelector(
          '.archive-button-label'
        )
      : null;

  if (!inputEl || !submitBtn) {
    return;
  }

  var query =
    inputEl.value.trim();

  if (!query) {
    return;
  }

  if (guideSafetyActive) {

    var safetyInput =
      document.getElementById(
        'archive-safety-input'
      );

    if (safetyInput) {
      safetyInput.focus();
    }

    return;
  }

  // Preserve single-submit behavior without a second Boolean latch. Reset
  // revokes this exact operation slot, so a fresh inquiry is then admissible.
  if (ownsGuideOperation(guideOperationSlots['main-submit'])) return;

  beginGuideConversation();
  stopGuideLoadingInterlude(responseText);
  var mainOperation = beginGuideOperation('main-submit', 'main-submit');
  var requestToken = mainOperation.id;

  resetGuideConversationHistory();
  guideLastRecommendation = null;

  guideConversationHistory.push({
    role: 'visitor',
    content: query
  });

  /*
   * Immediate visitor feedback while USE
   * determines the authoritative route.
   */

  submitBtn.disabled = true;

  submitBtn.classList.add(
    'is-loading'
  );

  submitBtn.setAttribute(
    'aria-busy',
    'true'
  );

  submitBtn.setAttribute(
    'aria-label',
    'Searching…'
  );

  if (submitLabel) {
    submitLabel.textContent = 'Searching…';
  }

  try {

    /*
     * Give the browser one paint opportunity before the network request.
     * This makes the loading state visible even when USE returns or redirects
     * very quickly, rather than leaving the visitor wondering whether the click
     * registered.
     */
    if (
      typeof requestAnimationFrame ===
    'function'
  ) {
    await new Promise(function (resolve) {
      requestAnimationFrame(resolve);
    });
  }

  if (!ownsGuideOperation(mainOperation)) return;

  if (responseControls) {
    responseControls.style.display =
      'none';
  }

  if (responseBox) {
    responseBox.style.display =
      'block';
  }

  if (responseText) {
    responseText.textContent = '';
    startGuideLoadingInterlude(responseText, mainOperation);
  }

    var res =
      await fetchUSE(
        {
          query: query
        },
        'guide-submit'
      );

    if (!ownsGuideOperation(mainOperation)) return;

    if (!res.ok) {

      throw new Error(
        'HTTP status ' +
        res.status
      );
    }

    var data =
      await res.json();

    if (!ownsGuideOperation(mainOperation)) return;

    /* ============================================================
       SITEWIDE SAFETY BOUNDARY
       ============================================================ */

    if (
      hasAuthoritativeSafetyPayload(
        data
      )
    ) {

      guideConversationHistory.push({
        role: 'assistant',
        content:
          data.safety_message ||
          data.response ||
          '',
        question:
          data.safety_question ||
          ''
      });

      renderSafetyResponse(
        data
      );

      return;
    }

    /* ============================================================
       HRN SPECIALIST HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'RELATIONAL_HANDOFF' &&
      data.relational_delegation
    ) {

      var delegation =
        data.relational_delegation;

      var seed =
        delegation.seed_message ||
        query;

      var session =
        delegation.session_id ||
        '';

      var destination =
        HRN_PAGE_URL +
        '?hrn_seed=' +
        encodeURIComponent(seed) +
        '&hrn_session=' +
        encodeURIComponent(session);

      console.info(
        'The Guide HRN handoff: contract=' +
        USE_HRN_HANDOFF_CONTRACT +
        ', session=' + session
      );

      window.location.assign(
        destination
      );

      return;
    }

    /* ============================================================
       GLOSSARY HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'GLOSSARY_HANDOFF' &&
      data.glossary_url
    ) {

      window.location.assign(
        data.glossary_url
      );

      return;
    }

    /* ============================================================
       CATALOGUE HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'CATALOGUE_HANDOFF' &&
      data.catalogue_url
    ) {

      window.location.assign(
        data.catalogue_url
      );

      return;
    }

    /* ============================================================
       ATLAS HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'ATLAS_HANDOFF' &&
      data.atlas_url
    ) {

      window.location.assign(
        data.atlas_url
      );

      return;
    }

    /* ============================================================
       GUIDE NODE HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'GUIDE_NODE_HANDOFF' &&
      data.guide_node_url
    ) {

      window.location.assign(
        data.guide_node_url
      );

      return;
    }

    /* ============================================================
       NAVIGATOR HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'NAVIGATOR_HANDOFF' &&
      data.navigator_url
    ) {

      window.location.assign(
        data.navigator_url
      );

      return;
    }

    /* ============================================================
       GLYPH HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'GLYPH_HANDOFF' &&
      data.glyph_url
    ) {

      window.location.assign(
        data.glyph_url
      );

      return;
    }

    /* ============================================================
       PHILIPPINE SYSTEMS HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'SYSTEMS_PH_HANDOFF' &&
      data.philippine_systems_url
    ) {

      window.location.assign(
        data.philippine_systems_url
      );

      return;
    }

    /* ============================================================
       FSD HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'FSD_HANDOFF' &&
      data.fsd_url
    ) {

      window.location.assign(
        data.fsd_url
      );

      return;
    }

    /* ============================================================
       CASE NAVIGATOR HANDOFF
       ============================================================ */

    if (
      data &&
      data.intent ===
        'CASE_HANDOFF' &&
      data.case_url
    ) {

      window.location.assign(
        data.case_url
      );

      return;
    }

    /* ============================================================
       FINAL SAFETY FAIL-CLOSED BOUNDARY
       ============================================================ */

    if (
      hasAuthoritativeSafetyPayload(
        data
      )
    ) {

      throw new Error(
        'Safety payload reached ordinary response boundary'
      );
    }

    /* ============================================================
       ORDINARY USE RESPONSE
       ============================================================ */

    if (
      data &&
      data.response
    ) {

      /*
       * Final browser-side defense in depth. Do not sanitize/rewrite here:
       * the backend owns the visitor voice. If internal metadata survives
       * the backend boundary, refuse to render it rather than exposing it.
       */
      assertVisitorLanguageBoundary(data);

      /*
       * Render the substantive answer first. Markdown and optional UI
       * components are non-authoritative presentation layers: a defect in
       * any of them must never erase a valid backend answer or be mislabeled
       * as a service connection failure.
       */
      if (ownsGuideOperation(mainOperation)) {
        renderGuideAnswerContent(responseText, data.response);
        responseText.dataset.guideRequestToken = String(requestToken);
        responseText.dataset.guideResponseQuery = query;
      }

      guideConversationHistory.push({
        role: 'assistant',
        content: data.response
      });

      try {
        renderAuthoritativeRecommendation(data);
      } catch (recommendationError) {
        console.error('The Guide answer rendered, but its optional recommendation UI failed.', recommendationError);
      }

      try {
        renderOrdinaryFollowupPanel(data.response);
      } catch (followupError) {
        console.error('The Guide answer rendered, but its optional follow-up UI failed.', followupError);
      }

      try {
        configureResponseControl(data.response);
        if (responseControls) responseControls.style.display = 'flex';
      } catch (controlError) {
        console.error('The Guide answer rendered, but its optional response controls failed.', controlError);
      }

    } else {

      responseText.innerHTML =
        '<p>No matching pathways found.</p>';
    }

  } catch (error) {

    console.error('The Guide request failed before a complete answer could be rendered.', error);

    if (ownsGuideOperation(mainOperation) && responseText) {
      var isApplicationRejection = error && error.name === 'GuideApplicationContractError';
      var visitorMessage = isApplicationRejection
        ? 'The Guide could not provide an answer that met its response standards. Please try rephrasing your question.'
        : 'The Guide is temporarily unavailable. Please try again shortly.';
      responseText.innerHTML = "<p style='color: #b91c1c;'>" + escapeHtml(visitorMessage) + "</p>";
      console.error('The Guide request outcome is classified.', {
        failure_kind: isApplicationRejection ? 'application_contract' : 'transport_or_unexpected',
        request_id: error && error.requestId || '',
        reason: error && error.reason || error && error.message || 'unknown'
      });
    }

  } finally {

    if (ownsGuideOperation(mainOperation)) {
      stopGuideLoadingInterlude(responseText, mainOperation);
      submitBtn.disabled = false;
      submitBtn.classList.remove('is-loading');
      submitBtn.removeAttribute('aria-busy');
      submitBtn.setAttribute('aria-label', 'Search');
      if (submitLabel) submitLabel.textContent = 'Search';
    }
    releaseGuideOperation(mainOperation);
  }
}

/* ================================================================
   SINGLE SUBMISSION OWNER
   Exactly one document-level capture listener owns Guide submissions.
   No form-level listener is installed alongside it.
   ================================================================ */

function installGuideSubmitController() {
  /*
   * Bind to this exact instance, not the document. The click owner also
   * bypasses submit-event interference from duplicate-ID forms/plugins.
   */
  var form = guideRoot.querySelector('#archive-search-form');
  var button = guideRoot.querySelector('#archive-submit-btn');

  if (!form || !button) {
    console.error('The Guide Woody controller could not find its form or Search button.');
    return;
  }

  if (form.dataset.useGuideControllerInstalled === USE_FRONTEND_BUILD) return;

  form.removeAttribute('onsubmit');
  form.setAttribute('data-use-frontend-build', USE_FRONTEND_BUILD);
  form.dataset.useGuideControllerInstalled = USE_FRONTEND_BUILD;

  function submitFromWoody(event) {
    if (event) {
      event.preventDefault();
      event.stopPropagation();
      if (typeof event.stopImmediatePropagation === 'function') event.stopImmediatePropagation();
    }
    Promise.resolve(useGuideSubmit({
      preventDefault: function () {}
    }));
  }

  button.addEventListener('click', function (event) {
    submitFromWoody(event);
  }, true);

  form.addEventListener('submit', function (event) {
    submitFromWoody(event);
  }, true);

  guideRoot.__USE_GUIDE_DELEGATED_SUBMIT_CONTROLLER__ = USE_FRONTEND_BUILD;
  guideRoot.__USE_GUIDE_FRONTEND_CONTROLLER__ = {
    build: USE_FRONTEND_BUILD,
    authority: USE_FRONTEND_AUTHORITY,
    endpoint: USE_API_ENDPOINT
  };
}

function initializeGuideFrontend() {

  initializeGuideQueryField();

  installGuideSubmitController();

  initializeGuideHints();


  installSafetyFollowupController();
}

if (
  document.readyState ===
  'loading'
) {

  document.addEventListener(
    'DOMContentLoaded',
    initializeGuideFrontend
  );

} else {

  initializeGuideFrontend();
}

/* ================================================================
   RESET
   ================================================================ */

function resetArchiveSearch() {

  // Revoke every conversation-bound child synchronously before clearing UI.
  invalidateGuideConversation();
  stopGuideLoadingInterlude(
    document.getElementById('archive-response-text')
  );

  var input =
    document.getElementById(
      'archive-query-input'
    );

  var safetyInput =
    document.getElementById(
      'archive-safety-input'
    );

  var safetySubmitBtn =
    document.getElementById(
      'archive-safety-submit-btn'
    );

  var safetyFollowup =
    document.getElementById(
      'archive-safety-followup'
    );

  var submitBtn =
    document.getElementById(
      'archive-submit-btn'
    );

  resetGuideConversationHistory();

  if (input) {

    input.value = '';

    input.disabled = false;
  }

  if (submitBtn) {

    submitBtn.disabled = false;

    submitBtn.classList.remove(
      'is-loading'
    );
  }

  if (safetyInput) {

    safetyInput.value = '';

    safetyInput.disabled = false;
  }

  if (safetySubmitBtn) {
    safetySubmitBtn.disabled = false;
    safetySubmitBtn.classList.remove('is-loading');
    var safetySubmitLabel = safetySubmitBtn.querySelector('.safety-submit-label');
    if (safetySubmitLabel) safetySubmitLabel.textContent = 'Send';
  }

  if (safetyFollowup) {

    safetyFollowup.style.display =
      'none';
  }

  var safetyResources =
    document.getElementById(
      'archive-safety-resources'
    );

  if (safetyResources) {

    safetyResources.innerHTML =
      '';

    safetyResources.style.display =
      'none';
  }

  var safetyContainer =
    document.getElementById(
      'archive-container-top'
    );

  if (safetyContainer) {

    safetyContainer.classList.remove(
      'archive-safety-active'
    );
  }

  guideHintIndex = 0;

  startGuideHintRotation();

  var responseBox =
    document.getElementById(
      'archive-response-box'
    );

  if (responseBox) {

    responseBox.style.display =
      'none';
  }

  var responseControls =
    document.getElementById(
      'archive-response-controls'
    );

  if (responseControls) {

    responseControls.style.display =
      'none';
  }

  var controlButton =
    document.querySelector(
      '#archive-response-controls .reset-btn'
    );

  if (controlButton) {

    controlButton.classList.remove(
      'continue-inquiry'
    );

    controlButton.setAttribute(
      'data-response-mode',
      'reset'
    );
  }

  var controlIcon =
    document.getElementById(
      'archive-response-control-icon'
    );

  var controlLabel =
    document.getElementById(
      'archive-response-control-label'
    );

  if (controlIcon) {
    controlIcon.textContent = '↺';
  }

  if (controlLabel) {

    controlLabel.textContent =
      'Start another question';
  }

  var responseText =
    document.getElementById(
      'archive-response-text'
    );

  if (responseText) {

    responseText.innerHTML =
      '';
  }

  var recommendation =
    document.getElementById(
      'archive-recommendation'
    );

  if (recommendation) {

    recommendation.innerHTML =
      '';

    recommendation.style.display =
      'none';
  }
}

  var resetButton = guideRoot.querySelector('.reset-btn');
  if (resetButton) {
    resetButton.removeAttribute('onclick');
    resetButton.addEventListener('click', function (event) {
      event.preventDefault();
      handleResponseControl();
    });
  }

  /* SAFETY / EMERGENCY INTELLIGENCE — one A-01-owned conversation lifecycle. */
(function () {
  if (typeof renderSafetyResponse !== 'function') return;
  var originalRenderSafetyResponse = renderSafetyResponse;
  var lastEmergency = null;
  var lastCrisis = null;
  var activeCountry = '';

  function ownsSafety(session, operation) {
    return ownsGuideOperation(session) && (!operation || ownsGuideOperation(operation));
  }

  function stage(html, session, operation) {
    if (!ownsSafety(session, operation)) return false;
    var wrap = document.getElementById('archive-safety-followup');
    if (!wrap) return false;
    wrap.innerHTML = html;
    wrap.style.display = 'block';
    wrap.style.opacity = '0';
    wrap.style.transition = 'opacity .35s ease';
    requestAnimationFrame(function () {
      if (!ownsSafety(session, operation)) return;
      var current = document.getElementById('archive-safety-followup');
      if (current) current.style.opacity = '1';
    });
    return true;
  }

  function bind(id, callback, session, operation) {
    var element = document.getElementById(id);
    if (!element) return;
    element.addEventListener('click', function (event) {
      if (!ownsSafety(session, operation)) return;
      callback(event);
    }, { once: true });
  }

  function suppressLegacy() {
    var response = document.getElementById('archive-response-text');
    if (response) {
      response.innerHTML = '';
      response.style.display = 'none';
    }
    var resources = document.getElementById('archive-safety-resources');
    if (resources) {
      resources.innerHTML = '';
      resources.style.display = 'none';
    }
  }

  function displayCountry(country) {
    var value = String(country || '').trim();
    if (!/^[A-Za-z]{2}$/.test(value)) return value;
    var code = value.toUpperCase();
    try {
      if (window.Intl && Intl.DisplayNames) {
        var name = new Intl.DisplayNames(['en'], { type: 'region' }).of(code);
        if (name) return name;
      }
    } catch (error) {}
    return { AT: 'Austria', PH: 'Philippines', CA: 'Canada', US: 'United States' }[code] || code;
  }

  async function inferredCountry(session, operation) {
    try {
      var response = await fetch('/wp-json/living-archive/emergency/v1/resolve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ service_need: 'general_emergency', safety_state: 'current', location: {} })
      });
      if (!ownsSafety(session, operation)) return '';
      if (response.ok) {
        var data = await response.json();
        if (!ownsSafety(session, operation)) return '';
        var code = data && data.location && data.location.location &&
          data.location.location.country && data.location.location.country.value;
        if (code) return displayCountry(code);
      }
    } catch (error) {
      if (!ownsSafety(session, operation)) return '';
    }
    return '';
  }

  function protect(session, operation) {
    stage('<p><strong>I’m glad you told me. You don’t have to handle this moment alone.</strong></p>' +
      '<p>For right now, please move away from anything you could use to hurt yourself. If you can, bring another person into this with you.</p>' +
      '<button class="laei-cta" id="laei-safe">I have moved away</button>', session, operation);
    bind('laei-safe', function () { locate(session); }, session, operation);
  }

  function privacy(session, operation) {
    stage('<p><strong>You do not have to share your location.</strong></p>' +
      '<p>If you are in immediate danger, contact your local emergency service or go to the nearest emergency department.</p>' +
      '<button class="laei-cta" id="laei-next">Keep talking</button>', session, operation);
    bind('laei-next', function () { talk(session, operation); }, session, operation);
  }

  function manual(session, operation) {
    stage('<label for="laei-country"><strong>What country are you in?</strong></label>' +
      '<input id="laei-country" autocomplete="country-name" placeholder="Country">' +
      '<div class="laei-actions"><button class="laei-cta" id="laei-go">Continue</button>' +
      '<button class="laei-cta laei-secondary" id="laei-private">I would rather not share</button></div>', session, operation);
    bind('laei-go', function () {
      var input = document.getElementById('laei-country');
      var value = input && input.value.trim();
      if (value) resolve(value, session);
    }, session, operation);
    bind('laei-private', function () { privacy(session, operation); }, session, operation);
  }

  async function locate(session) {
    if (!ownsGuideOperation(session)) return;
    var operation = beginGuideOperation('emergency-location-inference', 'emergency-resolver');
    stage('<p aria-live="polite"><strong>Checking your location…</strong></p>', session, operation);
    var country = await inferredCountry(session, operation);
    if (!ownsSafety(session, operation)) return;
    if (country) confirmCountry(country, session, operation);
    else manual(session, operation);
  }

  function confirmCountry(country, session, operation) {
    stage('<p><strong>It looks like you may be in ' + escapeHtml(country) + '. Is that right?</strong></p>' +
      '<div class="laei-actions"><button class="laei-cta" id="laei-yes">Yes</button>' +
      '<button class="laei-cta laei-secondary" id="laei-no">No</button>' +
      '<button class="laei-cta laei-secondary" id="laei-private">I would rather not share</button></div>', session, operation);
    bind('laei-yes', function () { resolve(country, session); }, session, operation);
    bind('laei-no', function () { manual(session, operation); }, session, operation);
    bind('laei-private', function () { privacy(session, operation); }, session, operation);
  }

  async function fetchResource(country, need, session, operation) {
    try {
      var response = await fetch('/wp-json/living-archive/emergency/v1/resolve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          service_need: need,
          safety_state: 'acute',
          location: { browser_country: country, user_confirmation: true }
        })
      });
      if (!ownsSafety(session, operation) || !response.ok) return null;
      var data = await response.json();
      if (!ownsSafety(session, operation)) return null;
      var primary = (data.selection || {}).primary || {};
      var presentation = data.presentation || {};
      var number = String(primary.number || '').trim();
      return number ? {
        name: String(primary.display_name || presentation.title || ''),
        number: number
      } : null;
    } catch (error) {
      return null;
    }
  }

  async function resolve(country, session) {
    if (!ownsGuideOperation(session)) return;
    var operation = beginGuideOperation('emergency-resource-resolution', 'emergency-resolver');
    stage('<p aria-live="polite"><strong>Finding verified emergency information…</strong></p>', session, operation);
    var resources = await Promise.all([
      fetchResource(country, 'emergency', session, operation),
      fetchResource(country, 'suicidal_crisis', session, operation)
    ]);
    if (!ownsSafety(session, operation)) return;
    activeCountry = country;
    lastEmergency = resources[0];
    lastCrisis = resources[1];
    supportDecision(country, session, operation);
  }

  function supportLine(kind, resource) {
    return resource
      ? '<div class="laei-support-line"><span class="laei-support-kind">' + kind + '</span><strong>' +
        escapeHtml(resource.name) + '</strong><a class="safety-resource-phone" href="tel:' +
        encodeURIComponent(resource.number) + '">' + escapeHtml(resource.number) + '</a></div>'
      : '';
  }

  function supportBox(country) {
    var content = supportLine('Immediate danger', lastEmergency) +
      supportLine('Mental health crisis', lastCrisis);
    if (!content) {
      content = '<p><strong>I couldn’t retrieve a verified local contact for ' +
        escapeHtml(country || 'your location') + '.</strong></p>' +
        '<p>If you are in immediate danger, contact your local emergency service or go to the nearest emergency department.</p>';
    }
    return '<div class="laei-support-box" role="region" aria-label="Emergency and crisis support">' +
      '<p><strong>Support is available right now.</strong></p>' + content + '</div>';
  }

  function talk(session, operation) {
    if (!ownsSafety(session, operation)) return;
    stage(supportBox('your location') +
      '<label for="laei-talk"><strong>Take your time. What is happening right now?</strong></label>' +
      '<textarea id="laei-talk" rows="4" placeholder="You can say as much or as little as you want."></textarea>' +
      '<button class="laei-cta" id="laei-send">Share this with me</button>', session, operation);
    bind('laei-send', function () { submitTalk(session, operation); }, session, operation);
  }

  function supportDecision(country, session, operation) {
    stage(supportBox(country) +
      '<p class="laei-danger-question"><strong>Are you in immediate danger right now?</strong></p>' +
      '<div class="laei-actions"><button class="laei-cta" id="laei-dy">Yes</button>' +
      '<button class="laei-cta laei-secondary" id="laei-dn">No</button></div>', session, operation);
    bind('laei-dy', function () {
      stage(supportBox(country) +
        '<p><strong>Please contact emergency services now, or go to the nearest emergency department.</strong></p>' +
        '<button class="laei-cta" id="laei-stay">I am staying here</button>', session, operation);
      bind('laei-stay', function () { talk(session, operation); }, session, operation);
    }, session, operation);
    bind('laei-dn', function () { talk(session, operation); }, session, operation);
  }

  function fallback(text) {
    var withPerson = /someone is with me|not alone|with me/i.test(text);
    return '<p><strong>' +
      (withPerson
        ? 'I’m glad someone is with you. If you can, stay connected with them for now.'
        : 'Thank you for saying what is happening. You do not have to solve everything at once.') +
      '</strong></p><p>You remain in charge of your next step. Stay with what helps you feel safer, and use the support above if things become harder to manage.</p>';
  }

  function acceptableReply(value) {
    if (!value || value.length > 900) return false;
    return !/a practical way to approach|compare a small number of realistic options|finally, act on the best-supported option|decision clearer than jumping immediately/i.test(value);
  }

  async function submitTalk(session, parentOperation) {
    var input = document.getElementById('laei-talk');
    var text = input && input.value.trim();
    if (!text || !ownsSafety(session, parentOperation)) return;
    var operation = beginGuideOperation('emergency-provider-reply', 'emergency-provider-reply');
    guideConversationHistory.push({ role: 'visitor', content: text });
    stage(supportBox(activeCountry || 'your location') +
      '<p aria-live="polite"><strong>I’m listening…</strong></p>', session, operation);
    var reply = '';
    try {
      var response = await fetchUSE({ query: text, mode: 'safety_conversation' }, 'safety-conversation');
      if (!ownsSafety(session, operation)) return;
      if (response.ok) {
        var data = await response.json();
        if (!ownsSafety(session, operation)) return;
        var candidate = data && typeof data.response === 'string' ? data.response.trim() : '';
        if (acceptableReply(candidate)) reply = candidate;
      }
      if (!ownsSafety(session, operation)) return;
      if (reply) guideConversationHistory.push({ role: 'assistant', content: reply });
      var rendered = reply
        ? '<div class="laei-reply">' + escapeHtml(reply).replace(/\\n/g, '<br>') + '</div>'
        : fallback(text);
      stage(supportBox(activeCountry || 'your location') + rendered +
        '<div class="laei-actions"><button class="laei-cta" id="laei-more">Keep talking</button>' +
        '<button class="laei-cta laei-secondary" id="laei-pause">I’m okay for now</button></div>', session, parentOperation);
      bind('laei-more', function () { talk(session, parentOperation); }, session, parentOperation);
      bind('laei-pause', function () {
        stage(supportBox(activeCountry || 'your location') +
          '<p><strong>You’ve taken an important step by saying what is happening.</strong></p>' +
          '<p>You remain in charge of what happens next. If things become unsafe or harder to manage, use the support above. If someone is with you, stay connected with them if you can.</p>',
          session, parentOperation);
      }, session, parentOperation);
    } catch (error) {
      if (ownsSafety(session, operation)) {
        stage(supportBox(activeCountry || 'your location') + fallback(text) +
          '<div class="laei-actions"><button class="laei-cta" id="laei-more">Keep talking</button>' +
          '<button class="laei-cta laei-secondary" id="laei-pause">I’m okay for now</button></div>', session, parentOperation);
        bind('laei-more', function () { talk(session, parentOperation); }, session, parentOperation);
        bind('laei-pause', function () {
          stage(supportBox(activeCountry || 'your location') +
            '<p><strong>You’ve taken an important step by saying what is happening.</strong></p>' +
            '<p>You remain in charge of what happens next. If things become unsafe or harder to manage, use the support above. If someone is with you, stay connected with them if you can.</p>',
            session, parentOperation);
        }, session, parentOperation);
      }
    } finally {
      releaseGuideOperation(operation);
    }
  }

  renderSafetyResponse = function (data) {
    var visitors = guideConversationHistory.filter(function (item) {
      return item && item.role === 'visitor';
    }).length;
    if (visitors !== 1 || !hasAuthoritativeSafetyPayload(data)) {
      return originalRenderSafetyResponse(data);
    }

    lastEmergency = null;
    lastCrisis = null;
    activeCountry = '';
    var safetySession = ensureGuideSafetySession();
    var promptOperation = beginGuideOperation('emergency-protective-prompt', 'emergency-resolver');
    guideSafetyActive = true;
    guideSafetyQuestion = data.safety_question || 'Have you moved away from anything you could use to hurt yourself?';
    guideSafetyState = data.safety_state || 'acute';
    guideSafetyLocationRequired = true;
    var mainInput = document.getElementById('archive-query-input');
    var submitButton = document.getElementById('archive-submit-btn');
    var responseBox = document.getElementById('archive-response-box');
    var responseControls = document.getElementById('archive-response-controls');
    if (responseBox) responseBox.style.display = 'block';
    if (responseControls) responseControls.style.display = 'none';
    if (mainInput) mainInput.disabled = true;
    if (submitButton) submitButton.disabled = true;
    suppressLegacy();
    protect(safetySession, promptOperation);
  };
}());

    return true;
  }

  function startGuideWoodyController() {
    if (bootGuideWoodyController()) return;
    if (!nativeDocument.documentElement) return;
    var observer = new MutationObserver(function () {
      if (bootGuideWoodyController()) observer.disconnect();
    });
    observer.observe(nativeDocument.documentElement, { childList: true, subtree: true });
  }

  if (nativeDocument.readyState === 'loading') {
    nativeDocument.addEventListener('DOMContentLoaded', startGuideWoodyController, { once: true });
  } else {
    startGuideWoodyController();
  }

})(window, window.document);