# rc9 Next-track Decision

This decision selects the next rc9 track after review of the v1.0 planning
package. It does not authorize a release draft, version change, tag, GitHub
release, TestPyPI upload, or PyPI publication.

## Options considered

1. Prepare v0.9.0rc9 release draft
2. Publish TestPyPI
3. Publish PyPI
4. Prepare v1.0.0 release draft
5. Continue backend readiness engineering
6. Resume frontend polish
7. Prepare v1.0.0 planning package

## Decision

- selected: continue backend readiness engineering
- not selected: rc9 release draft
- not selected: TestPyPI
- not selected: PyPI
- not selected: v1.0.0 release draft
- not selected: tag/release
- not selected: version change

## Rationale

- rc9.dev0 just started.
- v1.0 planning package is review-ready but not release-approved.
- PyPI is still deferred.
- Backend evidence is strong, but release sequencing remains separate.
- Frontend polish is optional future work, not a current blocker.

## Boundary

- Current public prerelease remains v0.9.0rc8.
- Current main development version remains 0.9.0rc9.dev0.
- v0.9.0rc9 tag has not been created.
- v1.0.0 tag has not been created.
- No TestPyPI upload is approved.
- No PyPI publication is approved.
- No production-grade validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
