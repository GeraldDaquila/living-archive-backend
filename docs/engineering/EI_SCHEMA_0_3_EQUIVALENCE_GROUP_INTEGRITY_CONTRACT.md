# EI schema 0.3 — equivalence-group integrity contract
**Status:** Candidate engineering contract; not a release authorization.
**Base:** `main` at `ae3df67b62ef1af720a9bbb9f985cc9bf26b7023`.
**Scope:** EI backend registry validation, resource selection, presentation, and disposable WordPress REST acceptance.
**Protected work:** A-01 conversation/operation ownership and the existing visitor journey are outside this candidate's change scope.
## 1. Purpose
Schema 0.3 must make equivalence-group membership an explicit, validated backend invariant. The selector must never infer equivalence merely because two eligible resources happen to share a string value. The presenter and REST boundary must expose only a complete, validated selection.
The existing schema 0.2 implementation validates resource-to-verification references and source URL shape. Its selector groups eligible resources by `equivalence_group` and emits `MULTIPLE_EQUIVALENT` when it finds more than one member. That path does not currently prove the integrity of the group as a whole.
## 2. Normative invariants
A non-null, non-empty `equivalence_group` is valid only when all of the following hold:
1. **Group cardinality:** the complete registry contains at least two distinct resource IDs for the group.
2. **Unique membership:** a resource ID occurs once in the registry and once in the group's membership set.
3. **Explicit relationship:** every member must declare `resource_relationship: equivalent`; a shared group label alone does not establish semantic equivalence.
4. **Country coherence:** all members resolve to the same canonical country ID.
5. **Service coherence:** all members have a non-empty service-type set and share at least one service type. A selection may include a member only for a requested service supported by that member.
6. **Coverage coherence:** members have compatible coverage semantics. National members may be equivalent only to national members. Regional/local members must share the same coverage class and region identifier.
7. **Verification coherence:** all members reference the same verification record; that record explicitly maps every group member. No member may be absent from the record's `resource_ids`.
8. **Exact group-to-evidence correspondence:** the verification record's resource mapping for an equivalence group must equal the complete group membership set. A group cannot borrow evidence from an unrelated resource.
9. **Distinct normalized destinations:** no two members may resolve to the same normalized destination. For telephone resources, normalization removes whitespace, parentheses, periods, and hyphens while preserving a leading international `+` where present; alphabetic or other unexpected characters are invalid rather than silently discarded. For non-telephone methods, normalization is method-specific and must be deterministic; unsupported methods cannot be declared equivalent.
10. **Active eligibility:** only active resources with current, valid provenance may participate in a visitor selection. Retired or otherwise ineligible members cannot be silently omitted to make a malformed group appear valid.
11. **Complete presentation:** the selector and presenter must preserve every eligible member of a validated group. No fixed two-item truncation is permitted.
A resource with no equivalence group remains an ordinary standalone resource and is not subject to group cardinality checks.
## 3. Selector contract
- Validate the full registry group before selecting from it.
- If a group is malformed, fail closed. It must not return `MULTIPLE_EQUIVALENT`, `SELECTED` for a surviving fragment of that group, or callable actions from that group.
- If a group is valid and more than one member is eligible for the requested service/location, return `MULTIPLE_EQUIVALENT` with the complete member set.
- If the contract requires all group members to be co-eligible, a coverage or service mismatch is a registry integrity failure, not a reason to silently shrink the group.
- Do not use display labels, priority, array order, or matching numbers to repair invalid group data.
## 4. Presenter and REST contract
The presenter must branch on the explicit selection status and must not reconstruct or repair equivalence membership. For `MULTIPLE_EQUIVALENT`, it must render every validated alternative and preserve the group identity. For malformed, missing, or unknown selection states, it must return safe fallback guidance with no callable actions.
The disposable WordPress REST integration must exercise the real plugin bootstrap, route registration, request dispatch, selector, and presenter. A direct unit invocation is not a substitute for the REST test.
## 5. Required mutation acceptance matrix
Start from the valid GB 999/112 shared-verification fixture and mutate one invariant at a time. The complete matrix below is the required acceptance target; it is not a claim that every row already has unit and REST coverage. Current candidate tests cover the mutation cases listed in `test_ei_registry_provenance_and_expiry.php`. The disposable REST test now exercises the malformed-group matrix through real dispatch, including mixed verification IDs, country/service/coverage/region mismatch, duplicate resource IDs and destinations, unsupported methods, retired members, orphaned membership, unrelated evidence mappings, malformed telephone and service-type values, implicit equivalence, expired/future-dated/unverified evidence, and provenance-incomplete evidence. The presenter also independently rejects duplicate resource IDs. These additions are test coverage only; exact-head execution remains required before steward acceptance. Every malformed fixture must fail registry validation and must not produce callable resource actions through the REST response.
| Mutation | Required rejection |
|---|---|
| Remove one resource from the verification mapping | Incomplete shared evidence coverage |
| Add an unrelated resource to the shared verification mapping | Mapping is not the exact group membership |
| Give one member a different verification ID | Group does not share one verification record |
| Change one member's country | Cross-country group |
| Remove the only common service type | No common service eligibility |
| Change one member's coverage class | Incompatible coverage |
| Change a regional member's region ID | Incompatible geographic scope |
| Duplicate a resource ID | Duplicate membership |
| Remove `resource_relationship: equivalent` from a member | Group label alone cannot establish equivalence |
| Add a third member with a duplicate normalized telephone destination | Duplicate normalized destination |
| Use malformed or unsupported destination method | No deterministic normalization |
| Retire one member while leaving the group active | Partial/incomplete group cannot be selected |
| Remove or blank the group identifier from one member while retaining the shared verification mapping | Orphaned equivalence relationship / mapping mismatch |
| Add a second unrelated member with same group label but separate verification record | Mixed evidence group |
| Give one member an expired, future-dated, unverified, or provenance-incomplete record | Group cannot be presented as fully verified |
Positive controls:
- The unmodified GB 999/112 pair remains `MULTIPLE_EQUIVALENT`.
- Both alternatives are present in the result and visitor-facing REST response.
- The complete validated group is not truncated.
- A standalone PH 911 resource remains `SELECTED`.
- A malformed GB group returns no callable alternatives.
## 6. Provenance and live-registry migration remain separate gates
This contract does not create, infer, or recover source URLs. Exact `verification_id` equality can derive resource mappings, but it cannot establish source provenance.
The live EI baseline recorded in PR #2942 is schema 0.1, registry `2026.11.10.004`, 51 countries, 95 resources, and 59 verification records. The byte-preserved registry and plugin-tree archive are recovery artifacts, not a schema 0.3 candidate and not deployment authorization.
The candidate must not replace that full baseline with the smaller schema 0.2 fixture. Each migrated verification record must retain its historical fields while current callable status is determined by independently recovered and reviewed provenance. Records lacking qualifying provenance remain non-callable.
## 7. A-01 isolation and release controls
- Do not modify A-01 ownership, generation tokens, reset invalidation, stale-response suppression, or its existing visitor controls in this branch.
- Do not modify production WordPress, live registry data, plugin activation, remote updater configuration, or Render services.
- Keep this branch separate from PR #2951 and PR #2942.
- Require exact-head standalone PHP tests and disposable WordPress REST integration.
- Require a source diff review and explicit steward acceptance before merge.
- No deployment, registry upload, plugin activation change, or Gold Star elevation is authorized by this document.
## 8. Implementation sequence
1. Add validator-level group integrity checks and stable error codes.
2. Add mutation tests for every row in the acceptance matrix.
3. Make selector failure atomic for malformed groups and remove equivalence truncation.
4. Make presenter behavior status-driven and fail closed.
5. Extend the disposable WordPress REST integration to prove both valid and malformed group behavior.
6. Run only the candidate's targeted validation first; expand to broader CI after targeted tests pass.
7. Review the full diff and exact-head evidence before considering a pull request ready for steward review.