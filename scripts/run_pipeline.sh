#!/usr/bin/env bash
# Rebuild docs/data from OpenAlex. Needs Python 3.9+ and curl; about 500 API calls and 500 MB of raw downloads.
# usage: bash scripts/run_pipeline.sh [WORK_DIR]     (default: ./data, which is git-ignored)
set -euo pipefail
D=${1:-data}
mkdir -p "$D"/{raw,raw_lcss,raw_acc,raw_ifac,raw_auto,raw_tac,raw_sicon,raw_scl,raw_tcns,inst,out}
F="python3 scripts/fetch_layer.py"

# --- conferences
for y in $(seq 2015 2026); do $F "$D/raw" cdc$y "doi_starts_with:10.1109/cdc,publication_year:$y"; done
for y in 2015 2016; do $F "$D/raw_acc" acc_old$y "doi_starts_with:10.1109/acc.$y"; done
for y in $(seq 2016 2026); do $F "$D/raw_acc" acc$y "doi_starts_with:10.23919/acc,publication_year:$y"; done
$F "$D/raw_ifac" wc2017 "primary_location.source.issn:2405-8963,biblio.volume:50,biblio.issue:1"
$F "$D/raw_ifac" wc2020 "primary_location.source.issn:2405-8963,biblio.volume:53,biblio.issue:2"
$F "$D/raw_ifac" wc2023 "primary_location.source.issn:2405-8963,biblio.volume:56,biblio.issue:2"

# --- journals
$F "$D/raw_lcss" lcss "doi_starts_with:10.1109/lcsys"
for j in "auto 0005-1098" "tac 0018-9286" "sicon 0363-0129" "scl 0167-6911" "tcns 2325-5870"; do
  set -- $j
  for y in $(seq 2015 2026); do $F "$D/raw_$1" "$1$y" "primary_location.source.issn:$2,publication_year:$y"; done
done
# papers of the 2015 volumes that went online earlier
$F "$D/raw_tac" tacpre "primary_location.source.issn:0018-9286,publication_year:2013-2014,biblio.volume:60"
$F "$D/raw_auto" autopre "primary_location.source.issn:0005-1098,publication_year:2013-2014,biblio.volume:51|52|53|54"
$F "$D/raw_sicon" siconpre "primary_location.source.issn:0363-0129,publication_year:2013-2014,biblio.volume:53"
$F "$D/raw_scl" sclpre "primary_location.source.issn:0167-6911,publication_year:2013-2014,biblio.volume:75|76|77|78"
$F "$D/raw_tcns" tcnspre "primary_location.source.issn:2325-5870,publication_year:2013-2014,biblio.volume:2"

# --- names of parent institutions, then build and export
python3 scripts/fetch_inst.py "$D/raw" "$D/raw_lcss" "$D/raw_acc" "$D/raw_ifac" "$D/raw_auto" "$D/raw_tac" "$D/raw_sicon" "$D/raw_scl" "$D/raw_tcns" "$D/inst/ancestors.json"
python3 scripts/build_data.py "$D" "$D/inst/ancestors.json" "$D/out/all.json"
python3 scripts/export_site.py "$D/out/all.json" docs/data
echo "done: docs/data/papers.json, docs/data/tables.json"
