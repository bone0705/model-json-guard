"""Command line entry point for the response guard."""

import argparse
import json
import sys
from pathlib import Path

from .schema import SchemaError, load_schema, validate
from .store import Quarantine


def build_parser():
    parser = argparse.ArgumentParser(
        prog="guard",
        description="Validate model JSON responses and quarantine bad rows.",
    )
    parser.add_argument("responses", type=Path, help="JSONL file with one response per line")
    parser.add_argument("--schema", required=True, type=Path, help="JSON schema document")
    parser.add_argument("--quarantine", type=Path, default=Path("quarantine.db"))
    parser.add_argument("--limit", type=int, default=0, help="stop after N rows (0 means all)")
    return parser


def read_rows(path):
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            yield number, line


def run(args):
    schema = load_schema(args.schema)
    store = Quarantine(args.quarantine)
    accepted = 0
    rejected = 0
    try:
        for number, line in read_rows(args.responses):
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                store.add(number, [f"invalid json: {exc.msg}"], {"raw": line})
                rejected += 1
                continue
            problems = validate(payload, schema)
            if problems:
                store.add(number, problems, payload)
                rejected += 1
            else:
                accepted += 1
            if args.limit and accepted + rejected >= args.limit:
                break
    finally:
        store.close()
    print(f"accepted={accepted} quarantined={rejected}")
    return 0 if rejected == 0 else 1


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except SchemaError as exc:
        print(f"schema error: {exc}", file=sys.stderr)
        return 2
