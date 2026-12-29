# Ticket 029: Split PR-34 compound task_ref into single-task tl-01 and tl-02 evidence files

- **ID**: ticket-029
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-29

## Goal and scope

- Split the invalid compound `task_ref: "wellmanifest/twin-lifecycle/tl-01+tl-02"` in `docs/evidence/PR-34.json` into two single-task `wellmanifest.urg/criterion-evidence-record/v1alpha1` envelopes:
  - `docs/evidence/PR-34.json` (`task_ref: "wellmanifest/twin-lifecycle/tl-01"`, only `wellmanifest/twin-lifecycle/tl-01#primary:990dc3c2ad06cda1`).
  - `docs/evidence/PR-34-tl02.json` (`task_ref: "wellmanifest/twin-lifecycle/tl-02"`, only `wellmanifest/twin-lifecycle/tl-02#primary:87b4a3b619206287`).
- Preserve all historical PR `#34` metadata (`head_sha`, `merge_commit: fd80810189f965f10aca6ce45937b639c76b1044`, `review_id: PRR_kwDOT4HscM8AAAABgxEGtw`, all 3 `fixture_files` SHA-256 digests, `observed_at`, `actor`, `verifier_actor`) and keep `authority: false`, `acceptance_granted: false`, `production_gate: "HOLD"`.
- No changes to `standard/*`, `docs/TWIN_BINDING.md`, or runtime state.

## Acceptance criteria

- [x] AC-01: Both `docs/evidence/PR-34.json` and `docs/evidence/PR-34-tl02.json` match `v1alpha1`, have 1-to-1 `task_ref` ↔ `criterion_id` prefix, exact `criterion_sha256[:16]` suffix, and `3/3` matching at-merge blob SHA-256 digests.
- [x] AC-02: `wellmanifest/urg` `audit_criterion_evidence_files(...)` (`PASS`, `evidence_bound: 2`), `wellmanifest/validation-attestation` `validate_urg_criterion_report(...)` (`[]`), `standard/conformance.py --all` (`ok: true`), `unittest` (`20 tests OK`), `./project/governance-check.sh` (`GOV-PASS`), and `wellman check` (`0 error(s)`) pass.
