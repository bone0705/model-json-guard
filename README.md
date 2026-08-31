# model-json-guard

Model endpoints drift. A response that used to carry an `id` integer starts
returning `"id": "n/a"` and the downstream job quietly writes garbage. This
tool checks every JSONL row against a schema file and moves the bad ones into
a SQLite quarantine table so the good rows keep flowing.

## What it checks

- `type` on the root and every nested property (string, number, integer,
  boolean, object, array, null)
- `required` fields on objects, plus `additionalProperties: false`
- `enum`, `minLength`, `minimum` and `maximum` bounds
- `items` for arrays of scalars or objects
- lines that are not valid JSON at all land in quarantine with the parse error

## Usage

    python -m guard.cli responses.jsonl --schema out.schema.json

The run prints a summary and exits non-zero when anything was quarantined:

    accepted=41 quarantined=3

Rows are appended to `quarantine.db` with the source line number, the joined
list of reasons, and the original payload. Pass `--quarantine` to point the
database somewhere else and `--limit 50` to stop early while debugging.

## Schema subset

    {
      "type": "object",
      "required": ["id", "label"],
      "additionalProperties": false,
      "properties": {
        "id": {"type": "integer", "minimum": 1},
        "label": {"type": "string", "minLength": 2}
      }
    }

## Known limits

- No `$ref`, `oneOf`, `anyOf` or pattern support; those keys are ignored.
- The quarantine table grows forever, pruning it is up to you.
- Values are not coerced, `"7"` never passes an `integer` check.

## Tests

    python -m unittest discover -s tests
