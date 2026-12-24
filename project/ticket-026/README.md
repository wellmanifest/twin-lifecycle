# Ticket 026: Add offer-delivery lifecycle blueprint and verify twin binding drift (TL-01, TL-02)

- **ID**: ticket-026
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-24

## Goal and scope

Scope-Ecosystem tasks `wellmanifest/twin-lifecycle/tl-01` (S0, P1, seq 039) and
`wellmanifest/twin-lifecycle/tl-02` (S0, P2, seq 040):

- `TL-01`: add the 6-stage `offer-delivery/v1` blueprint
  (`standard/blueprint.offer-delivery.json`: `recon`, `variant`, `acceptance`,
  `deployment`, `handover`, `scope-change`) requiring evidence criteria and
  explicit approver roles on every fail-closed transition, routing `scope-change`
  back through `variant` -> `acceptance` without mutating an accepted snapshot.
- `TL-02`: update `docs/TWIN_BINDING.md` with the verified read-only snapshot
  of `digitaltwin-run/twin@81790df55bbcb323a927a506e45b9ab95baec3cd`, keeping
  raw-byte vs canonical-JSON digest kinds explicit and recording the `.dev` ->
  `.com` drift without creating a second implementation.

`SESSION_EXECUTION_AUTHORIZATION`: user requested implementing the next
`Scope-Ecosystem-2026-12-24-r5.2/github.com/wellmanifest` tasks on 2026-12-24.

## Acceptance criteria

- [x] AC-01: `standard/blueprint.offer-delivery.json` passes `conformance.validate_blueprint()` with all 6 stages, `initialStage=recon`, `terminalStages=[handover]`, and fail-closed evidence + approver-role transitions.
- [x] AC-02: Authorized deployment and scope-change receipts pass `validate_receipt()`, while wrong approver role (`TWINLC-AUTHORITY-001`) and unmet criteria (`TWINLC-EVIDENCE-001`) reject.
- [x] AC-03: `docs/TWIN_BINDING.md` explicitly records schema digest (raw bytes) vs blueprint digest (canonical JSON), verified `digitaltwin-run/twin` paths, `lifecycle-dsl` URL status, and the `.dev` -> `.com` drift.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 54 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
