"""Do the form replies kept in the records conform to the schema each was asked with? Only records that kept
the schema (reliability/*). A minimal validator: type, required, properties, items, enum, minItems, maxItems.
Read-only."""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from census import purpose  # noqa: E402
from explore import SETS, records  # noqa: E402

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float)}


def problems(value, schema, at="$"):
    out = []
    t = schema.get("type")
    if t and not isinstance(value, TYPES[t]) or (t in ("integer", "number") and isinstance(value, bool)):
        return [f"{at}: not {t}"]
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{at}: {value!r} not in enum")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                out.append(f"{at}: missing {key}")
        for key, sub in (schema.get("properties") or {}).items():
            if key in value:
                out += problems(value[key], sub, f"{at}.{key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            out.append(f"{at}: {len(value)} < minItems {schema['minItems']}")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            out.append(f"{at}: {len(value)} > maxItems {schema['maxItems']}")
        for n, item in enumerate(value):
            out += problems(item, schema.get("items") or {}, f"{at}[{n}]")
    return out


tally, bad, examples = collections.Counter(), collections.Counter(), []
for name in SETS:
    for f, r in records(name):
        for c in r.get("calls") or []:
            if c.get("kind") != "form" or "schema" not in c or c.get("reply") is None:
                continue
            p = purpose(c)
            tally[p] += 1
            found = problems(c["reply"], c["schema"])
            if found:
                bad[p] += 1
                examples.append(f"{name} {f.name} {p} {found[:3]}")
print("checked:", dict(tally))
print("not conforming:", dict(bad))
for e in examples[:20]:
    print("  ", e)
