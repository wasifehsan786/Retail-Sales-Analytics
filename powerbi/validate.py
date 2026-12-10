"""Validate every PBIR/PBIP JSON file against Microsoft's published schemas.

    git clone --depth 1 https://github.com/microsoft/json-schemas /tmp/json-schemas
    python powerbi/validate.py /tmp/json-schemas
"""
import json
import sys
from pathlib import Path

from jsonschema import Draft7Validator
from referencing import Registry, Resource

PREFIX = "https://developer.microsoft.com/json-schemas/"
HERE = Path(__file__).resolve().parent


def main(schema_root: str) -> int:
    root = Path(schema_root)

    def retrieve(uri: str):
        if not uri.startswith(PREFIX):
            raise LookupError(uri)
        return Resource.from_contents(json.loads((root / uri[len(PREFIX):]).read_text(encoding="utf-8-sig")))

    registry = Registry(retrieve=retrieve)
    failures, checked = 0, 0
    for f in sorted(HERE.rglob("*.json")) + sorted(HERE.rglob("*.pbir")) + sorted(HERE.rglob("*.pbip")) + sorted(HERE.rglob(".platform")):
        doc = json.loads(f.read_text())
        uri = doc.get("$schema")
        if not uri:
            continue
        if not (root / uri[len(PREFIX):]).exists():
            print(f"{f.relative_to(HERE)}: schema not published, skipped")
            continue
        schema = retrieve(uri).contents
        errors = list(Draft7Validator(schema, registry=registry).iter_errors(doc))
        checked += 1
        for e in errors[:5]:
            failures += 1
            print(f"{f.relative_to(HERE)}: {'/'.join(map(str, e.absolute_path))}: {e.message[:200]}")
    print(f"checked {checked} files, {failures} problems")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
