# Invocation provenance hardening checkpoint

Commits: `be94a6a9f0a43675056852194f3b4f2586334045`, `3a6923395ecaae3ff84f01c21e8c93eb84b9c31a`, `2a3c7945624c5ef0261f1d14abf0fde92ebbf1e1`, `0cfbbc2c272579796ff3efe6478464b9a910fa03`.

Phase events now carry an invocation-local opaque object token excluded from repr/equality. `TransportInvocation.enter()`, `.observe()`, and `.finish()` issue bound records. The multi-phase collector requires the entry token and identity-matches it for later phases, rejecting fabricated entry records and events from a different invocation instance with the same public ID/provider/model. Added tests for both rejection cases and adjusted success/failure sequence tests to use the invocation event factory.

**Residual boundary:** Python object-local token is an in-process consistency guard, not cryptographic proof and not protected against hostile code with access to private object attributes. It does not prove a real provider transport was called; real adapter instrumentation and downstream acceptance remain unwired. No local test execution available.
