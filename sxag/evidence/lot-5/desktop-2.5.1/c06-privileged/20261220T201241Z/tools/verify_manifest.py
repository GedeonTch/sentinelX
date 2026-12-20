#!/usr/bin/env python3
"""Read-only verifier for the sealed SXAG Lot 5 evidence manifest."""
import hashlib
import json
import sys
from pathlib import Path

manifest_path = Path(sys.argv[1]).resolve()
root = manifest_path.parent
doc = json.loads(manifest_path.read_text(encoding="utf-8"))
files = doc.get("files", {})
errors = []
checked = 0
for relative, expected in sorted(files.items()):
    path = root / relative
    if not path.is_file():
        errors.append("missing: %s" % relative)
        continue
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    checked += 1
    if actual != expected:
        errors.append("digest mismatch: %s" % relative)
print(json.dumps({"ok": not errors, "checked": checked, "errors": errors}, indent=2))
raise SystemExit(0 if not errors else 3)
