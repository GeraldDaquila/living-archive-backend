# Multi-phase collector — prototype review

Commits: `1a8ebca5ace75e76d240698e34d8a375a825454b` (collector), `d880ef77ccc869bc0eef01bb5c11bf29fca469d8` (tests).

Added `TransportPhaseCollector` as a separate strict event collector, leaving the original one-terminal collector intact. It enforces entry first, response headers, body complete, decode complete, and parse complete in order; failure events are terminal; duplicate entry, out-of-order phases, post-terminal records, and provider/model mismatch are rejected. It exposes immutable snapshots and lists incomplete attempts.

Tests were added for complete success sequence, parse out of order, duplicate entry/post-terminal, and cross-provider/model binding.

**Important review limit:** phase collector is currently prototype code. It does not yet bind event authenticity to the invocation object's actual transport call, nor does it verify selected attempt, adapter extraction, response/output digest, or Provider Bank acceptance. It is not wired to real transport and must not be treated as runtime proof. The test suite has not run locally in this workflow.
