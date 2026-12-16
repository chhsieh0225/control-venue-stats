#!/usr/bin/env python3
"""Download every OpenAlex work matching FILTER, 200 per page, into OUT_DIR/PREFIX_pNN.json.

usage: fetch_layer.py OUT_DIR PREFIX FILTER
Uses page-number paging (at most 10,000 results per filter), so split large sets by year.
"""
import json, subprocess, sys, time, urllib.parse, os
out_dir, prefix, flt = sys.argv[1:4]
FIELDS = ("id,doi,title,publication_year,publication_date,type,cited_by_count,authorships,"
          "primary_topic,keywords,primary_location,biblio,is_paratext,is_retracted,fwci")
page = 1; got = 0; count = None; ids = set()
while True:
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"filter": flt, "per_page": "200", "page": str(page), "select": FIELDS})
    d = None
    for attempt in range(5):
        r = subprocess.run(["curl", "-s", "--max-time", "120", url], capture_output=True)
        try:
            d = json.loads(r.stdout)
            if "results" in d: break
            print("unexpected:", r.stdout[:300], file=sys.stderr); d = None
            if b"API key" in r.stdout: sys.exit("API asks for a key; stopping")
        except Exception as e:
            print("retry", attempt, e, file=sys.stderr)
        time.sleep(3 * (attempt + 1))
    if d is None: sys.exit("failed %s p%d" % (prefix, page))
    count = d["meta"]["count"]; res = d["results"]
    if not res: break
    json.dump(res, open(os.path.join(out_dir, "%s_p%02d.json" % (prefix, page)), "w"))
    got += len(res); ids.update(w["id"] for w in res); page += 1
    if got >= count: break
    time.sleep(0.2)
print(prefix, "count", count, "got", got, "unique", len(ids), flush=True)
