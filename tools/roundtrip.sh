#!/bin/sh
#
#  roundtrip.sh FILE.icn -- check that one file survives being written as
#  JSON and read back, as a syntax tree and as IR.  The results go to
#  $WORK/rt/<name>/ and one line is written: the name, then "ok" or the
#  checks that failed.
#
#  Syntax tree (ast_json, json_ast):
#	plain-roundtrip, sem-roundtrip
#		the plain and the decorated tree are unchanged by
#		write, read, write
#	redecorate
#		decorating the tree that was read gives the decorated tree
#	classes-plain, classes-sem, ucode1, ucode2
#		code generated from the tree that was read is the code
#		generated directly
#		(ucode1 is expected to fail for a file with a cset literal
#		whose characters are not written in order, or with a call
#		of {} or (): icont's ucode depends there on how the source
#		was written, which the parser notes but the tree does not
#		hold.  The code does the same thing either way.)
#  IR (ir_json, json_ir):
#	ir-roundtrip, irP-roundtrip
#		the optimized and the unoptimized IR are unchanged by
#		write, read, write
#	classes-ir
#		class files from the optimized IR that was read are those
#		generated directly
#	classes-irP
#		so are those from the unoptimized IR, optimized after
#		reading
#
#  plain.json and sem.json are left for validate.py, ir.json and irP.json
#  for sitecheck.py, joincheck.py and validate.py.

. "$(dirname "$0")/env.sh"
f=$1
b=$(basename "$f" .icn)
n=$(name "$f")
O=$WORK/rt/$n
J=$JTRAN
mkdir -p "$O/direct" "$O/viajson" "$O/viasem" "$O/viair" "$O/viairP"
cd "$(dirname "$f")"
front="preproc $b.icn : yylex : parse"
bc="bc_File -class:l\$$b"
if ! $J $front : ast_json -out:"$O/plain.json" 2>"$O/err"; then
    echo "$n SKIP (does not parse)"
    exit 0
fi
r=""
$J $front : ast_sem : ast_json -pretty -out:"$O/sem.json" 2>>"$O/err"
$J json_ast "$O/plain.json" : ast_json -out:"$O/plain2.json" 2>>"$O/err"
$J json_ast "$O/sem.json" : ast_json -pretty -out:"$O/sem2.json" 2>>"$O/err"
$J json_ast "$O/plain.json" : ast_sem : ast_json -pretty -out:"$O/sem3.json" 2>>"$O/err"
cmp -s "$O/plain.json" "$O/plain2.json" || r="$r plain-roundtrip"
cmp -s "$O/sem.json" "$O/sem2.json" || r="$r sem-roundtrip"
cmp -s "$O/sem.json" "$O/sem3.json" || r="$r redecorate"
rm -f "$O/plain2.json" "$O/sem2.json" "$O/sem3.json"

$J $front : ast_sem : ast2ir : optim -O : ir_json -out:"$O/ir.json" : \
    $bc -dir:"$O/direct/" >/dev/null 2>>"$O/err"
$J json_ast "$O/plain.json" : ast_sem : ast2ir : optim -O : \
    $bc -dir:"$O/viajson/" >/dev/null 2>>"$O/err"
$J json_ast "$O/sem.json" : ast2ir : optim -O : \
    $bc -dir:"$O/viasem/" >/dev/null 2>>"$O/err"
diff -rq "$O/direct" "$O/viajson" >/dev/null 2>&1 || r="$r classes-plain"
diff -rq "$O/direct" "$O/viasem" >/dev/null 2>&1 || r="$r classes-sem"

$J $front : ast_sem : u_gen_File -out:"$O/ud" >/dev/null 2>>"$O/err"
$J json_ast "$O/sem.json" : u_gen_File -out:"$O/uj" >/dev/null 2>>"$O/err"
cmp -s "$O/ud.u1" "$O/uj.u1" || r="$r ucode1"
cmp -s "$O/ud.u2" "$O/uj.u2" || r="$r ucode2"

$J json_ir "$O/ir.json" : optim -O : ir_json -out:"$O/ir2.json" : \
    $bc -dir:"$O/viair/" >/dev/null 2>>"$O/err"
cmp -s "$O/ir.json" "$O/ir2.json" || r="$r ir-roundtrip"
diff -rq "$O/direct" "$O/viair" >/dev/null 2>&1 || r="$r classes-ir"
$J $front : ast_sem : ast2ir : ir_json -out:"$O/irP.json" 2>>"$O/err"
$J json_ir "$O/irP.json" : ir_json -out:"$O/irP2.json" : optim -O : \
    $bc -dir:"$O/viairP/" >/dev/null 2>>"$O/err"
cmp -s "$O/irP.json" "$O/irP2.json" || r="$r irP-roundtrip"
diff -rq "$O/direct" "$O/viairP" >/dev/null 2>&1 || r="$r classes-irP"
rm -f "$O/ir2.json" "$O/irP2.json"

echo "$n ${r:-ok} classes=$(ls "$O/direct" | wc -l | tr -d ' ')"
