#!/usr/bin/env python3
"""Independent recomputation of the headline rankings, used to check the numbers the page shows.

usage: check_reference.py ALL_JSON FIRST_YEAR LAST_YEAR LAYERS
  ALL_JSON  the file written by build_data.py
  LAYERS    comma-separated layer indices in build order: 0 CDC, 1 L-CSS, 2 ACC, 3 IFAC WC, 4 Automatica, 5 TAC, 6 SICON, 7 SCL, 8 TCNS
example: check_reference.py data/out/all.json 2020 2022 0
"""
import json, sys, collections
D = json.load(open(sys.argv[1])); y0, y1 = int(sys.argv[2]), int(sys.argv[3]); LS = {int(x) for x in sys.argv[4].split(",")}
C = collections.Counter; inst, auth, P, Y = D["inst"], D["auth"], D["P"], D["years"]
ip = C(); ifr = collections.defaultdict(float); icit = C(); ap = C(); acit = collections.defaultdict(list); cp = C(); cintl = C(); cfr = collections.defaultdict(float); tp = C(); n = 0
aset = set()
for p in P:
    if p[0] not in LS or not (y0 <= Y[p[1]] <= y1): continue
    n += 1; au = p[9]; na = len(au); S = set(); CC = set(); tp[p[7]] += 1
    for a in au:
        s = set(); cs = set()
        for i in a[1:]:
            if inst[i][1]: cs.add(inst[i][1])
            if inst[i][2] != "x": s |= {i} | set(inst[i][4])
        for i in s: ifr[i] += 1 / na
        for c in cs: cfr[c] += 1 / na
        S |= s; CC |= cs
    for a in {a[0] for a in au}: ap[a] += 1; acit[a].append(p[3]); aset.add(a)
    for i in S: ip[i] += 1; icit[i] += p[3]
    for c in CC:
        cp[c] += 1
        if len(CC) > 1: cintl[c] += 1
def h(cs):
    cs = sorted(cs, reverse=True); k = 0
    while k < len(cs) and cs[k] >= k + 1: k += 1
    return k
print("papers", n, "authors", len(aset), "countries", len(cp))
print("INST", [(inst[i][0], v, "%.1f" % ifr[i], icit[i]) for i, v in sorted(ip.items(), key=lambda x: (-x[1], -icit[x[0]])) if inst[i][2] == "e"][:4])
print("AUTH", [(auth[a], v, sum(acit[a]), h(acit[a])) for a, v in sorted(ap.items(), key=lambda x: (-x[1], -sum(acit[x[0]])))[:4]])
print("CTRY", [(c, v, "%.1f%%" % (100 * v / n), "%.1f" % cfr[c], "%.1f%%" % (100 * cintl[c] / v)) for c, v in cp.most_common(4)])
print("TOPIC", [(D["topic"][t][0], v) for t, v in tp.most_common(3)])
