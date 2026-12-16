#!/usr/bin/env python3
"""Build the compact dataset for the site from raw OpenAlex pages (nine layers).

usage: build_data.py DATA_DIR ANCESTORS_JSON OUT_JSON
DATA_DIR holds raw/ (CDC), raw_lcss/, raw_acc/, raw_ifac/, raw_auto/, raw_tac/, raw_sicon/, raw_scl/, raw_tcns/
"""
import json, glob, sys, re, collections, unicodedata, html, datetime, os

data_dir, anc_file, out_file = sys.argv[1:4]
C = collections.Counter
YEARS = list(range(2015, 2027))


def load(sub):
    W = {}
    for f in sorted(glob.glob(os.path.join(data_dir, sub, "*_p*.json"))):
        for w in json.load(open(f)):
            W[w["id"]] = w
    return list(W.values())


def clean_title(t):
    t = html.unescape(t or "")
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", t).strip()


def npages(w):
    b = w.get("biblio") or {}
    try:
        return int(b["last_page"]) - int(b["first_page"]) + 1
    except Exception:
        return None


def doi_of(w):
    return (w.get("doi") or "").replace("https://doi.org/", "").lower()


CDC_RE = re.compile(r"10\.1109/cdc[^.]*\.(\d{4})\.\d+$")
ACC_RE = re.compile(r"10\.(?:1109|23919)/acc\d*\.(\d{4})\.\d+$")
LCSS_RE = re.compile(r"10\.1109/lcsys\.(\d{4})\.\d+$")
CDC_EXCLUDE = {
    "cdc 2019 index of papers", "final program", "dual control revisited",
    "machine learning: bane or boon for control?", "fast and flexible multi-agent decision-making",
    "the evolution of the distributed observer and its applications",
    "interactive learning and control in the era of large models",
    "smart water systems: monitoring, control and resilience",
    "at the intersection of learning and control for emerging mobility systems",
}


def classify_cdc(w, t):
    m = CDC_RE.match(doi_of(w))
    if not m:
        return None, "volume"
    if not w["authorships"]:
        return None, "frontmatter"
    tl = t.lower()
    if tl in CDC_EXCLUDE or tl.startswith("on justice, wellbeing and the engineer trap"):
        return None, "plenary"
    return int(m.group(1)), None


NOTE_RE = re.compile(r"(editorial|erratum|corrigendum|corrections? to|correction:|a correction to|addendum|retraction|withdrawn|book review|"
                     r"comments? on|reply to|authors.{0,3} reply|response to|obituary|transition in|the new editor)", re.I)
NOTE_TYPES = ("paratext", "erratum", "editorial", "book-review", "retraction", "other", "letter")


def is_note(w, t):
    """corrections, comments and replies, editorials, book reviews: not counted as papers in the journal layers"""
    return w["type"] in NOTE_TYPES or bool(NOTE_RE.match(t))


def vol_of(w):
    try:
        return int((w.get("biblio") or {}).get("volume"))
    except Exception:
        return None


def classify_lcss(w, t):
    m = LCSS_RE.match(doi_of(w))
    if not m:
        return None, "volume"
    if not w["authorships"]:
        return None, "frontmatter"
    if is_note(w, t):
        return None, "editorial"
    return int(m.group(1)), None       # year of the DOI (acceptance / first online)


