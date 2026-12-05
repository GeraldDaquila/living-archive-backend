# USE Offline Manifest Command Audit

Candidate branch: `engineering/github-use-release-control-foundation`

## Exact alignment checked

The manifest's `offline-guide-registry-pilot` final pytest command contains **32 distinct test paths**. I compared the paths against the `Guide and registry regression suite` step in `.github/workflows/use-offline-candidate-gate.yml` at the same branch head.

- Candidate gate listed paths: 32
- Manifest listed paths: 32
- Gate paths absent from manifest: 0
- Manifest-only paths: 0

The manifest contains 13 suite records. A scan of their command arrays found no bracketed placeholder or workflow-listed command strings.

## Limitations and next validation

This is a source-to-source inventory consistency audit, not proof that every command is executable or dependency-complete. Full offline suite commands outside the curated pilot remain separate candidate entries; some are deliberately optional or broader-scope. The next gate enhancement should execute suites under bounded timeouts and generate evidence records directly, rather than accepting caller-supplied PASS claims as trustworthy evidence.

No live provider, visitor, Render, production, secret, or deployment interaction occurred.
