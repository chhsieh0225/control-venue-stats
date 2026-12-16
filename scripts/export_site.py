#!/usr/bin/env python3
"""Split the built dataset into the two files the page fetches.
usage: export_site.py CDC_JSON SITE_DATA_DIR
"""
import json, sys, os
src, out = sys.argv[1:3]
D = json.load(open(src))
P = D.pop("P")
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
with open(os.path.join(out, "papers.json"), "w") as f:      # one array, one paper per line
    f.write("[\n" + ",\n".join(dump(p) for p in P) + "\n]\n")
with open(os.path.join(out, "tables.json"), "w") as f:      # lookup tables, one key per line
    f.write("{\n" + ",\n".join(json.dumps(k) + ":" + dump(v) for k, v in D.items()) + "\n}\n")
for n in ("papers.json", "tables.json"):
    print(n, os.path.getsize(os.path.join(out, n)))
