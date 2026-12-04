#!/bin/bash
# Builds MegaSuite with Free Pascal on Linux from some of its sections only, and runs it.
#
# usage: [NORUN=1] linux_subset.sh <tree> <out> <fpc> [<inc>...]
#   tree  a copy of the working tree (not the checkout itself: TestCases/Mega/gen_all.inc is rewritten)
#   out   where the units and the program go; the run's output, through megarun.py, is <out>/run.txt
#   fpc   the fpc driver, e.g. ~/fpc/bin/fpc
#   inc   sec_*.inc or gen_*.inc of TestCases/Mega, whose procedures the program then calls
#   NORUN builds only, as remeasure_calls.py does it
# e.g.  linux_subset.sh ~/ps ~/out ~/fpc/bin/fpc sec_calls.inc sec_calls_gen.inc sec_calls_gen2.inc \
#         sec_calls_gen3.inc sec_calls_gen4.inc sec_upstream.inc
#
# With no inc the whole suite is built. -Aas: the object of the whole suite has some 129000 sections,
# which ELF counts only in its extended form, and the internal writer of Free Pascal 3.2.2 then stops with
# internal error 2012101204 or writes an object without PASCALMAIN; GNU as writes it.
T=$1; O=$2; FPC=$3; shift 3
M="$T/TestCases/Mega"
# the engine's units: Source in upstream's layout (and its ThirdParty: uPSI_Mask, uPSI_Dialogs), the tree itself in
# an old flat one (Generator/spaces.py src, src_units)
S="$T/Source"; [ -d "$S" ] || S="$T"
UNITS=$(dirname "$(dirname "$FPC")")/lib/fpc/$("$FPC" -iV)/units/$("$FPC" -iTP)-$("$FPC" -iTO)
[ $# -gt 0 ] && {
  echo '{$I hosts.inc}'
  # the call matrix is MegaCalls.pas, the program only calls its sections
  for f in "$@"; do [[ $f == sec_calls* ]] || echo "{\$I $f}"; done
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
# the LCL for the generated VCL libraries, ahead of the packages' units: Free Vision has a Dialogs of its own;
# its linking needs fpcres, which the compiler looks for in -FD. LCLWS its widgetset: gtk2 (libgtk2.0-dev, a display:
# WSLg's) by default, nogui builds without either, but makes no control there (sec_hostlcl's judge fails too)
LAZ=${LAZ:-$HOME/lazarus}
LCLWS=${LCLWS:-gtk2}
LCL=""
for d in lcl/units/x86_64-linux lcl/units/x86_64-linux/$LCLWS components/lazutils/lib/x86_64-linux \
         components/freetype/lib/x86_64-linux packager/units/x86_64-linux \
         components/lazedit/lib/x86_64-linux components/synedit/units/x86_64-linux/$LCLWS; do LCL="$LCL -Fu$LAZ/$d"; done
# SynEdit's generated import on Lazarus' SynEdit (sec_hostsynl), built like the LCL (Generator/README.md)
LCL="$LCL -dMEGA_SYNEDIT"
"$FPC" -n -Aas -Mdelphi $LCL -Fu"$UNITS/*" -Fu"$S" -Fu"$S/ThirdParty" -Fi"$S" -FD"$(dirname "$FPC")" -FE"$O" -FU"$O" -dPS_NATIVESTRINGS MegaSuite.dpr > "$O/build.txt" 2>&1 \
  || { grep -E "Error|Fatal" "$O/build.txt" | head -20; exit 1; }
[ -n "$NORUN" ] && exit 0
cd "$O" && python3 "$T/TestCases/tools/megarun.py" ./MegaSuite > run.txt 2>&1
tail -1 run.txt
