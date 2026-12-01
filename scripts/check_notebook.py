#!/usr/bin/env python3
"""Report whether an executed notebook is clean, and what it produced.

Used by `make execute`, which runs every notebook with --allow-errors so the
summary covers them all, then fails if any notebook had an error. Exits 1 if
any notebook given has an error cell.
"""

import json
import sys
from collections import Counter

status = 0
for path in sys.argv[1:]:
    with open(path, encoding="utf-8") as fp:
        nb = json.load(fp)
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    errors = Counter(
        o["ename"]
        for c in code
        for o in c.get("outputs", [])
        if o.get("output_type") == "error"
    )
    images = sum(
        1
        for c in code
        for o in c.get("outputs", [])
        if "image/png" in o.get("data", {})
    )
    if errors:
        detail = ", ".join(f"{n}x {e}" for e, n in errors.most_common())
        print(f"{sum(errors.values())} error(s): {detail}")
        status = 1
    else:
        print(f"clean  ({len(code)} cells, {images} figures)")

sys.exit(status)
