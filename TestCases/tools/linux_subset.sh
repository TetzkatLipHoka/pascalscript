#!/bin/bash
# Builds MegaSuite with Free Pascal on Linux from some of its sections only, and runs it.
#
# usage: linux_subset.sh <tree> <out> <fpc> <inc>...
#   tree  a copy of the working tree (not the checkout itself: TestCases/Mega/gen_all.inc is rewritten)
#   out   where the units and the program go; the run's output is <out>/run.txt
#   fpc   the fpc driver, e.g. ~/fpc/bin/fpc
#   inc   sec_*.inc or gen_*.inc of TestCases/Mega, whose procedures the program then calls
# e.g.  linux_subset.sh ~/ps ~/out ~/fpc/bin/fpc sec_calls.inc sec_calls_gen.inc sec_calls_gen2.inc \
#         sec_calls_gen3.inc sec_calls_gen4.inc sec_upstream.inc
#
# The whole suite does not build with Free Pascal 3.2.2 on x86_64 Linux (internal error 2012101204);
# the call matrix and the upstream section do, and they hold what differs there.
T=$1; O=$2; FPC=$3; shift 3
M="$T/TestCases/Mega"
UNITS=$(dirname "$(dirname "$FPC")")/lib/fpc/$("$FPC" -iV)/units/$("$FPC" -iTP)-$("$FPC" -iTO)
{
  echo '{$I hosts.inc}'
  for f in "$@"; do echo "{\$I $f}"; done
  echo 'procedure RunAll;'
  echo 'begin'
  for f in "$@"; do
    if [[ $f == gen_* ]]; then n=${f#gen_}; echo "  GenSec_${n%.inc};"
    else grep -oE '^procedure (Sec_[A-Za-z0-9_]+);' "$M/$f" | sed -E 's/procedure (.*);/  \1;/'; fi
  done
  echo 'end;'
} > "$M/gen_all.inc"
mkdir -p "$O"
cd "$M" || exit 1
"$FPC" -n -Mdelphi -Fu"$UNITS/*" -Fu"$T" -Fi"$T" -FE"$O" -FU"$O" -dPS_NATIVESTRINGS MegaSuite.dpr > "$O/build.txt" 2>&1 \
  || { grep -E "Error|Fatal" "$O/build.txt" | head -20; exit 1; }
cd "$O" && ./MegaSuite > run.txt 2>&1
tail -1 run.txt