def classify_auto(w, t):
    if not doi_of(w).startswith("10.1016/j.automatica."):
        return None, "other_venue"
    if not w["authorships"]:
        return None, "frontmatter"
    if is_note(w, t):
        return None, "editorial"
    v = vol_of(w)
    return (2015 + (v - 51) // 12 if v and v >= 51 else w["publication_year"]), None   # monthly volumes, vol. 51 = Jan 2015


TAC_RE = re.compile(r"10\.1109/tac\.(\d{4})\.\d+$")


def classify_tac(w, t):
    m = TAC_RE.match(doi_of(w))
    if not m:
        return None, "other_venue"
    if not w["authorships"]:
        return None, "frontmatter"
    if is_note(w, t):
        return None, "editorial"
    v = vol_of(w)
    if v and 60 <= v <= 72:
        return 1955 + v, None           # vol. 60 = 2015
    if v is None and int(m.group(1)) >= 2026:
        return None, "early_access"     # online but not yet assigned to an issue
    return int(m.group(1)), None


def classify_sicon(w, t):
    if not doi_of(w).startswith("10.1137/"):
        return None, "other_venue"
    if not w["authorships"]:
        return None, "frontmatter"
    if is_note(w, t):
        return None, "editorial"
    v = vol_of(w)
    return (1962 + v if v and 53 <= v <= 65 else w["publication_year"]), None   # vol. 53 = 2015


def classify_scl(w, t):
    if not w["authorships"]:
        return None, "frontmatter"
    if not doi_of(w).startswith("10.1016/j.sysconle."):
        return None, "other_venue"
    if is_note(w, t):
        return None, "editorial"
    v = vol_of(w)
    return (2015 + (v - 75) // 12 if v and v >= 75 else w["publication_year"]), None   # monthly volumes, vol. 75 = Jan 2015


TCNS_RE = re.compile(r"10\.1109/tcns\.(\d{4})\.\d+$")


def classify_tcns(w, t):
    m = TCNS_RE.match(doi_of(w))
    if not m:
        return None, "other_venue"
    if not w["authorships"]:
        return None, "frontmatter"
    if is_note(w, t):
        return None, "editorial"
    v = vol_of(w)
    if v and v >= 2:
        return 2013 + v, None           # vol. 2 = 2015
    if v is None and int(m.group(1)) >= 2025:
        return None, "early_access"     # online but not yet assigned to an issue
    return int(m.group(1)), None


def classify_acc(w, t):
    src = (w.get("primary_location") or {}).get("raw_source_name") or ""
    m = ACC_RE.match(doi_of(w))
    if "American Control Conference" not in src:
        return None, "other_venue"
    if not m:
        return None, "volume"
    if not w["authorships"]:
        return None, "frontmatter"
    if w["type"] in ("retraction", "book", "editorial") or (w["type"] == "conference-abstract" and (npages(w) or 0) <= 1) \
            or t.lower() in ("poster paper placeholder", "welcome to the acc2018", "plenary sessions"):
        return None, "abstract"
    return int(m.group(1)), None


def classify_ifac(w, t):
    y = {"50": 2017, "53": 2020, "56": 2023}.get(str((w.get("biblio") or {}).get("volume")))
    if not y:
        return None, "volume"
    if not w["authorships"]:
        return None, "frontmatter"
    return y, None


LAYERS = [("cdc", "CDC", "raw", classify_cdc), ("lcss", "L-CSS", "raw_lcss", classify_lcss),
          ("acc", "ACC", "raw_acc", classify_acc), ("ifac", "IFAC WC", "raw_ifac", classify_ifac),
          ("auto", "Automatica", "raw_auto", classify_auto), ("tac", "TAC", "raw_tac", classify_tac),
          ("sicon", "SICON", "raw_sicon", classify_sicon), ("scl", "SCL", "raw_scl", classify_scl),
          ("tcns", "TCNS", "raw_tcns", classify_tcns)]
SICON = 6

papers = []
layer_meta = []
rawW = {}
for vi, (key, name, sub, classify) in enumerate(LAYERS):
    W = load(sub)
    rawW[key] = W
    excl = C()
    kept = 0
    for w in W:
        t = clean_title(w["title"])
        y, why = classify(w, t)
        if why:
            excl[why] += 1
            continue
        if y not in YEARS:
            excl["out_of_range"] += 1
            continue
        papers.append(dict(w=w, v=vi, year=y, title=t, doi=doi_of(w)))
        kept += 1
    layer_meta.append({"key": key, "name": name, "raw": len(W), "papers": kept, "excluded": dict(excl)})
    print(key, "raw", len(W), "kept", kept, "excluded", dict(excl))
papers.sort(key=lambda p: (p["v"], p["year"], p["doi"]))
print("total papers", len(papers))

# ---------------------------------------------------------------- institutions & roll-up
iname = {}
ilin = {}
for x in json.load(open(anc_file)):
    iname[x["id"]] = (x["display_name"], x.get("country_code") or "", x.get("type") or "other")
    ilin[x["id"]] = [l for l in (x.get("lineage") or []) if l != x["id"]]
for p in papers:
    for a in p["w"]["authorships"]:
        for i in a["institutions"]:
            iname[i["id"]] = (i["display_name"], i.get("country_code") or "", i.get("type") or "other")
            ilin[i["id"]] = [l for l in (i.get("lineage") or []) if l != i["id"]]
ACAD = {"education", "facility"}
ORG = {"government", "nonprofit", "company"}
BLOCK = {  # (child, ancestor) links judged wrong for crediting papers
    ("IBM Research - Ireland", "IBM Research - Thomas J. Watson Research Center"),
    ("Consejo Nacional de Investigaciones Científicas y Técnicas", "Argentine-German Geodetic Observatory"),
    ("Jet Propulsion Laboratory", "California Institute of Technology"),
}


def rollup(i, depth=0):
    """Ancestors that are credited when an author lists institution i.

    - research organisations / agencies / corporate parents: every such ancestor
    - academic ancestors (education, facility): only when there is a single closest one
      (a lab with several parent universities is not rolled into any of them)
    """
    res = set()
    ancs = [a for a in ilin.get(i, []) if a in iname and (iname[i][0], iname[a][0]) not in BLOCK]
    for a in ancs:
        if iname[a][2] in ORG:
            res.add(a)
    acad = [a for a in ancs if iname[a][2] in ACAD]
    minimal = [a for a in acad if not any(a in ilin.get(b, []) for b in acad if b != a)]
    if len(minimal) == 1 and depth < 6:
        res.add(minimal[0])
        res |= rollup(minimal[0], depth + 1)
    return res


ROLL = {i: rollup(i) for i in iname}

# ---------------------------------------------------------------- author clustering


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    for a, b in (("ı", "i"), ("ø", "o"), ("ł", "l"), ("đ", "d"), ("ß", "ss"), ("æ", "ae")):
        s = s.replace(a, b)
    s = re.sub(r"[.,'’`‐‑‒–—-]", " ", s)
    return [t for t in s.split() if t]


def lev1(a, b):
    """True if edit distance(a, b) <= 1."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:] or a[i + 1:] == b[i + 1:]


class UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self.p[b] = a


uf = UF()
node_names = collections.defaultdict(C)
node_inst = collections.defaultdict(set)
node_co = collections.defaultdict(set)
node_n = C()


def loose(tokens):
    if not tokens:
        return None
    return (tokens[0], tokens[-1]) if len(tokens) > 1 else (tokens[0], "")


for pi, p in enumerate(papers):
    keys = []
    nodes = []
    for ai, a in enumerate(p["w"]["authorships"]):
        nm = a["author"].get("display_name") or a.get("raw_author_name") or "?"
        node = a["author"].get("id") or ("M:%d:%d" % (pi, ai))
        nodes.append(node)
        node_names[node][nm] += 1
        node_n[node] += 1
        for i in a["institutions"]:
            for j in {i["id"]} | ROLL.get(i["id"], set()):
                if iname[j][2] in ACAD or iname[j][2] == "company":
                    node_inst[node].add(j)
        keys.append((node, loose(norm(nm))))
    p["nodes"] = nodes
    for node, k in keys:
        for node2, k2 in keys:
            if node2 != node and k2:
                node_co[node].add(k2)

tok = {n: norm(node_names[n].most_common(1)[0][0]) for n in node_names}


def mid_initials(t):
    return [x[0] for x in t[1:-1]]


def compatible(t1, t2):
    m1, m2 = mid_initials(t1), mid_initials(t2)
    if m1 and m2:
        return all(a == b for a, b in zip(m1, m2))
    return True


full_groups = collections.defaultdict(list)
init_groups = collections.defaultdict(list)
for n, t in tok.items():
    if len(t) < 2:
        continue
    if len(t[0]) > 1:
        full_groups[(t[0], t[-1])].append(n)
    else:
        init_groups[(t[0], t[-1])].append(n)
byinitial = collections.defaultdict(list)
for (f, l) in full_groups:
    byinitial[(f[0], l)].append((f, l))
merges = 0


def evidence(a, b, need_co):
    co = bool(node_co[a] & node_co[b])
    if need_co:
        return co
    return co or bool(node_inst[a] & node_inst[b])


for key, ns in full_groups.items():
    ids = [n for n in ns if not n.startswith("M:")]
    need_co = len(ids) >= 4  # very common name: require a shared coauthor
    ns = sorted(ns, key=lambda n: -node_n[n])
    for i in range(len(ns)):
        for j in range(i + 1, len(ns)):
            a, b = ns[i], ns[j]
            if uf.find(a) == uf.find(b) or not compatible(tok[a], tok[b]):
                continue
            if evidence(a, b, need_co):
                uf.union(a, b)
                merges += 1
for (ini, last), ns in init_groups.items():  # "D. Nesic" style mentions
    cands = [n for fl in byinitial.get((ini, last), []) for n in full_groups[fl]]
    for a in ns:
        hits = {uf.find(b) for b in cands if compatible(tok[a], tok[b]) and evidence(a, b, False)}
        if len(hits) == 1:
            uf.union(next(iter(hits)), a)
            merges += 1
    for i in range(len(ns)):
        for j in range(i + 1, len(ns)):
            a, b = ns[i], ns[j]
            if uf.find(a) != uf.find(b) and tok[a] == tok[b] and evidence(a, b, False):
                uf.union(a, b)
                merges += 1
# spelling variants: "Jung Hoon Kim" / "Junghoon Kim", "Rafael" / "Rafal" -- need shared coauthor AND institution
bysur = collections.defaultdict(list)
byconcat = collections.defaultdict(list)
for n, t in tok.items():
    if len(t) >= 2 and len(t[0]) > 1:
        bysur[t[-1]].append(n)
        byconcat[("".join(t[:-1]), t[-1])].append(n)
for key, ns in byconcat.items():
    for i in range(len(ns)):
        for j in range(i + 1, len(ns)):
            a, b = ns[i], ns[j]
            if uf.find(a) != uf.find(b) and (node_co[a] & node_co[b]) and (node_inst[a] & node_inst[b]):
                uf.union(a, b)
                merges += 1
for sur, ns in bysur.items():
    if len(ns) > 60:
        continue
    for i in range(len(ns)):
        for j in range(i + 1, len(ns)):
            a, b = ns[i], ns[j]
            if uf.find(a) == uf.find(b):
                continue
            close = len(tok[a][0]) >= 5 and len(tok[b][0]) >= 5 and lev1(tok[a][0], tok[b][0]) and compatible(tok[a], tok[b])
            if close and (node_co[a] & node_co[b]) and (node_inst[a] & node_inst[b]):
                uf.union(a, b)
                merges += 1
clusters = collections.defaultdict(list)
for n in node_names:
    clusters[uf.find(n)].append(n)


def cluster_name(nodes):
    c = C()
    for n in nodes:
        c.update(node_names[n])

    def score(item):
        nm, k = item
        t = norm(nm)
        full = 1 if t and len(t[0]) > 1 else 0
        return (full, k, len(nm))

    return max(c.items(), key=score)[0]


n_ids = sum(1 for n in node_names if not n.startswith("M:"))
n_noid = sum(1 for n in node_names if n.startswith("M:"))
n_joined = sum(1 for r, ns in clusters.items() if sum(1 for n in ns if not n.startswith("M:")) > 1)
print("author nodes", len(node_names), "(openalex ids %d, id-less mentions %d)" % (n_ids, n_noid),
      "-> authors", len(clusters), "| merges", merges, "| authors joining >1 OpenAlex id", n_joined)

# ---------------------------------------------------------------- SICON affiliations
# About half of SICON author slots before 2023 carry no affiliation in the source metadata. For those slots only,
# take the institution(s) the same author lists on their nearest other paper (any layer, within +-2 years).
hist = collections.defaultdict(list)
for pi, p in enumerate(papers):
    for ai, a in enumerate(p["w"]["authorships"]):
        if a["institutions"]:
            hist[uf.find(p["nodes"][ai])].append((p["year"], [i["id"] for i in a["institutions"]], pi))


def impute(root, year, skip):
    cands = [(abs(y - year), ins) for (y, ins, pi) in hist.get(root, []) if pi != skip and abs(y - year) <= 2]
    if not cands:
        return []
    dmin = min(c[0] for c in cands)
    cnt = C(i for d, ins in cands if d == dmin for i in ins)
    top = max(cnt.values())
    return [i for i, v in cnt.items() if v == top]


fam = lambda ids: set(ids) | {a for i in ids for a in ROLL.get(i, set())}
sic = {"slots": 0, "missing": 0, "filled": 0, "val_n": 0, "val_cov": 0, "val_hit": 0}
for pi, p in enumerate(papers):
    if p["v"] != SICON:
        continue
    p["imp"] = {}
    for ai, a in enumerate(p["w"]["authorships"]):
        sic["slots"] += 1
        root = uf.find(p["nodes"][ai])
        got = impute(root, p["year"], pi)
        if a["institutions"]:           # validation: hide the known affiliation and see what the rule would give
            sic["val_n"] += 1
            if got:
                sic["val_cov"] += 1
                sic["val_hit"] += bool(fam(got) & fam([i["id"] for i in a["institutions"]]))
        else:
            sic["missing"] += 1
            if got:
                sic["filled"] += 1
                p["imp"][ai] = got
print("SICON affiliation fill-in:", sic, "| validation coverage %.1f%%, agreement %.1f%%" % (100 * sic["val_cov"] / sic["val_n"], 100 * sic["val_hit"] / max(1, sic["val_cov"])))

# ---------------------------------------------------------------- index tables
auth_idx = {}
auth_tab = []


def aidx(node):
    root = uf.find(node)
    if root not in auth_idx:
        auth_idx[root] = len(auth_tab)
        auth_tab.append(cluster_name(clusters[root]))
    return auth_idx[root]


TYPE_CODE = {"education": "e", "facility": "f", "government": "g", "company": "c", "nonprofit": "n",
             "healthcare": "h", "archive": "o", "other": "o", "funder": "o"}
inst_idx = {}
inst_tab = []


def iidx(i):
    if i not in inst_idx:
        inst_idx[i] = len(inst_tab)
        nm, cc, tp = iname[i]
        inst_tab.append([nm, cc, TYPE_CODE.get(tp, "o"), i])
    return inst_idx[i]


def unk(cc):
    k = "UNK:" + cc
    if k not in inst_idx:
        inst_idx[k] = len(inst_tab)
        inst_tab.append(["", cc, "x", None])
    return inst_idx[k]


field_tab, field_i, sub_tab, sub_i, topic_tab, topic_i = [], {}, [], {}, [], {}


def tidx(pt):
    if not pt:
        return -1
    k = pt["id"]
    if k not in topic_i:
        f = pt["field"]["display_name"]
        if f not in field_i:
            field_i[f] = len(field_tab)
            field_tab.append(f)
        s = pt["subfield"]["display_name"]
        if s not in sub_i:
            sub_i[s] = len(sub_tab)
            sub_tab.append([s, field_i[f]])
        topic_i[k] = len(topic_tab)
        topic_tab.append([pt["display_name"], sub_i[s]])
    return topic_i[k]


kwc = C()
kw_disp = {}
for p in papers:
    for k in p["w"].get("keywords") or []:
        key = k["display_name"].strip().lower()
        kwc[key] += 1
        kw_disp.setdefault(key, k["display_name"].strip())
KW_MIN = 3
kw_tab, kw_i = [], {}


def kidx(key):
    if key not in kw_i:
        kw_i[key] = len(kw_tab)
        kw_tab.append(kw_disp[key])
    return kw_i[key]


dp_tab, dp_i = [], {}


def split_doi(d):
    k = d.rfind(".") + 1
    pre, suf = d[:k], d[k:]
    if pre not in dp_i:
        dp_i[pre] = len(dp_tab)
        dp_tab.append(pre)
    return dp_i[pre], (int(suf) if suf.isdigit() and str(int(suf)) == suf else suf)


P = []
slots = C()
noinst = C()
for p in papers:
    w = p["w"]
    au = []
    for ai, a in enumerate(w["authorships"]):
        ins = []
        for iid in [i["id"] for i in a["institutions"]] or p.get("imp", {}).get(ai, []):
            j = iidx(iid)
            if j not in ins:
                ins.append(j)
        if not ins:
            for cc in a.get("countries") or []:
                ins.append(unk(cc))
        slots[p["v"]] += 1
        if not a["institutions"] and ai not in p.get("imp", {}):
            noinst[p["v"]] += 1
        au.append([aidx(p["nodes"][ai])] + ins)
    kws = sorted(w.get("keywords") or [], key=lambda k: -(k.get("score") or 0))
    kl = []
    for k in kws:
        key = k["display_name"].strip().lower()
        if kwc[key] >= KW_MIN and len(kl) < 8:
            j = kidx(key)
            if j not in kl:
                kl.append(j)
    fw = w.get("fwci")
    dpi, dsu = split_doi(p["doi"])
    P.append([p["v"], YEARS.index(p["year"]), p["title"], w.get("cited_by_count") or 0,
              round(fw, 2) if fw is not None else -1, dpi, dsu, tidx(w.get("primary_topic")), kl, au])

# ancestors per institution (as indices), created after all direct institutions are indexed
n_direct = len(inst_tab)
for i, j in list(inst_idx.items()):
    if i.startswith("UNK:"):
        continue
    inst_tab[j].append(sorted(iidx(a) for a in ROLL.get(i, set())))
for row in inst_tab:
    if len(row) == 4:
        row.append([])
for row in inst_tab:
    oid = row.pop(3)
    row.insert(3, int(oid.split("/I")[-1]) if oid else 0)
# -> [name, country, type, openalexNumericId, [ancestor idx]]

# ---------------------------------------------------------------- coverage diagnostics
counts = {key: {str(y): 0 for y in YEARS} for key, *_ in LAYERS}
for p in papers:
    counts[LAYERS[p["v"]][0]][str(p["year"])] += 1
cdc = {}
for y in YEARS:
    ws = [p["w"] for p in papers if p["v"] == 0 and p["year"] == y]
    if not ws:
        continue
    iv = []
    for w in ws:
        b = w.get("biblio") or {}
        try:
            a, z = int(b["first_page"]), int(b["last_page"])
            if 0 <= z - a <= 30:
                iv.append((a, z))
        except Exception:
            pass
    iv.sort()
    cur = 0
    gaps = []
    for a, z in iv:
        if a > cur + 1:
            gaps.append(a - 1 - cur)
        cur = max(cur, z)
    big = [g for g in gaps if g >= 3]
    cdc[str(y)] = {"papers": len(ws), "openalex_records": sum(1 for w in rawW["cdc"] if w.get("publication_year") == y),
                   "last_page": cur, "gap_slots": round(sum(big) / 6)}
for y, v in {"2018": 1062, "2020": 788, "2025": 1015}.items():
    cdc[y]["crossref"] = v
for m_, (key, *_r) in zip(layer_meta, LAYERS):
    vi = [k for k, *_ in LAYERS].index(key)
    m_["noInstPct"] = round(100 * noinst[vi] / max(1, slots[vi]), 1)

out = {
    "meta": {"built": datetime.date.today().isoformat(), "papers": len(P), "layers": layer_meta,
             "authors": len(auth_tab), "openalexAuthorIds": n_ids, "idlessMentions": n_noid, "authorsJoined": n_joined,
             "kwMin": KW_MIN, "kwDistinct": len(kwc), "accCrossref": {"2023": [681, 681]}, "sicon": sic},
    "years": YEARS, "layers": [[k, n] for k, n, *_ in LAYERS], "dp": dp_tab,
    "inst": inst_tab, "auth": auth_tab, "topic": topic_tab, "sub": sub_tab, "field": field_tab, "kw": kw_tab,
    "P": P, "cov": {"cdc": cdc, "counts": counts},
}
s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
open(out_file, "w").write(s)
print("institutions", len(inst_tab), "(direct %d)" % n_direct, "topics", len(topic_tab), "keywords kept", len(kw_tab), "of", len(kwc), "doi prefixes", len(dp_tab))
print("no-inst %:", {m_["key"]: m_["noInstPct"] for m_ in layer_meta})
print("bytes", len(s.encode()))
print(json.dumps(counts))
