#!/bin/sh
#
#  translate.sh TAG FILE.icn [JTRAN [old]]
#
#  Translate one file three ways, into $WORK/TAG/<name>/:
#	u.u1, u.u2	ucode
#	cls/		class files, optimized
#	clsP/		class files, not optimized, with all -f features
#  with the exit status of each in u.rc, bc.rc and bcP.rc.  The file is
#  only translated, never run.
#
#  JTRAN is the translator to use, by default this distribution's.  Give
#  "old" as well for a translator from before the ast_sem phase existed.
#  Translating with two translators under two tags and comparing the
#  directories (see compare.sh) shows what a change to the translator did
#  to its output.

. "$(dirname "$0")/env.sh"
tag=$1 f=$2 J=${3:-$JTRAN}
sem=": ast_sem"
[ "$4" = old ] && sem=
b=$(basename "$f" .icn)
O=$WORK/$tag/$(name "$f")
mkdir -p "$O/cls" "$O/clsP"
cd "$(dirname "$f")"
front="preproc $b.icn : yylex : parse $sem"
limited 300 "$J" $front : u_gen_File -out:"$O/u" >"$O/u.out" 2>"$O/u.err"
echo $? >"$O/u.rc"
limited 300 "$J" $front : ast2ir : optim -O : \
    bc_File -class:l\$$b -dir:"$O/cls/" >"$O/bc.out" 2>"$O/bc.err"
echo $? >"$O/bc.rc"
limited 300 "$J" $front : ast2ir -fa : optim : \
    bc_File -fa -class:l\$$b -dir:"$O/clsP/" >"$O/bcP.out" 2>"$O/bcP.err"
echo $? >"$O/bcP.rc"
exit 0
