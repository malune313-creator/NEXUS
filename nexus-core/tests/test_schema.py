import json, unittest
from pathlib import Path
from jsonschema import Draft202012Validator
from test_engine import sample
from nexus_core.engine import validate_project_map

class ProjectMapSchemaTests(unittest.TestCase):
 def test_schema_is_valid_draft_2020_12(self):
  schema=json.loads(Path("nexus-core/schemas/project-map.schema.json").read_text(encoding="utf-8"))
  Draft202012Validator.check_schema(schema)
 def test_reference_project_conforms(self):
  schema=json.loads(Path("nexus-core/schemas/project-map.schema.json").read_text(encoding="utf-8"))
  Draft202012Validator(schema).validate(sample())
  validate_project_map(sample())

if __name__=="__main__": unittest.main()
