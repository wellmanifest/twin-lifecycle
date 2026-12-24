"""Conformance tests for the offer-delivery lifecycle blueprint (TL-01)."""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import conformance  # noqa: E402

OFFER_DELIVERY_PATH = ROOT / "blueprint.offer-delivery.json"


def _load_blueprint() -> dict:
    return conformance.strict_loads(OFFER_DELIVERY_PATH.read_text(encoding="utf-8"))


class OfferDeliveryBlueprintTests(unittest.TestCase):
    def test_blueprint_passes_conformance_and_covers_all_six_stages(self) -> None:
        bp = conformance.validate_blueprint(_load_blueprint())
        self.assertEqual(bp["blueprintId"], "offer-delivery")
        stage_ids = {stage["id"] for stage in bp["stages"]}
        self.assertEqual(
            stage_ids,
            {"recon", "variant", "acceptance", "deployment", "handover", "scope-change"},
        )
        self.assertEqual(bp["initialStage"], "recon")
        terminals = [stage["id"] for stage in bp["stages"] if stage["terminal"]]
        self.assertEqual(terminals, ["handover"])
        self.assertTrue(bp["immutable"])
        self.assertFalse(bp["replayExecutesTransitions"])
        self.assertFalse(bp["approvalGrantsAuthority"])
        for transition in bp["transitions"]:
            self.assertTrue(transition["failClosed"])
            self.assertTrue(transition["requiredCriteria"])
            self.assertTrue(transition["approverRoles"])

    def test_authorized_deployment_and_scope_change_receipts(self) -> None:
        doc = _load_blueprint()
        bp = conformance.validate_blueprint(doc)
        bref = conformance.ref_of(doc)

        approved_deploy = {
            "schema": conformance.SCHEMA_FAMILY,
            "kind": "transition-receipt",
            "transitionId": "transition:deploy.1",
            "requestId": "request:deploy.1",
            "twinRef": "twin://wellmanifest.com/offer/offer-1",
            "blueprint": bref,
            "action": "authorize-deployment",
            "fromStage": "acceptance",
            "toStage": "deployment",
            "status": "APPROVED",
            "baseRevision": "a" * 40,
            "aggregateVersion": 3,
            "evidenceRefs": [
                "evidence://wellmanifest.com/offer/acceptance/r1",
                "evidence://wellmanifest.com/offer/authority/r1",
            ],
            "unmetCriteria": [],
            "approvedBy": {
                "actorRef": "actor://wellmanifest.com/client-1",
                "actorClass": "human",
                "role": "role:client-approver",
            },
            "gateDecisionRef": "decision://wellmanifest.com/gates/deploy.1",
            "eventRefs": ["event://wellmanifest.com/offer/deploy-authorized.1"],
            "idempotencyKey": "idempotency:deploy-offer-1.1",
            "authorityGranted": False,
            "secretsRedacted": True,
            "recordedAt": "2026-12-24T08:45:00Z",
        }
        conformance.validate_receipt(approved_deploy, bp)

        wrong_role = copy.deepcopy(approved_deploy)
        wrong_role["approvedBy"]["role"] = "role:owner"
        with self.assertRaises(conformance.ContractError) as ctx:
            conformance.validate_receipt(wrong_role, bp)
        self.assertEqual(ctx.exception.code, "TWINLC-AUTHORITY-001")

        unmet = copy.deepcopy(approved_deploy)
        unmet["unmetCriteria"] = ["criterion:authority-verified"]
        with self.assertRaises(conformance.ContractError) as ctx2:
            conformance.validate_receipt(unmet, bp)
        self.assertEqual(ctx2.exception.code, "TWINLC-EVIDENCE-001")

        scope_change = copy.deepcopy(approved_deploy)
        scope_change.update(
            {
                "transitionId": "transition:scope-change.1",
                "requestId": "request:scope-change.1",
                "action": "request-scope-change-from-deployment",
                "fromStage": "deployment",
                "toStage": "scope-change",
                "aggregateVersion": 4,
                "approvedBy": {
                    "actorRef": "actor://wellmanifest.com/change-1",
                    "actorClass": "human",
                    "role": "role:change-approver",
                },
                "gateDecisionRef": "decision://wellmanifest.com/gates/scope-change.1",
                "eventRefs": ["event://wellmanifest.com/offer/scope-changed.1"],
                "idempotencyKey": "idempotency:scope-change-offer-1.1",
                "evidenceRefs": [
                    "evidence://wellmanifest.com/offer/change-request/r1",
                    "evidence://wellmanifest.com/offer/accepted-snapshot/r1",
                ],
            }
        )
        conformance.validate_receipt(scope_change, bp)

    def test_scope_change_requires_reacceptance_before_handover(self) -> None:
        bp = conformance.validate_blueprint(_load_blueprint())
        from_scope_change = [t for t in bp["transitions"] if t["from"] == "scope-change"]
        self.assertEqual([(t["action"], t["to"]) for t in from_scope_change], [("reopen-variant", "variant")])


if __name__ == "__main__":
    unittest.main()
