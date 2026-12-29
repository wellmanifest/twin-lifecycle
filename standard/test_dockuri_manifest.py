# SPDX-License-Identifier: Apache-2.0
"""Conformance and live read-only invocation tests for standard/dockuri.json."""

from __future__ import annotations

import importlib
import inspect
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STD_DIR = ROOT / "standard"
MANIFEST_PATH = STD_DIR / "dockuri.json"
SECRET_PATTERN = re.compile(
    r"(?:"
    + "gh"
    + r"p_|"
    + "github_"
    + r"pat_|"
    + "sk"
    + r"-[A-Za-z0-9_-]{12,}|"
    + "AK"
    + r"IA[0-9A-Z]{16}|"
    + "PRIV"
    + r"ATE KEY|"
    + r"bearer\s+[A-Za-z0-9._-]{16,})",
    re.IGNORECASE,
)


def _load_strict(path: Path) -> dict:
    def unique_object(pairs: list[tuple[str, object]]) -> dict:
        result: dict = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


class TwinLifecycleDockuriManifestTests(unittest.TestCase):
    def _assert_closed_schema(self, schema: object, path: str) -> None:
        self.assertIsInstance(schema, dict, f"{path}: schema must be an object")
        assert isinstance(schema, dict)
        if "anyOf" in schema:
            branches = schema["anyOf"]
            self.assertIsInstance(branches, list, f"{path}.anyOf must be a list")
            self.assertTrue(branches, f"{path}.anyOf must be non-empty")
            for idx, branch in enumerate(branches):
                self._assert_closed_schema(branch, f"{path}.anyOf[{idx}]")
            return
        if "oneOf" in schema:
            branches = schema["oneOf"]
            self.assertIsInstance(branches, list, f"{path}.oneOf must be a list")
            self.assertTrue(branches, f"{path}.oneOf must be non-empty")
            for idx, branch in enumerate(branches):
                self._assert_closed_schema(branch, f"{path}.oneOf[{idx}]")
            return

        stype = schema.get("type")
        if stype == "object":
            additional = schema.get("additionalProperties")
            self.assertIsNot(additional, True, f"{path}: additionalProperties=true is open")
            props = schema.get("properties")
            if isinstance(props, dict) and props:
                for key, sub in props.items():
                    self._assert_closed_schema(sub, f"{path}.properties.{key}")
            else:
                self.assertTrue(
                    additional is False or (isinstance(additional, dict) and bool(additional)),
                    f"{path}: object schema needs closed properties or typed additionalProperties",
                )
            if isinstance(additional, dict):
                self.assertTrue(additional, f"{path}: empty additionalProperties object is open")
        elif stype == "array":
            items = schema.get("items")
            self.assertIsInstance(items, dict, f"{path}: array schema requires items object")
            self._assert_closed_schema(items, f"{path}.items")
        else:
            self.assertIsNotNone(stype, f"{path}: schema must declare type or anyOf/oneOf")

    def test_manifest_is_closed_read_only_and_secret_free(self) -> None:
        raw_text = MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertIsNone(SECRET_PATTERN.search(raw_text))

        manifest = _load_strict(MANIFEST_PATH)
        self.assertEqual(manifest["schema"], "wellmanifest.dockuri/manifest/v1")
        self.assertEqual(manifest["app"], "wellmanifest-twin-lifecycle")
        self.assertEqual(manifest["repository"], "https://github.com/wellmanifest/twin-lifecycle")
        self.assertEqual(manifest["authority"], "catalog_only_no_execution_grant")
        self.assertIs(manifest["grants_execution_authority"], False)

        ops = manifest["operations"]
        self.assertEqual(len(ops), 4)
        self.assertEqual(len({op["id"] for op in ops}), 4)
        self.assertEqual(len({op["uri"] for op in ops}), 4)

        for op in ops:
            self.assertTrue(op["uri"].startswith("proc://wellmanifest-twin-lifecycle/"))
            self.assertTrue(op["uri"].endswith("/v1"))
            self.assertTrue(op["effects"])
            self.assertTrue(set(op["effects"]).issubset({"pure", "read"}))
            self.assertEqual(op["inputSchema"]["type"], "object")
            self.assertIs(op["inputSchema"]["additionalProperties"], False)
            self._assert_closed_schema(op["outputSchema"], f"{op['id']}.outputSchema")

    def test_all_four_runtime_refs_resolve_match_signatures_and_invoke(self) -> None:
        if str(STD_DIR) not in sys.path:
            sys.path.insert(0, str(STD_DIR))
        manifest = _load_strict(MANIFEST_PATH)
        ops_by_id = {op["id"]: op for op in manifest["operations"]}
        resolved: dict[str, object] = {}
        for op in manifest["operations"]:
            rel_path, symbol = op["runtimeRef"].split(":", 1)
            self.assertTrue(rel_path.startswith("standard/"), rel_path)
            mod_name = rel_path.removeprefix("standard/").removesuffix(".py")
            module = importlib.import_module(mod_name)
            target = getattr(module, symbol, None)
            self.assertTrue(callable(target), f"{op['runtimeRef']} is not callable")
            params = set(inspect.signature(target).parameters)
            self.assertTrue(set(op["inputSchema"]["required"]).issubset(params))
            self.assertTrue(set(op["inputSchema"]["properties"]).issubset(params))
            resolved[op["id"]] = target

        import conformance
        import twin_fixtures as fx
        from twin_io import read_regular_utf8, strict_loads

        run_all_report = resolved["twin_lifecycle_run_all"]()
        run_all_schema = ops_by_id["twin_lifecycle_run_all"]["outputSchema"]
        self.assertTrue(run_all_report["ok"])
        self.assertEqual(set(run_all_report), set(run_all_schema["required"]))
        self.assertEqual(run_all_report["schema"], run_all_schema["properties"]["schema"]["const"])
        ref_req = set(run_all_schema["properties"]["referenceBlueprint"]["required"])
        self.assertEqual(set(run_all_report["referenceBlueprint"]), ref_req)
        for adv in run_all_report["adversarialRejected"]:
            self.assertEqual(set(adv), {"case", "code"})

        blueprint = resolved["twin_lifecycle_validate_blueprint"](
            strict_loads(read_regular_utf8(conformance.BLUEPRINT_PATH))
        )
        bp_schema = ops_by_id["twin_lifecycle_validate_blueprint"]["outputSchema"]
        self.assertEqual(set(blueprint), set(bp_schema["required"]))
        stage_req = set(bp_schema["properties"]["stages"]["items"]["required"])
        for stage in blueprint["stages"]:
            self.assertEqual(set(stage), stage_req)
        trans_req = set(bp_schema["properties"]["transitions"]["items"]["required"])
        trans_props = set(bp_schema["properties"]["transitions"]["items"]["properties"])
        for transition in blueprint["transitions"]:
            self.assertTrue(trans_req.issubset(transition))
            self.assertTrue(set(transition).issubset(trans_props))

        sequential = resolved["twin_lifecycle_validate_blueprint"](
            strict_loads(read_regular_utf8(conformance.VALIDATE_REPAIR_PATH))
        )
        _seq_req, _req, _state, receipt = fx.build_positive_documents(
            conformance.ref_of(blueprint), conformance.ref_of(sequential)
        )
        self.assertIsNone(resolved["twin_lifecycle_validate_receipt"](receipt, blueprint))

        target_report = resolved["twin_lifecycle_validate_targets"]([conformance.BLUEPRINT_PATH])
        target_schema = ops_by_id["twin_lifecycle_validate_targets"]["outputSchema"]
        self.assertTrue(target_report["ok"])
        self.assertEqual(set(target_report), set(target_schema["required"]))
        for checked in target_report["checkedTargets"]:
            self.assertEqual(set(checked), {"path", "kind"})


if __name__ == "__main__":
    unittest.main()
