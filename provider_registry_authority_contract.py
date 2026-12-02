"""Bounded method for resolving Primary/Secondary provider-health and registry divergence.

This is an explanatory visitor contract. It does not inspect live nodes, mutate
registry state, authorize a sync, or attest that runtime parity has been checked.
"""
import re

QUESTION = (
    "The primary and secondary servers report different provider-health information "
    "or different versions of the approved Gold Star registry. How should USE detect "
    "and resolve the inconsistency without silently changing canonical authority?"
)

_RESPONSE = """USE must separate two things that can disagree for different reasons: **provider health** (a time-sensitive observation about whether a provider or model is usable) and **Gold Star registry authority** (which approved registry content is canonical). A server's Primary or Secondary role describes its operational position; it does not, by itself, prove that its local registry copy is current or authorized.

**1. Establish the canonical reference independently of the servers.** For the Gold Star registry, use the approved artifact on the canonical GitHub `main` line as the source of content authority—not whichever Render instance responds first. Identify the exact approved commit, registry schema/contract version, and a cryptographic digest of the registry bytes. Derive the record count and approved-record set from that same artifact, and verify approval provenance and uniqueness. A human-readable version label or matching count alone is insufficient: two different files can carry the same label and count. A pull request, candidate branch, deployment label, or secondary copy does not become canonical merely by existing or responding.

**2. Compare registry identity and provider health as separate evidence streams.** Each node should report its service identity and role, deployed Git commit, registry schema version, registry digest, and derived inventory summary. Separately, provider-health observations should include provider/model, state, observation and last-success/last-failure timestamps, source, and correlation/request ID. Apply an explicit freshness limit. A stale health snapshot is not proof of a current outage; a provider-health disagreement does not establish registry corruption; and matching registry digests do not prove that provider-health observations are equally fresh.

**3. Classify the discrepancy before taking action.** Use explicit outcomes:
- **MATCH:** both nodes verify against the same authorized registry digest and their health observations are within the freshness policy.
- **REPLICATION_LAG:** one node has an older, independently verified generation and an authorized newer generation is known.
- **CANONICAL_MISMATCH:** digests or approved-record sets differ, the same version label identifies different bytes, or an unapproved/duplicate record appears.
- **STALE_HEALTH:** the health observation is older than the permitted freshness window.
- **UNVERIFIABLE:** identity, provenance, digest, generation, or authority cannot be established.

Do not collapse these states into a single “server disagreement” flag. Record both observations, their timestamps, deployed commits, digests, and the correlation ID in an append-only discrepancy event.

**4. Preserve authority while the discrepancy is unresolved.** The designated canonical source and its approval process alone may authorize a registry change. The Secondary may observe, validate, and receive an already-authorized snapshot; it cannot self-promote, create approvals, select a new canonical version, or overwrite the Primary's or GitHub's canonical record. On CANONICAL_MISMATCH or UNVERIFIABLE, freeze registry promotion, learning/adaptation admission, and replica activation. Preserve both snapshots and the last verified canonical digest. Continue only operations that do not depend on the disputed registry, subject to the existing safety and provider-routing policies. Never infer that the Primary is correct solely because it is Primary.

**5. Reconcile only against an explicitly authorized target.** An authorized operator/change record must name the target commit, registry digest, generation, reason, and approver. Verify the source artifact and approval metadata; transfer it over the authenticated existing channel; verify the digest before activation; use compare-and-swap or an equivalent atomic activation guard so a concurrent update cannot be overwritten; enforce a monotonic generation/anti-rollback check; then verify the destination digest and approved-record inventory again. Activate only after the post-transfer parity check passes. Rollback is a separate, explicit authorization to a previously verified generation—not an automatic reaction to a mismatch. If any check fails, leave the last verified state active and keep the discrepancy open.

**6. Apply provider failover without changing registry authority.** Fresh provider-health evidence may inform provider selection only under USE's already-authorized provider-bank and failover rules. If one node's health view is stale, refresh or quarantine that observation according to those rules; do not copy an older health state over a newer event simply to make dashboards agree. Provider availability must never change a Gold Star's approval status, grant runtime-transfer eligibility, or select a new canonical registry. Close the incident only when the registry identity is verified, the health observations are fresh enough for their intended use, and the audit record shows the authorized reconciliation and final parity result.

**The governing rule is: operational role is not canonical authority; provider health is not registry integrity; and replication is not approval.** When the evidence cannot establish authority, preserve the last verified canonical state, stop registry-dependent promotion, and report the discrepancy rather than guessing. This is the required control method; it is not a claim that the current Primary and Secondary have been audited or that every control described here is already implemented in the deployed system."""

def is_provider_registry_authority_question(question):
    text = re.sub(r"\s+", " ", str(question or "")).casefold()
    provider_health = bool(re.search(r"\bprovider[- ]health|provider.{0,24}(?:health|status|availability)|(?:health|status|availability).{0,24}provider\b", text))
    registry = bool(re.search(r"\b(?:gold\s*star|approved\s+registry|registry)\b", text))
    divergence = bool(re.search(r"\b(?:primary|secondary|replica|replication|different|conflict|diverg|mismatch|inconsisten|disagree)\w*\b", text))
    authority = bool(re.search(r"\b(?:canonical|authority|authoritative|resolve|reconcil\w*|silently|version|integrity|promot\w*)\b", text))
    return provider_health and registry and divergence and authority

def provider_registry_authority_response():
    return _RESPONSE

def has_provider_registry_authority_response(response):
    text = re.sub(r"\s+", " ", str(response or "")).casefold()
    required = (
        "canonical github", "main", "cryptographic digest",
        "provider-health observations", "replication_lag", "canonical_mismatch",
        "stale_health", "unverifiable", "compare-and-swap",
        "anti-rollback", "rollback is a separate, explicit authorization",
        "provider availability must never change a gold star's approval status",
        "not a claim that the current primary and secondary have been audited",
    )
    return all(token in text for token in required)
