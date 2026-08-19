import json
import tempfile
import unittest
from pathlib import Path

from guard import cli
from guard.schema import SchemaError, load_schema, validate
from guard.store import Quarantine

SCHEMA = {
    "type": "object",
    "required": ["id", "label"],
    "additionalProperties": False,
    "properties": {
        "id": {"type": "integer", "minimum": 1},
        "label": {"type": "string", "minLength": 2},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
}


class ValidateTest(unittest.TestCase):
    def test_accepts_valid_payload(self):
        payload = {"id": 3, "label": "ok", "tags": ["a", "b"]}
        self.assertEqual(validate(payload, SCHEMA), [])

    def test_reports_missing_and_short(self):
        problems = validate({"label": "x"}, SCHEMA)
        self.assertTrue(any("missing required field 'id'" in item for item in problems))
        self.assertTrue(any("minLength" in item for item in problems))

    def test_rejects_extra_field(self):
        problems = validate({"id": 1, "label": "ok", "extra": True}, SCHEMA)
        self.assertTrue(any("unexpected field" in item for item in problems))

    def test_bool_is_not_an_integer(self):
        problems = validate({"id": True, "label": "ok"}, SCHEMA)
        self.assertTrue(any("expected integer" in item for item in problems))


class LoadSchemaTest(unittest.TestCase):
    def test_rejects_non_object_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "schema.json"
            path.write_text("[]", encoding="utf-8")
            with self.assertRaises(SchemaError):
                load_schema(path)


class StoreTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Quarantine(Path(tmp) / "q.db")
            store.add(4, ["missing required field 'id'"], {"label": "x"})
            self.assertEqual(store.count(), 1)
            self.assertEqual(store.rows()[0][0], 4)
            store.close()


class CliTest(unittest.TestCase):
    def test_mixed_file_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps(SCHEMA), encoding="utf-8")
            rows = root / "responses.jsonl"
            rows.write_text(
                json.dumps({"id": 1, "label": "ok"}) + "\n"
                + json.dumps({"id": 0, "label": "ok"}) + "\n",
                encoding="utf-8",
            )
            code = cli.main(
                [str(rows), "--schema", str(schema_path), "--quarantine", str(root / "q.db")]
            )
            self.assertEqual(code, 1)

    def test_missing_schema_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = root / "responses.jsonl"
            rows.write_text("{}\n", encoding="utf-8")
            code = cli.main([str(rows), "--schema", str(root / "nope.json")])
            self.assertEqual(code, 2)
