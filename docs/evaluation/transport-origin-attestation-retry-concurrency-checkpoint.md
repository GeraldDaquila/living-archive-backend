# Retry and concurrent attempt isolation checkpoint

Commits: `38223c8a982d23b5f5a2b7768136cfbba61b1e0c`, `08f7d4e18081e928fb75b32a66bce4686c4a720d`, `631738716e36408ba49f05896441a20e1b889223`.

The multi-phase collector now validates transitions before committing the event/state update. A rejected first entry or rejected later transition leaves the event snapshot and incomplete-attempt state unchanged. Added tests for rejected-event transactional behavior and interleaved two-attempt ordering across different provider/model pairs.

Attempt IDs remain independent: a timeout/failure for one attempt cannot be overwritten by a success on another. The collector retains both event histories in append order; it does not select a winner or claim output acceptance.

Still prototype only. No real retry orchestrator, adapter transport, selected-attempt decision, output digest, or capture verifier wired. GitHub-only source/test edits; local test execution unavailable.
