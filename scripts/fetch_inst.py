#!/usr/bin/env python3
"""Look up names of ancestor institutions that appear only in lineage lists."""
import json, glob, sys, subprocess, urllib.parse, time
raws, out = sys.argv[1:-1], sys.argv[-1]
known = set(); lin = set()
for f in sorted(f for raw in raws for f in glob.glob(raw + "/*_p*.json")):
    for w in json.load(open(f)):
        for a in w["authorships"]:
            for i in a["institutions"]:
                known.add(i["id"]); lin.update(i.get("lineage") or [])
missing = sorted(lin - known)
print("missing ancestors", len(missing))
res = []
for k in range(0, len(missing), 50):
    ids = "|".join(m.split("/")[-1] for m in missing[k:k + 50])
    url = "https://api.openalex.org/institutions?" + urllib.parse.urlencode(
        {"filter": "openalex:" + ids, "per_page": "50", "select": "id,display_name,country_code,type,lineage"})
    r = subprocess.run(["curl", "-s", "--max-time", "60", url], capture_output=True)
    d = json.loads(r.stdout)
    res += d["results"]; time.sleep(0.2)
json.dump(res, open(out, "w"))
print("fetched", len(res))
for x in res[:12]: print("  ", x["id"].split("/")[-1], x["display_name"], x["country_code"], x["type"])
