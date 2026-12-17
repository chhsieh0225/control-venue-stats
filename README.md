# Control theory: flagship conferences and journals in numbers

**控制理論旗艦會議與期刊統計** · Live site: <https://chhsieh0225.github.io/control-venue-stats/>

An interactive site with rankings and yearly trends for topics, institutions, countries, authors and papers
across three control conferences and six control journals, 2015–2026. The interface is in Traditional
Chinese with an English toggle.

Author: Chung-Han Hsieh (National Tsing Hua University)

> Unofficial. Not affiliated with IEEE, IFAC, SIAM, Elsevier or the conference organisers.
> Rankings reflect paper counts, not research quality, and author and institution matching has errors.
> Found one? Please [open an issue](https://github.com/chhsieh0225/control-venue-stats/issues).

## What is covered

| Layer | Venue | Years | Papers |
|---|---|---|---|
| CDC | IEEE Conference on Decision and Control (proceedings) | 2015–2025 | 11,632 |
| ACC | American Control Conference (proceedings) | 2015–2025 | 9,584 |
| IFAC WC | IFAC World Congress (IFAC-PapersOnLine) | 2017, 2020, 2023 | 7,298 |
| TAC | IEEE Transactions on Automatic Control | 2015–2026 | 7,233 |
| Automatica | Automatica | 2015–2026 | 6,201 |
| SICON | SIAM Journal on Control and Optimization | 2015–2026 | 1,881 |
| TCNS | IEEE Transactions on Control of Network Systems | 2015–2026 | 1,729 |
| SCL | Systems & Control Letters | 2015–2026 | 1,960 |
| L-CSS | IEEE Control Systems Letters | 2017–2026 | 3,781 |
| | **Total** | | **51,299** |

42,524 authors after merging split identities. The nine layers are counted separately and can be
switched on one at a time or together.

All data comes from [OpenAlex](https://openalex.org), retrieved on 15–16 December 2026 (UTC). The site holds
bibliographic metadata only: titles, author names, affiliations, years, DOIs, citation counts and
OpenAlex's topic and keyword labels. It contains no abstracts and no full text.

## What the site does

- Pick layers and a year range; every ranking, chart and table follows the selection.
- Rankings for universities and other institutions, countries, authors, OpenAlex topics and keywords, with
  full and fractional counts, citations, h-index and a per-year trend.
- A detail panel for any institution, author, topic, keyword or country.
- A title-term tool that charts how often a word or phrase appears in paper titles.
- Search for an author, institution, topic or country from any page.

## Method in brief

- **Venue names.** The conferences appear under several names across years and databases: CDC proceedings
  titles are worded differently from year to year, ACC 2018 is the "Annual American Control Conference", and
  IFAC World Congress papers are published in IFAC-PapersOnLine (called IFAC Proceedings Volumes until 2014).
  The pipeline does not match on names. CDC and ACC are selected by DOI prefix, and the IFAC World Congress by
  volume and issue of IFAC-PapersOnLine: 50(1) for 2017, 53(2) for 2020, 56(2) for 2023. OpenAlex has no IFAC
  Proceedings Volumes records after 2014, so the old name does not affect the years covered here; it would
  matter if the range were extended to 2014 or earlier.
- **Year.** Conferences use the conference year. TAC, Automatica, SICON, TCNS and SCL use the volume year, the year a
  paper is cited with, so early-access papers not yet assigned to an issue are left out. L-CSS uses the year
  in the DOI (acceptance), which puts papers with a conference option in that conference's year.
- **What counts as a paper.** Author-less front matter, plenary abstracts, errata, editorials, book reviews,
  and comments on and replies about other papers are removed.
- **Full counting.** A paper counts 1 for an institution or country if at least one author is affiliated with it.
- **Fractional counting.** An author gets 1/n of an n-author paper. An institution or country gets the share of
  the paper's authors affiliated with it.
- **Institution roll-up.** Following the OpenAlex (ROR) hierarchy, a sub-unit's papers also count toward parent
  research organisations and toward its single closest academic parent. A joint lab with several parent
  universities is not rolled into any of them.
- **Author identity.** OpenAlex author IDs, with same-name IDs merged when they share a coauthor or an
  institution. This rejoined 1,382 authors who had been split across IDs.
- **SICON affiliations.** Before 2023 about half of SICON's author slots carry no affiliation in the source
  metadata (1,578 of 4,766). For those slots only, the site uses the institution the same author
  lists on their nearest other paper within two years, which filled 938. Tested on slots whose affiliation is
  known, the rule produces a value for 63% and agrees with the real one in 91.6% of those.

The site's "Data & methods" tab gives the full description and per-layer counts.

## Known limitations

- **L-CSS is the whole journal.** It mixes papers with the CDC option, the ACC option and journal-only
  submissions; the metadata does not tell them apart. A paper presented at CDC but published in L-CSS appears
  only in the L-CSS layer.
- **2026 is partial.** The CDC 2026, ACC 2026 and IFAC 2026 proceedings were not yet in OpenAlex at retrieval.
- **Conference and journal versions** of the same work are two papers.
- **Topics and keywords** are assigned automatically by OpenAlex; they are not the keywords authors chose.
- **Affiliation errors in the source.** In a few records a coauthor's affiliation is attached to the wrong author.
- **Coverage checks are partial.** Crossref counts were compared for three CDC editions (within 1–8 records),
  ACC 2023 (identical), the three IFAC World Congress issues (OpenAlex one record fewer in each) and TAC as a
  whole (OpenAlex 3.5% lower, cause not resolved). Automatica, SICON, TCNS, SCL and L-CSS were not cross-checked.
- **Conference papers merged elsewhere.** 26 records (14 CDC, 12 ACC) list the conference only as a secondary
  location, mostly because OpenAlex merged the conference version into the journal paper of the same title;
  they are not in the conference layers. Another 25 records (19 CDC, 4 ACC, 2 IFAC) have no conference DOI or
  no volume and issue, cannot be confirmed as proceedings papers, and are left out.

## Rebuilding the data

```bash
bash scripts/run_pipeline.sh          # downloads to ./data, writes docs/data/*.json
python3 scripts/check_reference.py data/out/all.json 2020 2022 0   # independent recomputation
```

Python 3.9+ and curl, no other dependencies. OpenAlex changes over time (citations, author IDs, newly indexed
papers), so a rebuild will not reproduce today's numbers exactly.

| File | Purpose |
|---|---|
| `scripts/fetch_layer.py` | download all OpenAlex works matching one filter |
| `scripts/fetch_inst.py` | look up names of parent institutions |
| `scripts/build_data.py` | filter, assign years, merge author identities, roll up institutions, write one JSON |
| `scripts/export_site.py` | split that JSON into the two files the page loads |
| `scripts/check_reference.py` | recompute headline rankings independently of the page |
| `docs/` | the site (static files, no build step) |

GitHub Pages serves the `gh-pages` branch, which is a copy of `docs/`. After changing `docs/`, republish with:

```bash
git subtree push --prefix docs origin gh-pages
```

## Licence

- Code (the page and the scripts): MIT, see [LICENSE](LICENSE).
- Data in `docs/data`: derived from OpenAlex, which is released under CC0; see [LICENSE-DATA.md](LICENSE-DATA.md).

## How to cite

If you use numbers, rankings or charts from this site, please cite the site and give the data retrieval date
shown on its "Data & methods" tab, since the numbers change with every rebuild:

> C.-H. Hsieh, "Control theory: flagship conferences and journals in numbers," 2026.
> https://chhsieh0225.github.io/control-venue-stats/

```bibtex
@misc{hsieh2026controlvenues,
  author       = {Hsieh, Chung-Han},
  title        = {Control theory: flagship conferences and journals in numbers},
  year         = {2026},
  howpublished = {\url{https://chhsieh0225.github.io/control-venue-stats/}},
  note         = {Data from OpenAlex; give the retrieval date shown on the site}
}
```

The bibliographic data come from OpenAlex; please cite it as well: Priem, J., Piwowar, H., & Orr, R. (2022).
*OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts.* arXiv:2205.01833.

## Visitor statistics

The live site counts visits with [GoatCounter](https://www.goatcounter.com/), which sets no cookies and keeps no
data that identifies a person. The counter runs only on `chhsieh0225.github.io`, not in local copies. To use
your own counter in a fork, change `GC` in `docs/index.html`, or set `GC_ON` to `false` to turn it off.

## Acknowledgment

The data pipeline and the web page were written with Claude (Anthropic, Claude Fable 5.2) under the author's
direction. The author is responsible for the content and for any errors.

## 中文說明

這個網站統計三個控制會議（CDC、ACC、IFAC World Congress）與六本控制期刊（TAC、Automatica、SICON、TCNS、SCL、L-CSS）
2015–2026 年的論文，提供主題、機構、國家、作者與論文的排名和逐年趨勢，共 51,299 篇。九個資料層分開計數，
可單獨或合併檢視。

- 資料全部來自 OpenAlex（CC0），只含書目資料，不含摘要與全文。
- 非官方網站，與 IEEE、IFAC、SIAM、Elsevier 及各會議主辦單位無關。
- 排名只反映論文數量，不代表研究品質。作者與機構的辨識有誤差，發現錯誤請[開 issue](https://github.com/chhsieh0225/control-venue-stats/issues)。
- 計數方式、機構歸併、作者辨識與各項限制，見網站的「資料與方法」分頁。
- 使用本站的數字或圖表時，請引用本站（格式見上方 How to cite）並註明資料擷取日，同時引用 OpenAlex。
- 致謝：資料處理程式與網頁由作者指示 Claude（Anthropic，Claude Fable 5.2）撰寫，內容與錯誤由作者負責。
