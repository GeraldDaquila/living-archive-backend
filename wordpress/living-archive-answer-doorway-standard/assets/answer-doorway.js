(function (window, document) {
  'use strict';

  var ALLOWED_HOST = 'geralddaquila.com';
  var GENERIC_RATIONALES = [
    'there is something here worth staying with.',
    'this gives you a concrete place to continue with the question you are carrying.',
    'there is something here worth exploring.',
    'this is a useful place to continue.',
    'this gives the question another place to go.'
  ];
  var LABELS = {
    continue: 'CONTINUE EXPLORING',
    conceptual: 'CONTINUE EXPLORING',
    related: 'CONTINUE EXPLORING'
  };

  function normalizeUrl(rawUrl) {
    if (typeof rawUrl !== 'string' || !rawUrl.trim() || rawUrl.length > 2048) return null;
    if (!/^https:\/\/geralddaquila\.com(?:\/|$)/i.test(rawUrl.trim())) return null;
    var url;
    try { url = new URL(rawUrl.trim(), window.location.origin); } catch (_) { return null; }
    if (url.protocol !== 'https:' ||
        url.hostname.toLowerCase() !== ALLOWED_HOST ||
        (url.port && url.port !== '443') ||
        url.username || url.password ||
        !url.pathname || url.pathname.charAt(0) !== '/' ||
        url.search || url.hash) return null;
    return url.href;
  }

  function isDecorativeEmojiCharacter(character) {
    var codePoint = character.codePointAt(0);
    return (codePoint >= 0x1F000 && codePoint <= 0x1FAFF) ||
      (codePoint >= 0x2600 && codePoint <= 0x27BF) ||
      (codePoint >= 0x2300 && codePoint <= 0x23FF) ||
      (codePoint >= 0x2B00 && codePoint <= 0x2BFF) ||
      (codePoint >= 0x1F1E6 && codePoint <= 0x1F1FF) ||
      (codePoint >= 0x1F3FB && codePoint <= 0x1F3FF) ||
      codePoint === 0xFE0F || codePoint === 0x200D || codePoint === 0x20E3;
  }

  // Provider titles may arrive HTML-entity encoded (for example, '&amp;').
  // Decode once as text before assigning through textContent; never inject markup.
  function decodeHtmlEntities(value) {
    var decoder = document.createElement('textarea');
    decoder.innerHTML = String(value == null ? '' : value);
    return decoder.value;
  }

  function normalizeDisplayTitle(value) {
    var decoded = decodeHtmlEntities(typeof value === 'string' ? value.trim() : '');
    var characters = Array.from(decoded);
    while (characters.length && (isDecorativeEmojiCharacter(characters[0]) || characters[0].trim() === '')) {
      characters.shift();
    }
    return characters.join('').trim();
  }

  function normalize(item) {
    if (!item || typeof item !== 'object') return null;
    var title = normalizeDisplayTitle(item.title);
    var rationale = typeof item.rationale === 'string' ? item.rationale.trim() : '';
    var rawUrl = typeof item.url === 'string' ? item.url.trim() : '';
    var safeUrl = normalizeUrl(rawUrl);
    if (!title || title.length > 180 || !rationale || rationale.length > 600 || !safeUrl) return null;
    if (GENERIC_RATIONALES.indexOf(rationale.toLowerCase()) !== -1) return null;

    return {
      title: title,
      rationale: rationale,
      url: safeUrl,
      label: LABELS[item.kind] || LABELS.continue
    };
  }

  function sanitizeMarkdown(html) {
    var template = document.createElement('template');
    template.innerHTML = String(html == null ? '' : html);
    var allowed = {
      P: true, BR: true, EM: true, STRONG: true, B: true, I: true,
      U: true, S: true, DEL: true, UL: true, OL: true, LI: true,
      BLOCKQUOTE: true, CODE: true, PRE: true, H1: true, H2: true,
      H3: true, H4: true, H5: true, H6: true, A: true, HR: true,
      TABLE: true, THEAD: true, TBODY: true, TR: true, TH: true, TD: true
    };
    var removeEntirely = {
      SCRIPT: true, STYLE: true, IFRAME: true, OBJECT: true, EMBED: true,
      SVG: true, MATH: true, IMG: true, VIDEO: true, AUDIO: true,
      SOURCE: true, LINK: true, META: true, BASE: true, FORM: true,
      INPUT: true, BUTTON: true, TEXTAREA: true, SELECT: true,
      OPTION: true, CANVAS: true
    };

    function cleanChildren(parent) {
      Array.prototype.slice.call(parent.childNodes).forEach(function (node) {
        if (node.nodeType === 3) return;
        if (node.nodeType !== 1) {
          node.remove();
          return;
        }
        var tag = node.tagName.toUpperCase();
        if (removeEntirely[tag]) {
          node.remove();
          return;
        }
        cleanChildren(node);
        if (!allowed[tag]) {
          while (node.firstChild) parent.insertBefore(node.firstChild, node);
          node.remove();
          return;
        }
        var safeHref = tag === 'A' ? normalizeUrl(node.getAttribute('href') || '') : null;
        Array.prototype.slice.call(node.attributes).forEach(function (attribute) {
          node.removeAttribute(attribute.name);
        });
        if (tag === 'A') {
          if (safeHref) node.setAttribute('href', safeHref);
          else {
            while (node.firstChild) parent.insertBefore(node.firstChild, node);
            node.remove();
          }
        }
      });
    }

    cleanChildren(template.content);
    return template.content;
  }

  function build(item) {
    var card = document.createElement('section');
    card.className = 'la-answer-doorway';
    card.setAttribute('role', 'group');
    card.setAttribute('aria-live', 'polite');
    card.setAttribute('aria-label', 'Continue exploring the Living Archive');

    var label = document.createElement('p');
    label.className = 'la-answer-doorway__label';
    label.textContent = item.label;

    var rationale = document.createElement('p');
    rationale.className = 'la-answer-doorway__rationale';
    rationale.textContent = item.rationale;

    var link = document.createElement('a');
    link.className = 'la-answer-doorway__link';
    link.href = item.url;
    link.textContent = item.title;
    link.setAttribute('aria-label', 'Continue exploring: ' + item.title);

    card.appendChild(label);
    card.appendChild(rationale);
    card.appendChild(link);
    return card;
  }

  function render(container, item) {
    if (!container || typeof container.replaceChildren !== 'function') return false;
    var normalized = normalize(item);
    container.replaceChildren();
    if (!normalized) {
      container.hidden = true;
      return false;
    }
    container.appendChild(build(normalized));
    container.hidden = false;
    return true;
  }

  function renderMany(container, items) {
    if (!container || typeof container.replaceChildren !== 'function') return 0;
    container.replaceChildren();
    if (!Array.isArray(items)) {
      container.hidden = true;
      return 0;
    }
    var fragment = document.createDocumentFragment();
    var count = 0;
    items.forEach(function (item) {
      var normalized = normalize(item);
      if (!normalized) return;
      fragment.appendChild(build(normalized));
      count += 1;
    });
    if (count) container.appendChild(fragment);
    container.hidden = count === 0;
    return count;
  }


  // Visitor readability: parse numbered procedures across inline markup.
  // Range cloning preserves emphasis and links instead of flattening rich text.
  function buildTextMap(root) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
    var nodes = [], source = '', node;
    while ((node = walker.nextNode())) {
      var value = node.nodeValue || '';
      nodes.push({ node: node, start: source.length, end: source.length + value.length });
      source += value;
    }
    return { nodes: nodes, source: source };
  }

  function cloneMappedRange(map, start, end) {
    var fragment = document.createDocumentFragment();
    if (!map || end <= start) return fragment;
    var range = document.createRange();
    var first = null, last = null;
    map.nodes.forEach(function (entry) {
      if (first || entry.end <= start || entry.start >= end) return;
      first = entry;
    });
    for (var i = map.nodes.length - 1; i >= 0; i -= 1) {
      var entry = map.nodes[i];
      if (entry.start < end && entry.end >= start) { last = entry; break; }
    }
    if (!first || !last) return fragment;
    var firstOffset = Math.max(0, start - first.start);
    var lastOffset = Math.min(last.node.nodeValue.length, end - last.start);
    range.setStart(first.node, firstOffset);
    range.setEnd(last.node, lastOffset);
    return range.cloneContents();
  }

  function trimMappedBounds(source, start, end) {
    while (start < end && /\s/.test(source.charAt(start))) start += 1;
    while (end > start && /\s/.test(source.charAt(end - 1))) end -= 1;
    return { start: start, end: end };
  }

  function splitReflectionQuestions(listItem) {
    var map = buildTextMap(listItem);
    var marker = /(?:^|\s)\(([abc])\)\s*|(?:^|\s)©\s*/g;
    var matches = [], match;
    while ((match = marker.exec(map.source)) !== null) {
      matches.push({
        label: match[1] || 'c',
        index: match.index,
        end: marker.lastIndex
      });
    }
    if (matches.length !== 3 ||
        matches[0].label !== 'a' ||
        matches[1].label !== 'b' ||
        matches[2].label !== 'c') return false;

    var introBounds = trimMappedBounds(map.source, 0, matches[0].index);
    var fragment = document.createDocumentFragment();
    if (introBounds.end > introBounds.start) {
      var intro = document.createElement('p');
      intro.appendChild(cloneMappedRange(map, introBounds.start, introBounds.end));
      fragment.appendChild(intro);
    }
    var questions = document.createElement('ol');
    questions.className = 'la-reflection-questions';
    questions.setAttribute('type', 'a');
    matches.forEach(function (entry, index) {
      var rawEnd = index + 1 < matches.length ? matches[index + 1].index : map.source.length;
      var bounds = trimMappedBounds(map.source, entry.end, rawEnd);
      if (bounds.end <= bounds.start) return;
      var question = document.createElement('li');
      question.appendChild(cloneMappedRange(map, bounds.start, bounds.end));
      questions.appendChild(question);
    });
    if (questions.children.length !== 3) return false;
    fragment.appendChild(questions);
    listItem.replaceChildren(fragment);
    return true;
  }

  function formatInlineOrderedSteps(root) {
    if (!root) return 0;
    var changed = 0;
    Array.prototype.forEach.call(root.querySelectorAll('p'), function (paragraph) {
      if (paragraph.closest('.la-visitor-steps, .la-reflection-questions')) return;
      var map = buildTextMap(paragraph);
      var source = map.source;
      var markerPattern = /(?:^|\s)([1-9]\d?)\.\s+/g;
      var matches = [], match;
      while ((match = markerPattern.exec(source)) !== null) {
        matches.push({ number: Number(match[1]), index: match.index, end: markerPattern.lastIndex });
      }
      if (matches.length < 3 || matches.length > 12) return;
      for (var i = 0; i < matches.length; i += 1) {
        if (matches[i].number !== i + 1) return;
      }

      var fragment = document.createDocumentFragment();
      var prefaceBounds = trimMappedBounds(source, 0, matches[0].index);
      if (prefaceBounds.end > prefaceBounds.start) {
        var intro = document.createElement('p');
        intro.appendChild(cloneMappedRange(map, prefaceBounds.start, prefaceBounds.end));
        fragment.appendChild(intro);
      }

      var list = document.createElement('ol');
      list.className = 'la-visitor-steps';
      matches.forEach(function (entry, index) {
        var rawEnd = index + 1 < matches.length ? matches[index + 1].index : source.length;
        var bounds = trimMappedBounds(source, entry.end, rawEnd);
        if (bounds.end <= bounds.start) return;
        var item = document.createElement('li');
        item.appendChild(cloneMappedRange(map, bounds.start, bounds.end));
        splitReflectionQuestions(item);
        list.appendChild(item);
      });
      if (list.children.length !== matches.length) return;
      fragment.appendChild(list);
      paragraph.parentNode.replaceChild(fragment, paragraph);
      changed += 1;
    });

    Array.prototype.forEach.call(root.querySelectorAll('p'), function (paragraph) {
      if (paragraph.children.length) return;
      var text = paragraph.textContent || '';
      var label = text.match(/^(Next step:)(\s*[\s\S]*)$/i);
      if (!label) return;
      paragraph.replaceChildren();
      var strong = document.createElement('strong');
      strong.textContent = label[1];
      paragraph.appendChild(strong);
      if (label[2]) paragraph.appendChild(document.createTextNode(label[2]));
      changed += 1;
    });
    return changed;
  }

  function visitorParagraphRanges(source) {
    source = String(source || '');
    if (source.length < 650 || /\n\s*\n/.test(source)) return [];
    var matches = [], matcher = /[^.!?]+[.!?](?=\s|$)/g, match;
    while ((match = matcher.exec(source)) !== null) matches.push({start: match.index, end: matcher.lastIndex});
    if (matches.length < 5) return [];
    var transition = /^(?:second(?:ly)?|third(?:ly)?|fourth(?:ly)?|fifth(?:ly)?|finally|if the checks|if these checks|the result|the conclusion|the available|a useful next step|in practice|however|by contrast|the key distinction|the practical test|another check)\b/i;
    var boundaries = [], start = 0;
    while (matches.length - start > 3) {
      var min = start + 2;
      var max = Math.min(matches.length - 2, start + 4);
      var best = min, bestScore = -Infinity;
      for (var boundary = min; boundary <= max; boundary += 1) {
        var next = source.slice(matches[boundary].start, matches[boundary].end).trim();
        var score = (transition.test(next) ? 100 : 0) - Math.abs((boundary - start) - 3);
        if (score > bestScore) { bestScore = score; best = boundary; }
      }
      boundaries.push(matches[best - 1].end);
      start = best;
    }
    var ranges = [], rangeStart = 0;
    boundaries.concat([source.length]).forEach(function (rangeEnd) {
      var bounds = trimMappedBounds(source, rangeStart, rangeEnd);
      if (bounds.end > bounds.start) ranges.push(bounds);
      rangeStart = rangeEnd;
    });
    return ranges.length >= 2 ? ranges : [];
  }

  // Final visitor-presentation safeguard. DOM ranges preserve inline emphasis
  // and links while adding paragraph blocks to long, unchunked provider output.
  function formatLongSingleBlockParagraphs(root) {
    if (!root || !root.querySelectorAll) return 0;
    var changed = 0;
    // If Markdown is unavailable and the renderer falls back to a plain text
    // node, give that text a paragraph container before applying the same rule.
    Array.prototype.slice.call(root.childNodes || []).forEach(function (node) {
      if (node.nodeType !== 3 || (node.nodeValue || '').trim().length < 650) return;
      var rawText = String(node.nodeValue || '');
      var chunks = rawText.split(/\n\s*\n/).map(function (chunk) { return chunk.trim(); }).filter(Boolean);
      var fragment = document.createDocumentFragment();
      (chunks.length ? chunks : [rawText]).forEach(function (chunk) {
        var paragraph = document.createElement('p');
        paragraph.textContent = chunk;
        fragment.appendChild(paragraph);
      });
      root.replaceChild(fragment, node);
    });
    Array.prototype.forEach.call(root.querySelectorAll('p'), function (paragraph) {
      if (paragraph.closest('.la-visitor-steps, .la-reflection-questions, .la-visitor-paragraph-chunk')) return;
      var map = buildTextMap(paragraph);
      var ranges = visitorParagraphRanges(map.source);
      if (!ranges.length) return;
      var fragment = document.createDocumentFragment();
      ranges.forEach(function (bounds) {
        var block = document.createElement('p');
        block.className = 'la-visitor-paragraph-chunk';
        block.appendChild(cloneMappedRange(map, bounds.start, bounds.end));
        fragment.appendChild(block);
      });
      if (fragment.childNodes.length >= 2) {
        paragraph.parentNode.replaceChild(fragment, paragraph);
        changed += 1;
      }
    });
    return changed;
  }

  function observeVisitorAnswer() {
    var selector = '.archive-stage-wrapper[data-guide-instance="woody"] #archive-response-text';
    var root = document.querySelector(selector);

    function attachAnswerObserver(target) {
      if (!target || target.dataset.laReadableAnswerObserver === '1') return false;
      target.dataset.laReadableAnswerObserver = '1';
      formatLongSingleBlockParagraphs(target);
      formatInlineOrderedSteps(target);
      var answerObserver = new MutationObserver(function () {
        formatLongSingleBlockParagraphs(target);
        formatInlineOrderedSteps(target);
      });
      answerObserver.observe(target, { childList: true, subtree: true, characterData: true });
      return true;
    }

    if (attachAnswerObserver(root)) return;
    if (!document.documentElement || document.documentElement.dataset.laAnswerDiscoveryObserver === '1') return;

    // The Guide shortcode can mount after DOMContentLoaded. Observe briefly
    // for its answer node, then keep observation scoped to that node.
    document.documentElement.dataset.laAnswerDiscoveryObserver = '1';
    var discoveryObserver = new MutationObserver(function () {
      var mounted = document.querySelector(selector);
      if (!mounted) return;
      attachAnswerObserver(mounted);
      discoveryObserver.disconnect();
      delete document.documentElement.dataset.laAnswerDiscoveryObserver;
    });
    discoveryObserver.observe(document.documentElement, { childList: true, subtree: true });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', observeVisitorAnswer, { once: true });
  } else {
    observeVisitorAnswer();
  }

  window.LivingArchiveAnswerDoorway = Object.freeze({
    version: '1.1.1',
    normalize: normalize,
    normalizeDisplayTitle: normalizeDisplayTitle,
    normalizeUrl: normalizeUrl,
    sanitizeMarkdown: sanitizeMarkdown,
    render: render,
    renderMany: renderMany,
    visitorParagraphRanges: visitorParagraphRanges
  });
})(window, document);
