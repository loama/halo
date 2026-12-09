#!/bin/bash
# Parity gate. Needs macOS (jsc) and node. Writes into parity/out/ and parity/*.diff.
#   A. old shim: jsc vs node  (must be 0 differences)
#   B. old shim vs fixed shim, both under node (only notify.cancel cases may differ)
set -u
cd "$(dirname "$0")/.."
OUT=parity/out; mkdir -p $OUT
ME=duo_phone_tools/mock_exec.py
OLD=$PWD/parity/phone_shim.orig.js; NEW=$PWD/duo_phone_tools/phone_shim.js
for eng in jsc node; do
  DUO_JS=$eng DUO_SHIM=$OLD python3 $ME --examples > $OUT/examples.old.$eng.txt 2>&1
  DUO_JS=$eng DUO_SHIM=$OLD python3 $ME --smoke    > $OUT/smoke.old.$eng.txt 2>&1
  DUO_JS=$eng DUO_SHIM=$OLD python3 parity/dump.py > $OUT/full.old.$eng.jsonl
done
DUO_JS=node DUO_SHIM=$NEW python3 $ME --examples > $OUT/examples.new.node.txt 2>&1
DUO_JS=node DUO_SHIM=$NEW python3 $ME --smoke    > $OUT/smoke.new.node.txt 2>&1
DUO_JS=node DUO_SHIM=$NEW python3 parity/dump.py > $OUT/full.new.node.jsonl
{ for k in examples smoke; do diff $OUT/$k.old.jsc.txt $OUT/$k.old.node.txt; done; diff $OUT/full.old.jsc.jsonl $OUT/full.old.node.jsonl; } > parity/jsc_vs_node.diff
{ for k in examples smoke; do diff $OUT/$k.old.node.txt $OUT/$k.new.node.txt; done; diff $OUT/full.old.node.jsonl $OUT/full.new.node.jsonl; } > parity/oldshim_vs_fixedshim.diff
echo "jsc vs node (old shim): $(grep -c '^[<>]' parity/jsc_vs_node.diff) differing lines"
echo "old vs fixed shim (node): $(grep -c '^[<>]' parity/oldshim_vs_fixedshim.diff) differing lines"
