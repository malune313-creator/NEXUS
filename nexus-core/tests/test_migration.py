import json
import unittest
from nexus_core.engine import ValidationError
from nexus_core.migration import MigrationBundle, export_project_map, import_project_map, migrate_legacy_project_map, restore_legacy_source
from test_engine import sample

class ProjectMapMigrationTests(unittest.TestCase):
    def test_canonical_export_import_round_trip_is_stable(self):
        project=sample(); encoded=export_project_map(project); restored=import_project_map(encoded)
        self.assertEqual(restored,project); self.assertEqual(export_project_map(restored),encoded)
    def test_import_accepts_utf8_bytes_and_mapping(self):
        project=sample()
        self.assertEqual(import_project_map(export_project_map(project).encode("utf-8")),project)
        self.assertEqual(import_project_map(project),project)
    def test_invalid_json_non_object_and_invalid_utf8_rejected(self):
        for value in ("{not-json","[]",b"\xff"):
            with self.assertRaises(ValidationError): import_project_map(value)
    def test_unknown_or_legacy_schema_never_guessed(self):
        with self.assertRaises(ValidationError): import_project_map({"schema_version":"4.5.3","pipeline":{"stage":"DISCOVERY"}})
    def test_legacy_adapter_retains_lossless_source(self):
        class Adapter:
            source_schema_version="4.5.3"
            def migrate(self,source):
                result=sample(); result["project_id"]=source["project"]["id"]
                result["goal_contract"]["approved_goal"]=source["project"]["goal"]
                return result
        legacy={"schema_version":"4.5.3","project":{"id":"legacy-demo","goal":"Preserve goal"},"five_stage_pipeline":{"stage":"DELIVERY","custom":["a","b"]},"legacy_extension":{"opaque":{"field":7}}}
        bundle=migrate_legacy_project_map(legacy,Adapter())
        self.assertIsInstance(bundle,MigrationBundle)
        self.assertEqual(bundle.canonical_project["project_id"],"legacy-demo")
        self.assertEqual(restore_legacy_source(bundle),legacy)
        self.assertEqual(json.loads(export_project_map(bundle.canonical_project)),bundle.canonical_project)
    def test_adapter_version_mismatch_rejected(self):
        class Adapter:
            source_schema_version="4.5.2"
            def migrate(self,source): return sample()
        with self.assertRaises(ValidationError): migrate_legacy_project_map({"schema_version":"4.5.3"},Adapter())
    def test_invalid_adapter_output_rejected(self):
        class Adapter:
            source_schema_version="4.5.3"
            def migrate(self,source): return {"schema_version":"1.0.0"}
        with self.assertRaises(ValidationError): migrate_legacy_project_map({"schema_version":"4.5.3"},Adapter())
    def test_legacy_source_tampering_detected(self):
        class Adapter:
            source_schema_version="4.5.3"
            def migrate(self,source): return sample()
        bundle=migrate_legacy_project_map({"schema_version":"4.5.3","payload":{"keep":True}},Adapter())
        bundle.source_document["payload"]["keep"]=False
        with self.assertRaises(ValidationError): restore_legacy_source(bundle)

if __name__=="__main__": unittest.main()
