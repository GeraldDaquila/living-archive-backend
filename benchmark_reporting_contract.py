"""Benchmark reporting contract for uneven domain-level test coverage."""
import re

QUESTION = "How should USE report a 95% benchmark success rate when some domains have very few test questions and others have extensive coverage?"
_RESPONSE = "A reported 95% benchmark success rate needs its denominator and domain distribution beside it. If some domains contain only a handful of questions while others contain hundreds, the pooled percentage can conceal weak evidence or uneven performance. Report the result at both the overall and domain levels, and distinguish observed accuracy from the strength of the evidence.\n\n**1. Show the evidence for every domain.** For each domain, report the number of questions tested, the number answered successfully, the observed rate (for example, 19/20 = 95%), and a 95% confidence interval. Use a Wilson score interval or an exact binomial interval; the interval will appropriately be wide when the sample is small. Also report a confidence interval for the overall micro-average. A simple binomial interval is appropriate only when question outcomes can reasonably be treated as independent; for clustered or repeated questions, use a cluster-aware bootstrap or a suitable hierarchical model and state the assumptions. If making an inferential claim about the macro-average, account for variation between domains rather than treating all items as interchangeable. A domain with 1/1 correct has an observed rate of 100%, but that is not strong evidence of dependable performance. Also disclose domains with no test questions.\n\n**2. Name the aggregate instead of saying only “95% overall.”**\n- **Micro-average (question-weighted):** total successful questions divided by total questions tested. Domains with more questions contribute more to this rate.\n- **Macro-average (domain-weighted):** the arithmetic mean of the domain success rates. Each domain contributes equally, regardless of its test-set size.\n- **Median domain rate:** a descriptive measure of the middle domain; it is not a pooled question-level success rate.\n\nThese measures answer different questions. State which is the preregistered primary metric, show the others as context, and never substitute one for another after seeing which produces the most favorable result.\n\n**3. Separate sparse coverage from failure.** Set minimum sample and coverage rules before evaluating results. Mark a domain below the agreed evidence threshold as **insufficient evidence / sparsely tested**, not as a pass or a failure. Do not hide it inside the aggregate, and do not invent a universal minimum after inspecting the results. Report the test-set size, sampling frame, version, date, and any known clustering or imbalance. Confidence intervals quantify sampling uncertainty; they do not repair biased or unrepresentative test questions.\n\n**4. Make the conclusion proportional to the evidence.** A 95% micro-average can support the statement that 95% of the tested questions were answered successfully. It does not, by itself, establish 95% reliability in every domain or in the wider population. Describe well-tested domains, sparse domains, and untested domains separately, and limit any generalization to what the design supports.\n\nFor this question, an unrelated “Continue Exploring” resource would add noise rather than evidence. The Guide should offer a continuation only when it has a verified resource that directly advances the benchmark-reporting question; otherwise, it should omit the card.\n\nThe governing rule is: **publish the rate, its denominator, its domain distribution, and its uncertainty together. A strong aggregate must never make weak coverage look like proven performance.**"

def is_benchmark_domain_sample_reporting_question(question):
    text = re.sub(r"\s+", " ", str(question or "")).casefold()
    benchmark = bool(re.search(r"\b(?:benchmark|test set|test questions?|evaluation)\b", text))
    rate = bool(re.search(r"\b(?:success rate|pass rate|accuracy|95\s*(?:%|percent))\b", text))
    domain_or_sample = bool(re.search(r"\b(?:domains?|sample size|sample|sparse|few (?:test )?questions?|few test items?|uneven|coverage|extensive coverage)\b", text))
    return benchmark and rate and domain_or_sample

def benchmark_domain_sample_reporting_response():
    return _RESPONSE

def has_benchmark_domain_sample_reporting_response(response):
    text = re.sub(r"\s+", " ", str(response or "")).casefold()
    return all(token in text for token in (
        "micro-average", "macro-average", "median domain rate",
        "wilson score interval", "exact binomial interval", "confidence interval for the overall micro-average",
        "insufficient evidence", "sampling frame",
        "does not, by itself, establish 95% reliability in every domain",
        "verified resource that directly advances",
    ))
