# Plan: ticket-030

Close the 3 non-closed `outputSchema` definitions in `standard/dockuri.json` (`twin_lifecycle_run_all`, `twin_lifecycle_validate_blueprint`, `twin_lifecycle_validate_targets`) while preserving `authority: "catalog_only_no_execution_grant"`, `grants_execution_authority: false`, and all 4 operation IDs/URIs/`inputSchema` definitions.

Add recursive `_assert_closed_schema` validation and live return-shape parity checks in `standard/test_dockuri_manifest.py` with zero skips and zero edits to `standard/conformance.py`.
